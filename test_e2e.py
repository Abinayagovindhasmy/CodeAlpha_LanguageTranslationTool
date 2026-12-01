"""Quick end-to-end smoke test — run with the project venv."""
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent / ".env", override=True)

BASE = os.getenv("LIBRETRANSLATE_URL", "").rstrip("/")
KEY  = os.getenv("LIBRETRANSLATE_API_KEY", "").strip()

print(f"[CONFIG] URL : {BASE}")
print(f"[CONFIG] KEY : {'<set>' if KEY else '<not set>'}")
print()

def translate(text, source, target):
    payload = {"q": text, "source": source, "target": target, "format": "text"}
    if KEY:
        payload["api_key"] = KEY
    r = requests.post(f"{BASE}/translate", json=payload, timeout=30)
    if r.ok:
        return r.json().get("translatedText", "???")
    return f"ERROR {r.status_code}: {r.text[:300]}"

TESTS = [
    ("hello world", "en", "es", "EN -> ES"),
    ("hello world", "en", "ta", "EN -> TA (Tamil)"),
    ("hello world", "en", "fr", "EN -> FR"),
    ("hello world", "en", "hi", "EN -> HI (Hindi)"),
]

all_ok = True
for text, src, tgt, label in TESTS:
    try:
        result = translate(text, src, tgt)
        status = "OK" if not result.startswith("ERROR") else "FAIL"
        if status == "FAIL":
            all_ok = False
        print(f"[{status}] {label}: '{text}' => '{result}'")
    except Exception as exc:
        all_ok = False
        print(f"[FAIL] {label}: EXCEPTION — {exc}")

print()
print("All tests passed." if all_ok else "Some tests FAILED — check the errors above.")
sys.exit(0 if all_ok else 1)

