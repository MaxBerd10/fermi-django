"""Builds plan.json from the LIVE site's API (read-only):  python3 deploy/content/yillik-hisobot-2026-130/make_plan.py

The five files of the page ilmiy-konferensiyalar whose FILE TITLE (media library, Document.title) has a letter error. The cards of the page show the translated captions, so nobody sees these
titles on the page, but they are the file's name in the admin's media library and the fallback text of a card without a caption: "Дос a тижения" (a Latin a inside a Russian word),
"Dermatoveneralogiya", "davbolashda", "kasallikalr". Only the broken words change.
Every op: {document_id, old, new}."""
import json
import subprocess
from pathlib import Path

FIXES = {  # document_id: [(wrong, right), ...]
    597: [("Дос a тижения", "Достижения")],
    599: [("Dermatoveneralogiya", "Dermatovenerologiya")],
    607: [("Dermatoveneralogiya", "Dermatovenerologiya"), ("davbolashda", "davolashda")],
    610: [("Dermatoveneralogiya", "Dermatovenerologiya")],
    611: [("kasallikalr", "kasalliklar")],
}
text = subprocess.run(["curl", "-s", "--max-time", "90", "https://fermi.uz/api/v1/pages/ilmiy-konferensiyalar/?v=130"], capture_output=True, text=True).stdout
titles = {}
for block in json.loads(text)["blocks"]:
    if block["block_type"] == "document":
        document = block["data"]["uz"].get("document") or {}
        titles[block["data"]["uz"].get("document_id")] = document.get("title", "")
ops = []
for document_id, pairs in FIXES.items():
    old = titles[document_id]
    new = old
    for wrong, right in pairs:
        assert wrong in new, (document_id, wrong, old)
        new = new.replace(wrong, right)
    ops.append({"document_id": document_id, "old": old, "new": new})
Path("deploy/content/yillik-hisobot-2026-130/plan.json").write_text(json.dumps(ops, ensure_ascii=False, indent=1), encoding="utf8")
for op in ops:
    print(op["document_id"], "|", op["old"], "->", op["new"])
