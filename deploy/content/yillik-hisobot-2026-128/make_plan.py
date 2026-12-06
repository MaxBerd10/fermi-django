"""Builds plan.json from the LIVE site's API (read-only, needs the network):  python3 deploy/content/yillik-hisobot-2026-128/make_plan.py

Review of the staff's own additions (2026-12-06): the texts they put on the site after the apostrophe normalisation of 2026-11-18 use the look-alikes of the Uzbek apostrophe (U+2018 ‘,
U+2019 ’, U+02BC ʼ) instead of the one the whole site uses, U+02BB ʻ (the three news posts of 1-2 December, the mission statement of the institute page ...). Replaced in the Uzbek texts of the
menu / department / faculty pages and of the news published since 2026-11-15 (see apostrophe_rules.py). One more fix: the English mission statement spelled the city 'Ferghana', the whole site
(title, header, pages) writes 'Fergana'.
Every op: {slug, order, lang, field, [index,] old, new} for a block, {model, pk, field, old, new} for a field of a news post."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from apostrophe_rules import fix  # noqa: E402

NEWS_SINCE = "2026-11-15"


def api(path):
    for _ in range(5):
        text = subprocess.run(["curl", "-s", "--max-time", "90", "https://fermi.uz/api/v1/" + path + ("&" if "?" in path else "?") + "v=128"], capture_output=True, text=True).stdout
        try:
            data = json.loads(text)
            if isinstance(data, dict) and set(data) <= {"error", "detail"}:
                time.sleep(5); continue
            time.sleep(0.5)
            return data
        except ValueError:
            time.sleep(3)
    raise SystemExit("API did not answer: " + path)


pages = {}  # page slug -> blocks
menu = api("menu/?page_size=500")
menu = menu if isinstance(menu, list) else menu.get("results", [])
menu_slugs = set()


def walk(items):
    for item in items:
        m = re.fullmatch(r"/blog/\d+/([^/?#]+)", item.get("url") or "")
        if m:
            menu_slugs.add(m.group(1))
        walk(item.get("children", []))


walk(menu)
for slug in sorted(menu_slugs):
    d = api("pages/%s/" % slug)
    pages[d["slug"]] = d["blocks"]
for dep in api("departments/"):
    d = api("departments/%s/" % dep["slug"])
    pages[d.get("data", d)["page"]["slug"]] = d.get("data", d)["page"]["blocks"]
faculties = api("faculties/")
for f in faculties if isinstance(faculties, list) else faculties.get("results", []):
    d = api("faculties/%s/" % f["slug"])
    pg = d.get("data", d).get("page") or {}
    if pg.get("slug"):
        pages[pg["slug"]] = pg.get("blocks", [])

news = []  # (id, slug, title_uz, excerpt_uz)
page_number = 1
while True:
    listing = api("news/?page=%d" % page_number)
    for item in listing.get("results", []):
        if (item.get("published_at") or "")[:10] < NEWS_SINCE:
            page_number = None
            continue
        d = api("news/%s/" % item["slug"])
        d = d.get("data", d)
        news.append((d["id"], d["slug"], d["title"]["uz"], d["excerpt"]["uz"]))
        pages[d["page"]["slug"]] = d["page"]["blocks"]
    if page_number is None or not listing.get("next"):
        break
    page_number += 1

ops = []
for slug, blocks in sorted(pages.items()):
    for b in blocks:
        data = (b.get("data") or {}).get("uz") or {}
        kind = b["block_type"]
        if kind in ("heading", "paragraph") and isinstance(data.get("text"), str):
            new = fix(data["text"])
            if new != data["text"]:
                ops.append({"slug": slug, "order": b["order"], "lang": "uz", "field": "text", "old": data["text"], "new": new})
        elif kind == "list":
            for i, item in enumerate(data.get("items", [])):
                if isinstance(item, str) and fix(item) != item:
                    ops.append({"slug": slug, "order": b["order"], "lang": "uz", "field": "items", "index": i, "old": item, "new": fix(item)})
        elif kind == "document" and isinstance(data.get("caption"), str) and fix(data["caption"]) != data["caption"]:
            ops.append({"slug": slug, "order": b["order"], "lang": "uz", "field": "caption", "old": data["caption"], "new": fix(data["caption"])})
for pk, slug, title, excerpt in news:
    for field, value in (("title_uz", title), ("excerpt_uz", excerpt)):
        if fix(value) != value:
            ops.append({"model": "news.NewsPost", "pk": pk, "field": field, "old": value, "new": fix(value)})

# the English mission statement: 'Ferghana' -> 'Fergana' (the site writes Fergana everywhere)
for b in pages["institut-missiyasi-va-kelajak-tasavvuri"]:
    text = ((b.get("data") or {}).get("en") or {}).get("text") or ""
    if b["block_type"] == "paragraph" and "Ferghana" in text:
        ops.append({"slug": "institut-missiyasi-va-kelajak-tasavvuri", "order": b["order"], "lang": "en", "field": "text", "old": text, "new": text.replace("Ferghana", "Fergana")})

Path("deploy/content/yillik-hisobot-2026-128/plan.json").write_text(json.dumps(ops, ensure_ascii=False, indent=1), encoding="utf8")
blocks_n = sum(1 for o in ops if "slug" in o)
print(len(pages), "pages and", len(news), "news posts looked at;", blocks_n, "block texts and", len(ops) - blocks_n, "news fields to fix")
for slug in sorted({o["slug"] for o in ops if "slug" in o}):
    print("   ", slug[:60].ljust(60), sum(1 for o in ops if o.get("slug") == slug))
