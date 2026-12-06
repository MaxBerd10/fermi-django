# Review of the staff's own additions (2026-12-06): the Uzbek texts of the 3 news posts of 1-2 December, the mission statement of the institute page and one document caption used the
# look-alikes of the Uzbek apostrophe (U+2018 ‘, U+2019 ’, U+02BC ʼ) instead of the site's U+02BB ʻ (17 block texts + 4 fields of news posts); the English mission statement spelled
# 'Ferghana', the site writes 'Fergana' (2 texts). See make_plan.py and apostrophe_rules.py. RUN AFTER scripts 39-127.
#
# SAFE BY DESIGN: dry (default) writes nothing; a text is changed only if it still is EXACTLY the text of plan.json, otherwise the whole apply is cancelled (nothing is written); apply is one
# transaction with a backup (a second apply is refused); undo puts the old texts back, only where the text still is exactly what this script wrote.
#
#   cd /home/fermi-django && set -a && . /etc/fermi-django.env && set +a
#   MODE=dry   sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-128/apply.py
#   MODE=apply sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-128/apply.py
#   MODE=undo  sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-128/apply.py
import copy
import json
import os

from django.utils import timezone

from apps.content.migration_tools import run_modes
from apps.content.models import ContentBlock, Page

NAME = "yillik-hisobot-2026-128"
PLAN = json.load(open(os.environ.get("PLAN_FILE", f"deploy/content/{NAME}/plan.json"), encoding="utf8"))


from django.apps import apps  # noqa: E402


def build(apply):
    rows = {"fixes": [], "fields": []}
    skipped = []
    blocks = {}
    for op in [o for o in PLAN if "model" in o]:
        obj = apps.get_model(op["model"]).objects.filter(pk=op["pk"]).first()
        current = getattr(obj, op["field"]) if obj is not None else None
        if current != op["old"]:
            skipped.append((op["model"], op["pk"], "-", "the field is not the one of the plan (missing or edited since)"))
            continue
        print("%-18s #%-5s %-11s %r -> %r" % (op["model"], op["pk"], op["field"], op["old"][:30], op["new"][:36]))
        if apply:
            setattr(obj, op["field"], op["new"])
            obj.save(update_fields=[op["field"]])
            rows["fields"].append(op)
    for fix in [o for o in PLAN if "model" not in o]:
        block = blocks.get((fix["slug"], fix["order"])) or ContentBlock.objects.filter(page__slug=fix["slug"], order=fix["order"]).first()
        blocks[(fix["slug"], fix["order"])] = block
        current = (block.data.get(fix["lang"]) or {}).get(fix["field"]) if block is not None else None
        if current is not None and "index" in fix:
            current = current[fix["index"]]
        if current != fix["old"]:
            skipped.append((fix["slug"], fix["order"], fix["lang"], "the text is not the one of the plan (missing or edited since)"))
            continue
        print("%-28s #%-3d %s %-7s %r -> %r" % (fix["slug"][:28], fix["order"], fix["lang"], fix["field"], fix["old"][:34], fix["new"][:40]))
        if apply:
            data = copy.deepcopy(block.data)
            if "index" in fix:
                data[fix["lang"]][fix["field"]][fix["index"]] = fix["new"]
            else:
                data[fix["lang"]][fix["field"]] = fix["new"]
            block.data = data
            rows["fixes"].append({"pk": block.pk, "lang": fix["lang"], "field": fix["field"], "index": fix.get("index"), "old": fix["old"], "new": fix["new"]})
    if apply and not skipped:
        for block in {b.pk: b for b in blocks.values()}.values():
            block.full_clean()
            block.save(update_fields=["data"])
            Page.objects.filter(pk=block.page_id).update(updated_at=timezone.now())
    for slug, order, lang, why in skipped:
        print("SKIPPED %s #%d %s: %s" % (slug, order, lang, why))
    print("\n%d text(s) changed, %d skipped." % (len(PLAN) - len(skipped), len(skipped)))
    if apply and skipped:
        raise SystemExit("STOP: some texts were skipped, nothing was written (the transaction is cancelled).")
    return rows


def undo(rows):
    restored = left = 0
    for op in reversed(rows.get("fields", [])):
        obj = apps.get_model(op["model"]).objects.filter(pk=op["pk"]).first()
        if obj is None or getattr(obj, op["field"]) != op["new"]:
            left += 1
            print("left %s #%s %s: edited or removed since" % (op["model"], op["pk"], op["field"]))
            continue
        setattr(obj, op["field"], op["old"])
        obj.save(update_fields=[op["field"]])
        restored += 1
    blocks = {}
    for fix in rows["fixes"]:
        block = blocks.get(fix["pk"]) or ContentBlock.objects.filter(pk=fix["pk"]).first()
        blocks[fix["pk"]] = block
        now = (block.data.get(fix["lang"]) or {}).get(fix["field"]) if block is not None else None
        if now is not None and fix.get("index") is not None:
            now = now[fix["index"]]
        if block is None or now != fix["new"]:
            left += 1
            print("left block %s %s: the text was edited or removed since" % (fix["pk"], fix["lang"]))
            continue
        data = copy.deepcopy(block.data)
        if fix.get("index") is not None:
            data[fix["lang"]][fix["field"]][fix["index"]] = fix["old"]
        else:
            data[fix["lang"]][fix["field"]] = fix["old"]
        block.data = data
        restored += 1
    for block in blocks.values():
        if block is not None:
            block.save(update_fields=["data"])
    print("restored %d, left %d." % (restored, left))


run_modes(NAME, build, undo)
