"""
Probe every LibreTranslate mirror and print exactly what they return.
Run with:  .venv\Scripts\python.exe probe_mirrors.py
"""
import json
import requests

MIRRORS = [
    "https://translate.argosopentech.com",
    "https://translate.terraprint.co",
    "https://trans.zillyhuhn.com",
    "https://lt.psf.lt",
    "https://libretranslate.de",
    "https://translate.fedilab.app",
]

PAYLOAD = {
    "q": "hello",
    "source": "en",
    "target": "es",
    "format": "text",
}

print("=" * 70)
for base in MIRRORS:
    url = f"{base}/translate"
    print(f"\nTesting: {url}")
    try:
        r = requests.post(url, json=PAYLOAD, timeout=15)
        print(f"  Status : {r.status_code}")
        try:
            body = r.json()
            print(f"  JSON   : {json.dumps(body, ensure_ascii=False)[:300]}")
            if "translatedText" in body:
                print(f"  >>> translatedText = '{body['translatedText']}' ✓")
            elif "error" in body:
                print(f"  >>> ERROR = '{body['error']}'")
            else:
                print(f"  >>> Keys: {list(body.keys())}")
        except Exception as e:
            print(f"  Raw    : {r.text[:300]}")
            print(f"  Parse error: {e}")
    except requests.Timeout:
        print("  TIMEOUT")
    except requests.RequestException as e:
        print(f"  CONNECTION ERROR: {e}")

print("\n" + "=" * 70)
print("Done.")

