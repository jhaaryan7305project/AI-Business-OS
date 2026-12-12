import os
from typing import Optional, List, Dict, Any
from pathlib import Path
from dotenv import load_dotenv, set_key

env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

_gemini_client = None
_groq_client = None
_cached_groq_model: Optional[str] = None

# Preferred models on Groq
PREFERRED_GROQ_MODELS: List[str] = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "groq/compound-mini",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

def get_gemini_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()

def get_groq_key() -> str:
    return os.getenv("GROQ_API_KEY", "").strip()

def get_gemini_client():
    global _gemini_client
    key = get_gemini_key()
    if not key or key in ("your_gemini_api_key_here", "none"):
        return None
    if _gemini_client is not None:
        return _gemini_client
    try:
        from google import genai
        _gemini_client = genai.Client(api_key=key)
        print("[llm_helper] Google Gemini client initialized successfully")
        return _gemini_client
    except Exception as e:
        print(f"[llm_helper] Error initializing Google Gemini: {e}")
        return None

def get_groq_client():
    global _groq_client
    key = get_groq_key()
    if not key or key in ("your_groq_api_key_here", "none"):
        return None
    if _groq_client is not None:
        return _groq_client
    try:
        from groq import Groq
        _groq_client = Groq(api_key=key)
        print("[llm_helper] Groq client initialized successfully")
        return _groq_client
    except Exception as e:
        print(f"[llm_helper] Error initializing Groq: {e}")
        return None

def get_best_groq_model(client=None) -> str:
    global _cached_groq_model
    if _cached_groq_model:
        return _cached_groq_model

    custom = os.getenv("GROQ_MODEL", "").strip()
    if custom:
        _cached_groq_model = custom
        return _cached_groq_model

    c = client or get_groq_client()
    if c is not None:
        try:
            available = {m.id for m in c.models.list().data}
            for candidate in PREFERRED_GROQ_MODELS:
                if candidate in available:
                    _cached_groq_model = candidate
                    print(f"[llm_helper] Selected Groq model: {_cached_groq_model}")
                    return _cached_groq_model
        except Exception as e:
            print(f"[llm_helper] Could not fetch Groq models list: {e}")

    _cached_groq_model = PREFERRED_GROQ_MODELS[0]
    return _cached_groq_model

# Backwards compatibility aliases
get_client = get_groq_client
get_best_model = get_best_groq_model

def get_active_provider() -> Dict[str, Any]:
    gemini_key = get_gemini_key()
    groq_key = get_groq_key()
    preferred = os.getenv("AI_PROVIDER", "").strip().lower()

    has_gemini = bool(gemini_key and gemini_key not in ("your_gemini_api_key_here", "none"))
    has_groq = bool(groq_key and groq_key not in ("your_groq_api_key_here", "none"))

    if preferred == "gemini" and has_gemini:
        return {"provider": "gemini", "model": "gemini-2.0-flash", "configured": True, "hasGemini": has_gemini, "hasGroq": has_groq}
    if preferred == "groq" and has_groq:
        return {"provider": "groq", "model": get_best_groq_model(), "configured": True, "hasGemini": has_gemini, "hasGroq": has_groq}

    if has_gemini:
        return {"provider": "gemini", "model": "gemini-2.0-flash", "configured": True, "hasGemini": has_gemini, "hasGroq": has_groq}
    if has_groq:
        return {"provider": "groq", "model": get_best_groq_model(), "configured": True, "hasGemini": has_gemini, "hasGroq": has_groq}

    return {"provider": "none", "model": "none", "configured": False, "hasGemini": False, "hasGroq": False}

def update_ai_keys(gemini_key: Optional[str] = None, groq_key: Optional[str] = None, provider: Optional[str] = None) -> Dict[str, Any]:
    global _gemini_client, _groq_client, _cached_groq_model
    _gemini_client = None
    _groq_client = None
    _cached_groq_model = None

    if gemini_key is not None:
        os.environ["GEMINI_API_KEY"] = gemini_key.strip()
        set_key(str(env_path), "GEMINI_API_KEY", gemini_key.strip())
    if groq_key is not None:
        os.environ["GROQ_API_KEY"] = groq_key.strip()
        set_key(str(env_path), "GROQ_API_KEY", groq_key.strip())
    if provider is not None:
        os.environ["AI_PROVIDER"] = provider.strip()
        set_key(str(env_path), "AI_PROVIDER", provider.strip())

    return get_active_provider()

def generate_ai_completion(system_prompt: str, user_message: str) -> Dict[str, Any]:
    status = get_active_provider()
    if not status["configured"]:
        return {
            "reply": (
                "AI is not configured yet. You can use Google Gemini (100% Free with 1,000,000 tokens at "
                "https://aistudio.google.com/app/apikey) or Groq. Click 'AI Settings' in the top right to paste your key!"
            ),
            "configured": False,
            "provider": "none",
        }

    provider = status["provider"]

    # Try Gemini first if active
    if provider == "gemini":
        g_client = get_gemini_client()
        if g_client is not None:
            try:
                for candidate_model in ["gemini-3.6-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-2.0-flash"]:
                    try:
                        response = g_client.models.generate_content(
                            model=candidate_model,
                            contents=f"System Context:\n{system_prompt}\n\nUser Question:\n{user_message}",
                        )
                        return {
                            "reply": response.text.strip(),
                            "configured": True,
                            "provider": f"Google Gemini ({candidate_model})",
                        }
                    except Exception as me:
                        print(f"[llm_helper] Gemini model {candidate_model} failed: {me}")
                        continue
            except Exception as e:
                print(f"[llm_helper] Gemini generation failed: {e}")

    # Fallback to Groq
    groq_client = get_groq_client()
    if groq_client is not None:
        model_name = get_best_groq_model(groq_client)
        try:
            completion = groq_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                max_tokens=1024,
                temperature=0.3,
            )
            return {
                "reply": completion.choices[0].message.content.strip(),
                "configured": True,
                "provider": f"Groq ({model_name})",
            }
        except Exception as e:
            print(f"[llm_helper] Groq error on {model_name}: {e}")
            return {
                "reply": f"AI encountered an error while processing: {str(e)}",
                "configured": True,
                "error": str(e),
                "provider": "groq",
            }

    return {
        "reply": "Unable to communicate with the AI provider. Please check your API key in AI Settings.",
        "configured": False,
        "provider": "none",
    }
