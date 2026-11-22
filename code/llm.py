"""Tiny provider-agnostic LLM client (Gemini, OpenAI, Anthropic) using plain REST.

Configure with environment variables or Streamlit secrets:
  LLM_PROVIDER = gemini | openai | anthropic
  LLM_API_KEY  = your key (NEVER commit it)
  LLM_MODEL    = optional model name override
"""
import os
import time
import requests

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-5-5",
}


def _setting(name, default=None):
    if os.environ.get(name):
        return os.environ[name]
    try:  # Streamlit secrets (only when running inside Streamlit)
        import streamlit as st
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return default


MIN_INTERVAL = float(_setting("LLM_MIN_INTERVAL", "6") or 6)   # seconds between calls (free-tier friendly)
_last_call = [0.0]


def _throttle():
    wait = MIN_INTERVAL - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()


def _retry_wait(r, attempt):
    """How long to wait after a 429/5xx: use the server's hint if there is one."""
    ra = r.headers.get("Retry-After")
    if ra and ra.replace(".", "", 1).isdigit():
        return min(float(ra) + 1, 90)
    import re
    m = re.search(r'retryDelay"?\s*[:=]\s*"?(\d+(?:\.\d+)?)s', r.text)
    if m:
        return min(float(m.group(1)) + 1, 90)
    return min(10 * 2 ** attempt, 60)


def config():
    provider = (_setting("LLM_PROVIDER", "gemini") or "gemini").lower()
    return {
        "provider": provider,
        "key": _setting("LLM_API_KEY"),
        "model": _setting("LLM_MODEL", DEFAULT_MODELS.get(provider)),
    }


def describe():
    c = config()
    return f"{c['provider']} / {c['model']}"


def call_llm(system, user, temperature=0.2, json_mode=False, retries=6):
    c = config()
    if not c["key"]:
        raise RuntimeError("No API key. Set LLM_API_KEY (and LLM_PROVIDER) in secrets or environment.")
    p, key, model = c["provider"], c["key"], c["model"]

    if p == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": temperature},
        }
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        pick = lambda j: j["candidates"][0]["content"]["parts"][0]["text"]
    elif p == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        body = {"model": model, "temperature": temperature,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        pick = lambda j: j["choices"][0]["message"]["content"]
    elif p == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}
        body = {"model": model, "max_tokens": 4096, "temperature": temperature,
                "system": system, "messages": [{"role": "user", "content": user}]}
        pick = lambda j: j["content"][0]["text"]
    else:
        raise RuntimeError(f"Unknown LLM_PROVIDER: {p}")

    last = None
    for attempt in range(retries):
        _throttle()
        try:
            r = requests.post(url, headers=headers, json=body, timeout=90)
            if r.status_code in (429, 500, 502, 503, 529):
                last = f"HTTP {r.status_code}: {r.text[:300]}"
                if r.status_code == 429 and "perday" in r.text.lower().replace(" ", "").replace("_", ""):
                    raise RuntimeError("Daily free quota is used up for this model. Switch LLM_MODEL to another "
                                       "model (e.g. gemini-3.5-flash-lite) or wait until the quota resets. " + last)
                time.sleep(_retry_wait(r, attempt))
                continue
            r.raise_for_status()
            return pick(r.json())
        except RuntimeError:
            raise
        except (requests.RequestException, KeyError, IndexError) as e:
            last = str(e)
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {retries} tries: {last}")