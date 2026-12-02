"""Update the Russian and English text of the two published campaign posts."""

from django.db import transaction

from apps.news.models import NewsPost


TRANSLATIONS = {
    "oilaviy-zoravonlikka-befarq-bolmaylik": {
        "ru": (
            "«Чтобы сохранить семью, нужно терпеть насилие». Вы тоже так считаете?",
            "Мы задали этот вопрос прохожим разных возрастов. Как они ответили? Как в нашем обществе относятся к домашнему насилию?",
            "Посмотрите видео и поделитесь своим мнением в комментариях.",
            "Помните, что здоровые семейные отношения строятся на любви, взаимном уважении и доверии, а не на страхе и давлении.",
            "Не оправдывайте насилие. Не оставайтесь равнодушными. Не молчите.",
        ),
        "en": (
            "“You have to put up with abuse to keep the family together.” Do you agree?",
            "We asked people of different ages on the street. How did they respond? How does our society view domestic violence?",
            "Watch the video to hear their answers and share your thoughts in the comments.",
            "Remember that healthy family relationships are built on affection, mutual respect and trust, not fear or pressure.",
            "Don’t excuse abuse. Don’t look the other way. Speak up.",
        ),
    },
    "oilada-uy-yumushlari-va-masuliyat": {
        "ru": (
            "Нормально ли, когда мужчина готовит еду или укладывает детей спать?",
            "Мы задали этот вопрос прохожим. По их мнению, вполне естественно, когда мужчина участвует в домашних делах и разделяет ответственность за воспитание детей.",
            "Взаимная помощь и совместное распределение домашних дел и семейных обязанностей укрепляют отношения. Отказ от представления о том, что домашняя работа лежит только на женщине, помогает укреплять равенство и предотвращать насилие.",
            "Что вы об этом думаете? Посмотрите видео и поделитесь своим мнением в комментариях.",
            "Видео подготовлено в рамках международной кампании «16 дней активных действий против насилия». Совместную кампанию проводят Национальное агентство социальной защиты при Президенте Республики Узбекистан и Фонд ООН в области народонаселения (ЮНФПА) в рамках проекта INSON при финансовой поддержке Всемирного банка.",
            "Равенство в семье — основа взаимного уважения и доверия!",
        ),
        "en": (
            "Is it normal for a man to cook or put his children to bed?",
            "We asked people on the street. They said it was natural for men to help with household chores and share responsibility for raising children.",
            "Helping each other and sharing household chores and family responsibilities strengthens relationships. Moving past the idea that housework is solely a woman’s responsibility is an important step towards equality and preventing violence.",
            "What do you think? Watch the video and share your thoughts in the comments.",
            "This video was produced as part of the international “16 Days of Activism Against Violence” campaign. The National Agency for Social Protection under the President of the Republic of Uzbekistan and the United Nations Population Fund (UNFPA) are running the joint campaign under the INSON project with financial support from the World Bank.",
            "Equality in the family is the foundation of mutual respect and trust!",
        ),
    },
}


@transaction.atomic
def translate_posts():
    for slug, translations in TRANSLATIONS.items():
        post = NewsPost.objects.select_for_update().get(slug=slug)
        blocks = list(post.page.blocks.select_for_update().order_by("order"))
        paragraphs = blocks[1:-1]
        if (
            not paragraphs
            or blocks[0].block_type != "video"
            or any(block.block_type != "paragraph" for block in blocks[1:])
            or blocks[-1].data.get("uz", {}).get("text") != "#ZoravonlikkaQarshimiz #16KunlikFaollik"
            or paragraphs[0].data.get("uz", {}).get("text") != post.excerpt_uz
        ):
            raise ValueError(f"Unexpected campaign content for {slug}")

        fields = []
        for language, (title, *body) in translations.items():
            for field, value in ((f"title_{language}", title), (f"excerpt_{language}", body[0])):
                setattr(post, field, value)
                fields.append(field)
            for block, paragraph in zip(paragraphs, body, strict=True):
                block.data[language] = {**block.data[language], "text": paragraph}

        post.save(update_fields=fields)
        for block in paragraphs:
            block.clean()
            block.save(update_fields=["data"])


translate_posts()
for slug in TRANSLATIONS:
    print(f"RU + EN updated: /detail/{slug}?menuId=1844")
