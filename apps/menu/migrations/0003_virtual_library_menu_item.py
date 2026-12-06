from django.db import migrations
from django.db.models import Max

URL = "/virtual-kutubxona"


def add_virtual_library_menu_item(apps, schema_editor):
    """Put "Virtual kutubxona" under the top-level "Talabalar" item. Migration 0002 compared the label exactly, but the live
    label is stored with spaces around it (' Talabalar       '), so it found nothing and silently did nothing: this one
    ignores spaces and capitals, finds the item by its address too, and tells whoever runs `migrate` when it cannot."""
    MenuItem = apps.get_model("menu", "MenuItem")
    menu = MenuItem.objects.using(schema_editor.connection.alias)
    if menu.filter(url=URL).exists():
        return
    students = None
    for item in menu.filter(parent__isnull=True).order_by("order", "pk"):
        if item.label_uz.strip().lower() == "talabalar" or item.url.strip().rstrip("/") == "/talabalar":
            students = item
            break
    if students is None:
        print('\n  WARNING: no top-level "Talabalar" menu item found: "Virtual kutubxona" was NOT added to the menu (add it in the admin: Sayt tuzilmasi > Menyu).')
        return
    last_order = menu.filter(parent=students).aggregate(last=Max("order"))["last"]
    menu.create(
        parent=students,
        url=URL,
        label_uz="Virtual kutubxona",
        label_ru="Виртуальная библиотека",
        label_en="Virtual Library",
        order=(last_order or 0) + 1,
    )


class Migration(migrations.Migration):
    dependencies = [("menu", "0002_virtual_library")]
    operations = [migrations.RunPython(add_virtual_library_menu_item, migrations.RunPython.noop)]
