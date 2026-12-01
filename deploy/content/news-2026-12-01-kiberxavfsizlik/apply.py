"""Load the student announcement with manage.py shell. Set MODE=apply to save it."""

import os

from django.db import transaction
from django.utils import timezone

from apps.content.models import ContentBlock, Page
from apps.news.models import NewsCategory, NewsPost

SLUG = "talabalar-uchun-bepul-kiberxavfsizlik-kurslari"
TITLE = {
    "uz": "Talabalar uchun bepul kiberxavfsizlik kurslari va IT-sertifikat olish imkoniyatlari",
    "ru": "Бесплатные курсы по кибербезопасности и возможности получения ИТ-сертификатов для студентов",
    "en": "Free cybersecurity courses and IT certification opportunities for students",
}
INTRO = {
    "uz": "Talabalar kiberxavfsizlik va maʼlumotlarni himoya qilish bo‘yicha bepul onlayn kurslar va videodarslardan foydalanishlari mumkin. Quyidagi platformalar Taʼlim va ilm-fan vazirligining 2026-yil 24-noyabrdagi 02-3020-son xatida tavsiya etilgan.",
    "ru": "Студентам доступны бесплатные онлайн-курсы и видеоуроки по кибербезопасности и защите данных. Эти платформы рекомендованы в письме Министерства образования и науки от 24 ноября 2026 года № 02-3020.",
    "en": "Students can access free online courses and video lessons on cybersecurity and data protection. The platforms below were recommended in the Ministry of Education and Science’s letter dated 24 November 2026, No. 02-3020.",
}
BLOCKS = (
    ("paragraph", INTRO),
    ("heading", {"uz": "Bepul taʼlim resurslari", "ru": "Бесплатные учебные ресурсы", "en": "Free learning resources"}),
    ("paragraph", {
        "uz": "[aileaders.uz](https://aileaders.uz/) — vazirlik xatida kiberxavfsizlik va maʼlumotlarni himoya qilish bo‘yicha 30 ta bepul onlayn kurs ko‘rsatilgan.",
        "ru": "[aileaders.uz](https://aileaders.uz/) — в письме министерства указаны 30 бесплатных онлайн-курсов по кибербезопасности и защите данных.",
        "en": "[aileaders.uz](https://aileaders.uz/) — the ministry’s letter lists 30 free online courses on cybersecurity and data protection.",
    }),
    ("paragraph", {
        "uz": "[it-istedod.uz](https://it-istedod.uz/) — portalning «Video resurslar» bo‘limida kiberxavfsizlikka oid 20 ta ochiq videodars borligi xatda qayd etilgan.",
        "ru": "[it-istedod.uz](https://it-istedod.uz/) — по данным письма, в разделе «Видеоресурсы» доступны 20 открытых видеоуроков по кибербезопасности.",
        "en": "[it-istedod.uz](https://it-istedod.uz/) — according to the letter, the portal’s Video Resources section offers 20 open cybersecurity lessons.",
    }),
    ("heading", {"uz": "Xalqaro IT-sertifikat xarajatlari", "ru": "Расходы на международные ИТ-сертификаты", "en": "International IT certification costs"}),
    ("paragraph", {
        "uz": "Vazirlik xatida 14 yoshdan 30 yoshgacha bo‘lgan fuqarolar xalqaro IT-sertifikat olish va tegishli kurslarda o‘qish xarajatlarini belgilangan tartibda qoplash uchun murojaat qilishi mumkinligi qayd etilgan.",
        "ru": "В письме министерства указано, что граждане от 14 до 30 лет могут обратиться за возмещением расходов на получение международных ИТ-сертификатов и обучение на соответствующих курсах в установленном порядке.",
        "en": "The ministry’s letter notes that citizens aged 14 to 30 can apply under the established procedure for reimbursement of international IT certification and related course costs.",
    }),
)


def load_announcement():
    mode = os.environ.get("MODE", "dry")
    if mode not in {"dry", "apply"}:
        raise SystemExit("MODE must be dry or apply.")

    with transaction.atomic():
        category = NewsCategory.objects.get(slug="elonlar")
        if NewsPost.objects.filter(slug=SLUG).exists():
            print(f"Announcement already exists: /detail/{SLUG}?menuId=1844")
            return
        page = Page(slug=f"news-{SLUG}")
        post = NewsPost(
            slug=SLUG,
            page=page,
            category=category,
            published_at=timezone.now(),
            is_published=True,
            **{f"title_{lang}": value for lang, value in TITLE.items()},
            **{f"excerpt_{lang}": value for lang, value in INTRO.items()},
        )
        blocks = [
            ContentBlock(
                page=page,
                order=order,
                block_type=kind,
                data={lang: {"text": value} for lang, value in texts.items()},
            )
            for order, (kind, texts) in enumerate(BLOCKS)
        ]
        for block in blocks:
            block.clean()
        if mode == "dry":
            print(f"Dry run: {TITLE['uz']} ({category.name_uz}, {len(blocks)} blocks)")
            return

        page.save()
        post.page = page
        post.full_clean()
        post.save()
        for block in blocks:
            block.save()
        print(f"/detail/{SLUG}?menuId=1844")


load_announcement()
