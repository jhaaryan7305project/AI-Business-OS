import os
from typing import Any, Dict, Optional
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["chat"])

from routes.llm_helper import (
    generate_ai_completion,
    get_active_provider,
    update_ai_keys,
)

class ChatRequest(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None

class AIConfigRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    preferred_provider: Optional[str] = None


@router.get("/ai-status")
def ai_status():
    return get_active_provider()


@router.post("/ai-config")
def ai_config(req: AIConfigRequest):
    updated = update_ai_keys(
        gemini_key=req.gemini_api_key,
        groq_key=req.groq_api_key,
        provider=req.preferred_provider,
    )
    return {"status": "ok", "config": updated}


@router.post("/chat")
def chat(req: ChatRequest):
    ctx = req.context or {}

    sections = []

    # 1. Financial overview
    income = ctx.get("totalIncome")
    expenses = ctx.get("totalExpenses")
    net_profit = ctx.get("netProfit")
    all_time_rev = ctx.get("allTimeRevenue")
    inv_valuation = ctx.get("totalInventoryValuation")
    inv_cost = ctx.get("totalInventoryCost")
    top_sellers = ctx.get("topSellingProducts") or []

    fin_facts = []
    if all_time_rev is not None:
        fin_facts.append(f"All-time sales revenue: ₹{all_time_rev:,.2f}" if isinstance(all_time_rev, (int, float)) else f"All-time sales revenue: {all_time_rev}")
    if income is not None:
        fin_facts.append(f"Recorded income: ₹{income:,.2f}" if isinstance(income, (int, float)) else f"Recorded income: {income}")
    if expenses is not None:
        fin_facts.append(f"Total operating expenses: ₹{expenses:,.2f}" if isinstance(expenses, (int, float)) else f"Total operating expenses: {expenses}")
    if net_profit is not None:
        fin_facts.append(f"Net financial profit: ₹{net_profit:,.2f}" if isinstance(net_profit, (int, float)) else f"Net financial profit: {net_profit}")
    if inv_valuation is not None:
        fin_facts.append(f"[PRE-CALCULATED] Total Inventory Valuation (at selling price): ₹{inv_valuation:,.2f}" if isinstance(inv_valuation, (int, float)) else f"Total Inventory Valuation: {inv_valuation}")
    if inv_cost is not None:
        fin_facts.append(f"[PRE-CALCULATED] Total Inventory Cost (at purchase price): ₹{inv_cost:,.2f}" if isinstance(inv_cost, (int, float)) else f"Total Inventory Cost: {inv_cost}")
    if top_sellers:
        top_list = ", ".join([f"{s.get('product')} (₹{s.get('revenue', 0):,.0f})" for s in top_sellers[:5]])
        fin_facts.append(f"[PRE-CALCULATED] Top 5 Products by Revenue: {top_list}")
    if fin_facts:
        sections.append("### Financial Overview (USE THESE EXACT NUMBERS — DO NOT RECALCULATE):\n" + "\n".join(f"- {f}" for f in fin_facts))


    # 2. Inventory Catalog
    inventory = ctx.get("inventory") or []
    if inventory:
        inv_lines = []
        for item in inventory[:50]:  # up to 50 items
            name = item.get("name")
            pid = item.get("productId") or item.get("sku") or "N/A"
            stock = item.get("stock")
            reorder = item.get("reorderThreshold")
            price = item.get("sellingPrice")
            cat = item.get("category")
            low_alert = " [LOW STOCK ALERT]" if item.get("isLowStock") else ""
            inv_lines.append(f"- {name} (Product ID: {pid}, Category: {cat}): {stock} units in stock @ ₹{price} (reorder alert at {reorder}){low_alert}")
        sections.append("### Inventory Stock & Pricing:\n" + "\n".join(inv_lines))

    # 3. Low stock alerts
    low_stock_items = ctx.get("lowStockItems") or []
    if low_stock_items:
        sections.append("### Urgent Low Stock Items:\n" + "\n".join(f"- {i}" for i in low_stock_items))

    # 4. Recent sales ledger
    recent_sales = ctx.get("recentSales") or []
    if recent_sales:
        sale_lines = []
        for s in recent_sales[:25]:
            date = s.get("date")
            prod = s.get("product")
            qty = s.get("quantity")
            tot = s.get("total")
            cust = s.get("customer")
            sale_lines.append(f"- {date}: {qty}x {prod} sold to {cust} (Total: ₹{tot})")
        sections.append("### Recent Sales Transactions:\n" + "\n".join(sale_lines))

    # 5. Customer portfolio
    customers = ctx.get("customers") or []
    if customers:
        cust_lines = []
        for c in customers[:15]:
            c_name = c.get("name")
            c_spent = c.get("totalSpent")
            c_orders = c.get("purchaseCount")
            c_last = c.get("lastPurchase")
            cust_lines.append(f"- {c_name}: {c_orders} orders, total spent: ₹{c_spent}, last active: {c_last}")
        sections.append("### Top Customer Accounts:\n" + "\n".join(cust_lines))

    context_block = "\n\n".join(sections) if sections else "No database records available."

    system_prompt = (
        "You are an executive AI Business Copilot embedded inside Business OS. "
        "You have complete real-time access to the user's business database below, including inventory catalog, "
        "stock counts, recent sales transactions, customers, and financial profits.\n\n"
        "STRICT COMMUNICATION STYLE & GUIDELINES:\n"
        "1. BE CONCISE AND ON-POINT: Directly answer what the user asked in 1-3 crisp sentences or clean bullet points.\n"
        "2. NO FLUFF OR ESSAYS: Do not write long filler paragraphs, repetitive greetings, or generic intros/outros.\n"
        "3. ACCURATE NUMBERS: Use the exact data in the snapshot below. When stating stock, prices, or revenue, state exact figures (e.g. ₹3,499, 8 units in stock).\n"
        "4. BOLD KEY TERMS: Use **bold** for product names, customer names, quantities, and monetary amounts.\n"
        "5. If a product or record is truly not in the data, state clearly in one sentence that it is not currently recorded in the catalog.\n"
        "6. PRE-CALCULATED VALUES: Any value marked [PRE-CALCULATED] in the Financial Overview section was computed server-side with 100% accuracy. "
        "ALWAYS use those exact figures for Inventory Valuation, Inventory Cost, and Top Products. NEVER attempt to add or multiply individual line items yourself.\n\n"
        f"LIVE BUSINESS DATABASE SNAPSHOT:\n{context_block}"
    )


    return generate_ai_completion(system_prompt=system_prompt, user_message=req.message)
