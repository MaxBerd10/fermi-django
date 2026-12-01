"""Attach the original PDF to the existing announcement using manage.py shell."""

import os
from pathlib import Path

from django.core.files import File
from django.db import transaction
from django.db.models import Max

from apps.content.models import ContentBlock
from apps.media_lib.models import Document
from apps.news.models import NewsPost

SLUG = "talabalar-uchun-bepul-kiberxavfsizlik-kurslari"
FILENAME = "rezolyutsiya-2026-11-26-21-01-1626.pdf"
CAPTIONS = {
    "uz": "2026-yil 26-noyabrdagi 21-01-1626-son rezolyutsiya",
    "ru": "Резолюция № 21-01-1626 от 26 ноября 2026 года",
    "en": "Resolution No. 21-01-1626 of 26 November 2026",
}


def attach_pdf():
    source_path = os.environ.get("ANNOUNCEMENT_PDF")
    if not source_path or not Path(source_path).is_file():
        raise SystemExit("Set ANNOUNCEMENT_PDF to the path of the original PDF.")

    document = Document(title=CAPTIONS["uz"])
    try:
        with Path(source_path).open("rb") as source, transaction.atomic():
            if source.read(5) != b"%PDF-":
                raise SystemExit("ANNOUNCEMENT_PDF must point to a PDF file.")
            source.seek(0)

            post = NewsPost.objects.select_for_update().get(slug=SLUG)
            blocks = ContentBlock.objects.filter(page_id=post.page_id)
            if blocks.filter(block_type="document", data__uz__caption=CAPTIONS["uz"]).exists():
                print("PDF already attached.")
                return

            document.file.save(FILENAME, File(source), save=False)
            document.save()
            last_order = blocks.aggregate(last_order=Max("order"))["last_order"]
            block = ContentBlock(
                page_id=post.page_id,
                order=0 if last_order is None else last_order + 1,
                block_type="document",
                data={
                    lang: {"document_id": document.pk, "caption": caption}
                    for lang, caption in CAPTIONS.items()
                },
            )
            block.clean()
            block.save()
    except Exception:
        if document.file:
            document.file.delete(save=False)
        raise
    print(f"/detail/{SLUG}?menuId=1844")


attach_pdf()
