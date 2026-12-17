import json, os, time
from google import genai
from google.genai import types
from google.genai.errors import ServerError, ClientError

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_client = None

def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client

def ask(system: str, user: str, as_json=False, retries=5):
    config = types.GenerateContentConfig(
        system_instruction=system,
        max_output_tokens=4096,
        response_mime_type="application/json" if as_json else "text/plain",
    )
    for attempt in range(retries):
        try:
            r = _get_client().models.generate_content(model=MODEL, contents=user, config=config)
            break
        except ServerError:                      # 503 / 500: Google is overloaded
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt * 2)         # waits 2s, 4s, 8s, 16s
        except ClientError as e:                 # 429: rate limit
            if getattr(e, "code", None) == 429 and attempt < retries - 1:
                time.sleep(15)
            else:
                raise
    text = r.text or ""
    if as_json:
        text = text.strip().removeprefix("```json").removesuffix("```").strip()
        return json.loads(text)
    return text