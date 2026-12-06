from django.db import migrations
from django.db.models import Max, Q


def add_virtual_library(apps, schema_editor):
    MenuItem = apps.get_model("menu", "MenuItem")
    menu = MenuItem.objects.using(schema_editor.connection.alias)
    url = "/virtual-kutubxona"
    if menu.filter(url=url).exists():
        return
    students = menu.filter(parent__isnull=True).filter(
        Q(label_uz__iexact="Talabalar") | Q(url__in=["/talabalar", "/talabalar/"])
    ).first()
    if students is None:
        return
    last_order = menu.filter(parent=students).aggregate(last=Max("order"))["last"]
    menu.create(
        parent=students,
        url=url,
        label_uz="Virtual kutubxona",
        label_ru="Виртуальная библиотека",
        label_en="Virtual Library",
        order=(last_order or 0) + 1,
    )


class Migration(migrations.Migration):
    dependencies = [("menu", "0001_initial")]
    operations = [migrations.RunPython(add_virtual_library, migrations.RunPython.noop)]
