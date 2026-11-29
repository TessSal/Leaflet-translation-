"""Translate index.html into other languages with the DeepL API.

Writes one page per language to <code>/index.html (for example pl/index.html).
Needs a DeepL API key in the DEEPL_API_KEY environment variable.
Run:  DEEPL_API_KEY=your-key python3 translate.py
"""
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

# (folder and html lang code, DeepL target code), in Census 2021 order
LANGS = [
    ("pl", "PL"), ("ro", "RO"), ("pa", "PA"), ("ur", "UR"), ("pt", "PT-PT"),
    ("es", "ES"), ("ar", "AR"), ("bn", "BN"), ("gu", "GU"), ("it", "IT"),
]
RTL = {"ar", "ur"}

key = os.environ.get("DEEPL_API_KEY", "").strip()
if not key:
    sys.exit("Set the DEEPL_API_KEY environment variable first.")
api = "https://api-free.deepl.com/v2/translate" if key.endswith(":fx") else "https://api.deepl.com/v2/translate"

root = pathlib.Path(__file__).parent
source = (root / "index.html").read_text(encoding="utf-8")


def translate(html, target):
    body = {
        "text": [html],
        "source_lang": "EN",
        "target_lang": target,
        "tag_handling": "html",
        "ignore_tags": ["keep", "em", "style"],
        "model_type": "prefer_quality_optimized",
    }
    req = urllib.request.Request(
        api,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "DeepL-Auth-Key " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)["translations"][0]["text"]


failed = []
for code, target in LANGS:
    try:
        html = translate(source, target)
    except (urllib.error.URLError, KeyError, ValueError) as err:
        print("FAILED", code, err)
        failed.append(code)
        continue
    direction = "rtl" if code in RTL else "ltr"
    html = re.sub(r"<html[^>]*>", '<html lang="%s" dir="%s">' % (code, direction), html, count=1)
    # links to other languages sit one folder up from a translated page
    html = re.sub(
        r'href="(\./|[a-z]{2}/)"',
        lambda m: 'href="../%s"' % ("" if m.group(1) == "./" else m.group(1)),
        html,
    )
    # show the "translated automatically" banner on translated pages only
    html = html.replace("</head>", "<style>#banner{display:block}</style></head>", 1)
    out = root / code
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    print("wrote", out / "index.html")

if failed:
    sys.exit("Some languages failed: " + ", ".join(failed))
