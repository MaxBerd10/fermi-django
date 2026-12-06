"""The data migration that puts "Virtual kutubxona" under "Talabalar" of the menu.

Migration 0002 looked for the label exactly as 'Talabalar', but on the live site it is stored as ' Talabalar       '
(spaces around it): it found nothing and silently did nothing, so the menu never got the item. 0003 matches the label
as people write it (spaces and capitals do not matter) and can run again on a site where 0002 already ran."""
import importlib
from types import SimpleNamespace

import pytest
from django.apps import apps
from django.db import connection

from apps.menu.models import MenuItem

migration = importlib.import_module("apps.menu.migrations.0003_virtual_library_menu_item")
URL = "/virtual-kutubxona"
schema_editor = SimpleNamespace(connection=connection)


def run():
    migration.add_virtual_library_menu_item(apps, schema_editor)


def top(label_uz, url="#", order=0):
    return MenuItem.objects.create(label_uz=label_uz, label_ru="Студенты", label_en="Students", url=url, order=order)


@pytest.mark.django_db
def test_found_even_when_the_label_has_spaces_around_it():
    students = top(" Talabalar       ")
    MenuItem.objects.create(parent=students, label_uz="Bakalavriat", label_ru="x", label_en="x", order=3)
    run()
    added = MenuItem.objects.get(url=URL)
    assert added.parent == students
    assert (added.label_uz, added.label_ru, added.label_en) == ("Virtual kutubxona", "Виртуальная библиотека", "Virtual Library")
    assert added.order == 4  # after the last item of that menu


@pytest.mark.django_db
def test_capitals_do_not_matter_and_the_first_item_of_an_empty_menu_gets_order_one():
    students = top("TALABALAR")
    run()
    assert MenuItem.objects.get(url=URL).parent == students
    assert MenuItem.objects.get(url=URL).order == 1


@pytest.mark.django_db
def test_found_by_its_address_when_the_label_is_different():
    students = top("Studentlar", url="/talabalar/")
    run()
    assert MenuItem.objects.get(url=URL).parent == students


@pytest.mark.django_db
def test_runs_twice_without_a_second_item():
    top(" Talabalar ")
    run()
    run()
    assert MenuItem.objects.filter(url=URL).count() == 1


@pytest.mark.django_db
def test_does_not_add_a_second_item_where_migration_0002_already_added_one():
    students = top("Talabalar")
    MenuItem.objects.create(parent=students, label_uz="Virtual kutubxona", label_ru="x", label_en="x", url=URL, order=9)
    run()
    assert MenuItem.objects.filter(url=URL).count() == 1


@pytest.mark.django_db
def test_a_menu_without_a_students_section_is_left_alone_and_says_so(capsys):
    top("Institut")
    run()
    assert not MenuItem.objects.filter(url=URL).exists()
    assert "Talabalar" in capsys.readouterr().out  # no more silent no-op: the person running migrate is told
