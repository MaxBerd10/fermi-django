"""Import both campaign videos using manage.py shell."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.files import File
from django.db import transaction
from django.utils import timezone

from apps.content.models import ContentBlock, Page
from apps.media_lib.models import Image, Video
from apps.news.models import NewsCategory, NewsPost


POSTS = (
    (
        "oilaviy-zoravonlikka-befarq-bolmaylik",
        "Rolik_2_v2+.mp4",
        "“Oilani saqlab qolish uchun zo‘ravonlikka chidash kerak” — siz ham shunday fikrdamisiz?",
        [
            "Bu savol bilan ko‘chada turli yoshdagi insonlarga murojaat qildik. Ularning javoblari qanday bo‘ldi? Jamiyatimizda oilaviy zo‘ravonlikka munosabat qanday?",
            "Javoblarni videoda tomosha qiling va o‘z fikringizni izohlarda bildiring.",
            "Unutmang, sog‘lom oilaviy munosabatlar qo‘rquv va bosimga emas, mehr, o‘zaro hurmat hamda ishonchga asoslanadi.",
            "Zo‘ravonlikni oqlamang. Befarq bo‘lmang. Sukut saqlamang.",
        ],
    ),
    (
        "oilada-uy-yumushlari-va-masuliyat",
        "Rolik5.mp4",
        "Erkak kishining ovqat tayyorlashi yoki farzandlarini uxlatishi — oddiy holatmi?",
        [
            "Bu savol bilan ko‘chadagi insonlarga murojaat qildik. Ularning fikricha, oilada erkakning uy yumushlarida ishtirok etishi va farzandlar tarbiyasida mas’uliyatni bo‘lishishi tabiiy holat.",
            "Aslida, bir-biriga ko‘maklashish, uy ishlari va oilaviy mas’uliyatni birgalikda bajarish oilaviy munosabatlarni mustahkamlaydi. Uy yumushlari faqat ayolning vazifasi degan qarashlardan voz kechish ham tenglik va zo‘ravonlikning oldini olish yo‘lidagi muhim qadamdir.",
            "Siz bu haqda qanday fikrdasiz? Videoni tomosha qiling va fikringizni izohlarda qoldiring.",
            "Mazkur videomaterial “Zo‘ravonlikka qarshi 16 kunlik faol harakat” xalqaro kampaniyasi doirasida O‘zbekiston Respublikasi Prezidenti huzuridagi Ijtimoiy himoya milliy agentligi, BMT Aholishunoslik jamg‘armasi (UNFPA) hamda Jahon bankining moliyaviy ko‘magida INSON loyihasi doirasida amalga oshirilayotgan qo‘shma kampaniya doirasida tayyorlandi.",
            "Oilada tenglik — o‘zaro hurmat va ishonch asosidir!",
        ],
    ),
)
LANGUAGES = ("uz", "ru", "en")


def import_posts():
    if not settings.DEBUG and (
        os.environ.get("MODE") != "apply" or not os.environ.get("CAMPAIGN_MEDIA_DIR")
    ):
        raise SystemExit("Set MODE=apply and CAMPAIGN_MEDIA_DIR for the server import.")

    media_dir = Path(os.environ.get("CAMPAIGN_MEDIA_DIR", Path.home() / "Desktop"))
    category = NewsCategory.objects.get(slug="elonlar")
    pending = [post for post in POSTS if not NewsPost.objects.filter(slug=post[0]).exists()]
    saved_files = []
    try:
        with TemporaryDirectory() as temporary_dir, transaction.atomic():
            for slug, filename, title, paragraphs in pending:
                source = media_dir / filename
                poster_path = Path(temporary_dir) / f"{slug}.jpg"
                subprocess.run(
                    ["ffmpeg", "-loglevel", "error", "-ss", "1", "-i", str(source),
                     "-frames:v", "1", "-vf", "scale=720:-2", str(poster_path)],
                    check=True,
                )
                page = Page.objects.create(slug=f"news-{slug}")
                poster = Image(alt_text=title)
                video = Video()
                for media, path, name in ((poster, poster_path, poster_path.name), (video, source, f"{slug}.mp4")):
                    with path.open("rb") as stream:
                        media.file.save(name, File(stream), save=False)
                    saved_files.append((media.file.storage, media.file.name))
                poster.save()
                video.poster = poster
                video.save()
                NewsPost.objects.create(
                    slug=slug, category=category, page=page, cover=poster,
                    published_at=timezone.now(), is_published=True,
                    **{f"title_{language}": title for language in LANGUAGES},
                    **{f"excerpt_{language}": paragraphs[0] for language in LANGUAGES},
                )
                entries = [("video", {"video_id": video.pk})]
                entries.extend(("paragraph", {"text": paragraph}) for paragraph in paragraphs)
                entries.append(("paragraph", {"text": "#ZoravonlikkaQarshimiz #16KunlikFaollik"}))
                for order, (kind, payload) in enumerate(entries):
                    block = ContentBlock(page=page, order=order, block_type=kind,
                                         data={language: payload for language in LANGUAGES})
                    block.clean()
                    block.save()
    except Exception:
        for storage, name in saved_files:
            storage.delete(name)
        raise

    for slug, *_ in POSTS:
        print(f"/detail/{slug}?menuId=1844")


import_posts()
