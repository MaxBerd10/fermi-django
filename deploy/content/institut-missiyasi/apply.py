"""Update the mission statement in the existing institute page."""

import os
import re
from html import unescape

from django.utils.html import strip_tags

from django.db import transaction

from apps.content.models import Page


SLUG = "institut-missiyasi-va-kelajak-tasavvuri"
OLD = {'uz': 'Fargʻona jamoat salomatligi tibbiyot institutining missiyasi — aholi salomatligini muhofaza qilish va mustahkamlash tizimi uchun raqobatbardosh, klinik va jamoat salomatligi kompetensiyalariga ega mutaxassislarni tayyorlash, ilgʻor taʻlim, fan va tibbiy texnologiyalar integratsiyasi asosida hudud va mamlakat sogʻliqni saqlash tizimining samaradorligini oshirishga xizmat qilishdir.', 'ru': 'Миссия Ферганского медицинского института общественного здоровья - подготовка конкурентоспособных специалистов для системы охраны и укрепления здоровья населения с компетенциями клинического и общественного здоровья, содействие повышению эффективности системы здравоохранения региона и страны на основе интеграции передовых образовательных, научных и медицинских технологий.', 'en': 'The mission of the Ferghana Medical Institute of Public Health is to train competitive specialists for the system of protecting and promoting public health with clinical and public health competencies, to help improve the efficiency of the health care system in the region and the country through the integration of advanced educational, scientific, and medical technologies.'}
NEW = {
    "uz": "Farg‘ona jamoat salomatligi tibbiyot institutining missiyasi — dalillarga asoslangan ta’lim, ilmiy tadqiqot va klinik amaliyot uyg‘unligi orqali yuqori malakali tibbiyot mutaxassislarini tayyorlash, kasalliklar profilaktikasini rivojlantirish va aholi salomatligini mustahkamlash.",
    "ru": "Миссия Ферганского медицинского института общественного здоровья — готовить высококвалифицированных медицинских специалистов на основе сочетания доказательного образования, научных исследований и клинической практики, развивать профилактику заболеваний и укреплять здоровье населения.",
    "en": "The mission of the Ferghana Medical Institute of Public Health is to train highly qualified medical professionals by integrating evidence-based education, scientific research, and clinical practice, and to advance disease prevention and improve public health.",
}


def normalize(value):
    text = unescape(strip_tags(value))
    text = re.sub("[‘’ʻʼ]", chr(39), text)
    return " ".join(re.sub("[–—]", "-", text).split())


@transaction.atomic
def update_mission(mode):
    page = Page.objects.select_for_update().get(slug=SLUG)
    matches = {}
    for block in page.blocks.select_for_update().filter(block_type__in=("paragraph", "raw_html")):
        field = "text" if block.block_type == "paragraph" else "html"
        for language, new in NEW.items():
            value = block.data.get(language, {}).get(field, "")
            old = OLD[language]
            if field == "text":
                updated = new if normalize(value) == normalize(old) else value
                found = updated == new
            else:
                updated = re.sub(
                    r"(<p\b[^>]*>)(.*?)(</p\s*>)",
                    lambda m: m[1] + new + m[3] if normalize(m[2]) == normalize(old) else m[0],
                    value,
                    flags=re.IGNORECASE | re.DOTALL,
                )
                found = updated != value or value.count(new) == 1
            if not found:
                continue
            if language in matches:
                raise ValueError(f"Multiple mission statements found for {language}")
            matches[language] = (block, field, updated)

    if "uz" in matches:
        block, field, _ = matches["uz"]
        for language in NEW.keys() - matches.keys():
            value = block.data.get(language, {}).get(field, "")
            if field == "text":
                matches[language] = (block, field, NEW[language])
                continue

            paragraphs = list(re.finditer(
                r"(<p\b[^>]*>)(.*?)(</p\s*>)",
                value,
                flags=re.IGNORECASE | re.DOTALL,
            ))
            mission_start = {
                "ru": r"^(?:миссия|миссией|миссией института)",
                "en": r"^(?:the mission|mission|our mission)",
            }
            candidates = [
                paragraph for paragraph in paragraphs
                if re.match(mission_start[language], normalize(paragraph[2]), re.IGNORECASE)
                and len(normalize(paragraph[2]).split()) > 15
            ]
            if len(candidates) == 1:
                paragraph = candidates[0]
                updated = value[:paragraph.start(2)] + NEW[language] + value[paragraph.end(2):]
                matches[language] = (block, field, updated)

    if matches.keys() != NEW.keys():
        raise ValueError(f"Mission statement not matched for: {NEW.keys() - matches.keys()}")

    changed_blocks = {}
    for language, (block, field, value) in matches.items():
        if block.data[language][field] != value:
            block.data[language][field] = value
            changed_blocks[block.pk] = block
        print(f"{language}: {NEW[language]}")

    if mode == "apply" and changed_blocks:
        for block in changed_blocks.values():
            block.clean()
            block.save(update_fields=["data"])
        page.save(update_fields=["updated_at"])

    print(f"{mode}: {len(changed_blocks)} block(s) {'updated' if mode == 'apply' else 'to update'}")


mode = os.environ.get("MODE", "dry")
if mode not in ("dry", "apply"):
    raise SystemExit("MODE must be dry or apply.")
update_mission(mode)
