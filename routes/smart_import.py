"""
AI-powered document import using Groq (free, no quota issues).

Takes either raw pasted text or a PDF (as base64) and asks the AI to pull out
structured rows - sales transactions or inventory items - as JSON.
"""
import base64
import io
import json
import os
import re
from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel
from pypdf import PdfReader

router = APIRouter(tags=["smart-import"])

from routes.llm_helper import get_client, get_best_model


class SmartImportRequest(BaseModel):
    text: Optional[str] = None
    pdf_base64: Optional[str] = None
    import_type: str  # "sales" or "inventory"


SALES_SCHEMA_HINT = (
    'Each row must have exactly these fields: "product" (string), "quantity" (number), '
    '"price" (number, price per unit), "customerName" (string, use "Walk-in" if not mentioned), '
    '"date" (string in YYYY-MM-DD format, use today\'s date if not mentioned).'
)

INVENTORY_SCHEMA_HINT = (
    'Each row must have exactly these fields: "name" (string, item name), "sku" (string, Product ID code - '
    'invent a short reasonable code like "PRD-01" if none is given), "category" (string, '
    'use "General" if not mentioned), "quantity" (number), "reorderLevel" (number, use 10 if '
    'not mentioned), "unitCost" (number, use 0 if not mentioned), "unitPrice" (number).'
)


def extract_pdf_text(pdf_base64: str) -> str:
    pdf_bytes = base64.b64decode(pdf_base64)
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages_text)


def extract_json_array(raw_text: str) -> List[Dict[str, Any]]:
    """Pull out just the JSON array from the AI response."""
    match = re.search(r"\[.*\]", raw_text, re.DOTALL)
    if not match:
        raise ValueError("No JSON array found in AI response")
    return json.loads(match.group(0))


@router.post("/smart-import")
def smart_import(req: SmartImportRequest):
    client = get_client()
    if client is None:
        return {
            "rows": [],
            "error": (
                "Smart import needs an AI assistant. "
                "Add your GROQ_API_KEY to ai-service/.env "
                "(get a free key at https://console.groq.com/keys) and restart."
            ),
        }

    if req.import_type not in ("sales", "inventory"):
        return {"rows": [], "error": "import_type must be 'sales' or 'inventory'"}

    if req.pdf_base64:
        try:
            source_text = extract_pdf_text(req.pdf_base64)
        except Exception as e:
            return {"rows": [], "error": f"Could not read this PDF: {str(e)}"}
    elif req.text:
        source_text = req.text
    else:
        return {"rows": [], "error": "Provide either text or pdf_base64"}

    if not source_text.strip():
        return {"rows": [], "error": "No readable text found. If this is a scanned/image-only PDF, try pasting the text instead."}

    schema_hint = SALES_SCHEMA_HINT if req.import_type == "sales" else INVENTORY_SCHEMA_HINT

    prompt = (
        "You are extracting structured business records from the text below. "
        f"{schema_hint}\n\n"
        "Return ONLY a JSON array of objects, with no explanation, no markdown code fences, "
        "and no extra commentary. If a value genuinely cannot be determined, make a reasonable "
        "assumption rather than omitting the field. If the text contains no relevant records at "
        "all, return an empty array [].\n\n"
        f"Text:\n{source_text[:10000]}"
    )

    client = get_client()
    if client is None:
        return {"rows": [], "error": "AI is not configured. Please set GROQ_API_KEY in ai-service/.env"}

    model_to_use = get_best_model(client)
    try:
        completion = client.chat.completions.create(
            model=model_to_use,
            messages=[
                {"role": "system", "content": "You are a data extraction assistant. Return only valid JSON arrays."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=2048,
            temperature=0.1,
        )
        raw = completion.choices[0].message.content
        rows = extract_json_array(raw)
        return {"rows": rows, "error": None}
    except Exception as e:
        return {"rows": [], "error": f"AI could not extract structured data: {str(e)}"}
