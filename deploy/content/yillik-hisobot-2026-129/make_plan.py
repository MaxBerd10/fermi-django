"""Builds plan.json from the LIVE site's API (read-only):  python3 deploy/content/yillik-hisobot-2026-129/make_plan.py

Script 128 changed the English mission statement 'Ferghana Medical Institute' -> 'Fergana' in two paragraphs but missed two more places of the same page that carry the institute's name: the English
heading (#1, 'Ferghana Medical Institute of Public Health Mission') and the English alt text of the picture (#5). 'Ferghana Valley' (#9, #17) is the valley's name and is not touched.
Every op: {slug, order, lang, field, old, new}."""
import json
import subprocess
from pathlib import Path

SLUG = "institut-missiyasi-va-kelajak-tasavvuri"
text = subprocess.run(["curl", "-s", "--max-time", "90", "https://fermi.uz/api/v1/pages/%s/?v=129" % SLUG], capture_output=True, text=True).stdout
blocks = {b["order"]: b for b in json.loads(text)["blocks"]}
ops = []
for order, field in ((1, "text"), (5, "alt")):
    old = blocks[order]["data"]["en"][field]
    assert "Ferghana Medical Institute" in old, (order, old)
    ops.append({"slug": SLUG, "order": order, "lang": "en", "field": field, "old": old, "new": old.replace("Ferghana Medical Institute", "Fergana Medical Institute")})
Path("deploy/content/yillik-hisobot-2026-129/plan.json").write_text(json.dumps(ops, ensure_ascii=False, indent=1), encoding="utf8")
for o in ops:
    print(o["order"], o["field"], "|", o["old"], "->", o["new"])
