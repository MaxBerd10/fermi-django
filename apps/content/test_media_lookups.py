"""A page with document / image blocks used to look every file up once PER LANGUAGE PER BLOCK (3 x the blocks): a page of 40 blocks was 100+ queries. The same file is now read once per request."""
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.content.models import ContentBlock, Page
from apps.media_lib.models import Document

LANGS = ("uz", "ru", "en")


def test_a_document_shown_in_three_languages_and_twice_on_the_page_is_read_once(db, settings, tmp_path, django_assert_max_num_queries):
    settings.MEDIA_ROOT = tmp_path
    document = Document.objects.create(file=SimpleUploadedFile("a.pdf", b"%PDF-1.4"), title="Hujjat")
    page = Page.objects.create(slug="hujjatlar")
    for order in range(1, 7):  # six cards, two files
        shown = document if order % 2 else Document.objects.create(file=SimpleUploadedFile(f"b{order}.pdf", b"%PDF-1.4"), title=f"H{order}")
        ContentBlock.objects.create(page=page, order=order, block_type="document", data={lang: {"document_id": shown.id, "style": "card", "caption": "c"} for lang in LANGS})
    distinct = len({b.data["uz"]["document_id"] for b in page.blocks.all()})
    with django_assert_max_num_queries(2 + distinct):  # the page, its blocks, one read per distinct file
        body = APIClient().get("/api/v1/pages/hujjatlar/").json()
    assert all(block["data"][lang]["document"]["title"] for block in body["blocks"] for lang in LANGS)
