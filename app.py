import os
import re
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

app = Flask(__name__)

# ---------------------------------------------------------------------------
# MyMemory Translation API  (free, no key required)
# Docs: https://mymemory.translated.net/doc/spec.php
#
# Optional: set MYMEMORY_EMAIL in .env to get 10,000 words/day instead of 500.
# ---------------------------------------------------------------------------
MYMEMORY_API = "https://api.mymemory.translated.net/get"
MYMEMORY_EMAIL = os.getenv("MYMEMORY_EMAIL", "").strip()

print("[INFO] Using MyMemory Translation API (free, no API key required).", file=sys.stderr)
if MYMEMORY_EMAIL:
    print(f"[INFO] MyMemory email configured — higher daily quota active.", file=sys.stderr)
else:
    print("[INFO] No MYMEMORY_EMAIL set — 500 words/day limit applies.", file=sys.stderr)
    print("       Add MYMEMORY_EMAIL=you@example.com to .env for 10 000 words/day.", file=sys.stderr)

# ---------------------------------------------------------------------------
# Supported languages
# MyMemory uses standard BCP-47 codes.
# ---------------------------------------------------------------------------
LANGUAGES = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "hi": "Hindi",
    "ta": "Tamil",
    "ja": "Japanese",
    "zh": "Chinese (Simplified)",
    "ar": "Arabic",
    "pt": "Portuguese",
    "ru": "Russian",
    "it": "Italian",
    "ko": "Korean",
    "nl": "Dutch",
    "pl": "Polish",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "uk": "Ukrainian",
    "id": "Indonesian",
    "sv": "Swedish",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def is_language_code(value) -> bool:
    return isinstance(value, str) and bool(
        re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", value)
    )


def _mymemory_translate(text: str, source: str, target: str) -> str:
    """
    Call MyMemory and return the translated string.
    Raises RuntimeError with a user-friendly message on failure.
    """
    langpair = f"{source}|{target}"
    params: dict = {"q": text, "langpair": langpair}
    if MYMEMORY_EMAIL:
        params["de"] = MYMEMORY_EMAIL

    try:
        r = requests.get(MYMEMORY_API, params=params, timeout=15)
    except requests.Timeout:
        raise RuntimeError("The translation service took too long to respond. Please try again.")
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not reach the translation service: {exc}")

    if not r.ok:
        raise RuntimeError(
            f"The translation service returned an error (HTTP {r.status_code}). Please try again."
        )

    try:
        body = r.json()
    except ValueError:
        raise RuntimeError("The translation service returned an invalid response.")

    # MyMemory response codes:
    #   200 = OK, 206 = quota exceeded, 400 = bad request, 403 = banned, 429 = rate limited
    response_status = body.get("responseStatus", 0)
    response_message = str(body.get("responseDetails") or "")

    if response_status == 200:
        translated = (body.get("responseData") or {}).get("translatedText", "")
        if isinstance(translated, str) and translated:
            # MyMemory sometimes returns "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY."
            if translated.upper().startswith("MYMEMORY WARNING"):
                raise RuntimeError(
                    "Daily translation quota exceeded. "
                    "Add MYMEMORY_EMAIL=you@example.com to your .env for a higher limit and restart Flask."
                )
            return translated
        raise RuntimeError("The translation service returned an empty translation.")

    if response_status == 206:
        raise RuntimeError(
            "Daily translation quota exceeded. "
            "Add MYMEMORY_EMAIL=you@example.com to your .env for a higher limit (10 000 words/day) and restart Flask."
        )
    if response_status in {400, 403}:
        raise RuntimeError(
            f"The translation service rejected the request: {response_message or response_status}"
        )
    if response_status == 429:
        raise RuntimeError("Too many requests. Please wait a moment and try again.")

    raise RuntimeError(
        response_message or f"Unexpected response from the translation service (status {response_status})."
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/")
def home():
    return render_template("index.html", languages=LANGUAGES)


@app.get("/api/languages")
def get_languages():
    """
    Return the list of supported languages.
    MyMemory supports any BCP-47 pair, so we serve our curated list directly.
    """
    language_list = [
        {"code": code, "name": name,
         "targets": [c for c in LANGUAGES if c != code]}
        for code, name in LANGUAGES.items()
    ]
    return jsonify(languages=language_list)


@app.post("/api/translate")
def translate():
    data   = request.get_json(silent=True) or {}
    text   = data.get("text", "")
    source = data.get("source", "")
    target = data.get("target", "")

    # --- Input validation ---
    if not isinstance(text, str) or not text.strip():
        return jsonify(error="Enter some text to translate."), 400
    if len(text) > 5000:
        return jsonify(error="Text must be 5 000 characters or fewer."), 400
    if not is_language_code(source):
        return jsonify(error="Invalid source language code."), 400
    if not is_language_code(target):
        return jsonify(error="Invalid target language code."), 400
    if source == target:
        return jsonify(error="Source and target languages must be different."), 400
    if source not in LANGUAGES:
        return jsonify(error=f"Source language '{source}' is not supported."), 400
    if target not in LANGUAGES:
        return jsonify(error=f"Target language '{target}' is not supported."), 400

    try:
        translated_text = _mymemory_translate(text.strip(), source, target)
    except RuntimeError as exc:
        return jsonify(error=str(exc)), 502

    return jsonify(translatedText=translated_text)


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
