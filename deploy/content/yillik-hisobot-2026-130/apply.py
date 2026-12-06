# The five files of the page ilmiy-konferensiyalar with a letter error in the FILE TITLE (media library, Document.title): see make_plan.py. Only the broken words change; the cards show the
# translated captions, so the page itself looks the same. RUN ANY TIME AFTER scripts 39-129 (no order dependency).
#
# SAFE BY DESIGN: dry (default) writes nothing; a title is changed only if it still is EXACTLY the title of plan.json, otherwise the whole apply is cancelled (nothing is written); apply is one
# transaction with a backup (a second apply is refused); undo puts the old titles back, only where the title still is exactly what this script wrote.
#
#   cd /home/fermi-django && set -a && . /etc/fermi-django.env && set +a
#   MODE=dry   sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-130/apply.py
#   MODE=apply sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-130/apply.py
#   MODE=undo  sudo -E -u www-data .venv/bin/python manage.py shell < deploy/content/yillik-hisobot-2026-130/apply.py
import json
import os

from apps.content.migration_tools import run_modes
from apps.media_lib.models import Document

NAME = "yillik-hisobot-2026-130"
PLAN = json.load(open(os.environ.get("PLAN_FILE", f"deploy/content/{NAME}/plan.json"), encoding="utf8"))


def build(apply):
    rows = {"fixes": []}
    skipped = []
    todo = []
    for op in PLAN:
        document = Document.objects.filter(pk=op["document_id"]).first()
        if document is None or document.title != op["old"]:
            skipped.append((op["document_id"], "the title is not the one of the plan (missing or edited since)"))
            continue
        print("#%-4d %r -> %r" % (op["document_id"], op["old"][:60], op["new"][:60]))
        todo.append((document, op))
    for document_id, why in skipped:
        print("SKIPPED #%d: %s" % (document_id, why))
    print("\n%d title(s) changed, %d skipped." % (len(todo), len(skipped)))
    if apply and skipped:
        raise SystemExit("STOP: some titles were skipped, nothing was written (the transaction is cancelled).")
    if apply:
        for document, op in todo:
            # a queryset update: only the title column is written (Document.save would re-read the file's size)
            Document.objects.filter(pk=document.pk).update(title=op["new"])
            rows["fixes"].append({"document_id": op["document_id"], "old": op["old"], "new": op["new"]})
    return rows


def undo(rows):
    restored = left = 0
    for fix in rows["fixes"]:
        document = Document.objects.filter(pk=fix["document_id"]).first()
        if document is None or document.title != fix["new"]:
            left += 1
            print("left #%s: the title was edited or removed since" % fix["document_id"])
            continue
        Document.objects.filter(pk=document.pk).update(title=fix["old"])
        restored += 1
    print("restored %d, left %d." % (restored, left))


run_modes(NAME, build, undo)
