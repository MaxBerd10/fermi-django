"""The admin panel's quick search (Ctrl K / the box at the top): it has to find the CONTENT staff look for (a news post, a page), not only the
names of the panel's own sections."""
import datetime

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.content.models import Page
from apps.menu.models import MenuItem
from apps.news.models import NewsCategory, NewsPost

User = get_user_model()
URL = "/api/v1/admin/search"


def _client(is_staff=True):
    user = User.objects.create_user(username="staff" if is_staff else "visitor", password="x", is_staff=is_staff)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _news(title, slug, days_ago=0, published=True, category="elonlar"):
    cat, _ = NewsCategory.objects.get_or_create(slug=category, defaults={"name_uz": category, "name_ru": category, "name_en": category})
    page = Page.objects.create(slug=f"news-{slug}")
    return NewsPost.objects.create(
        slug=slug, page=page, category=cat, is_published=published, published_at=timezone.now() - datetime.timedelta(days=days_ago),
        title_uz=title, title_ru=title, title_en=title, excerpt_uz="x", excerpt_ru="x", excerpt_en="x",
    )


@pytest.mark.django_db
def test_closed_to_visitors_and_ordinary_accounts():
    assert APIClient().get(URL, {"q": "innomix"}).status_code == 401
    assert _client(is_staff=False).get(URL, {"q": "innomix"}).status_code == 403


@pytest.mark.django_db
def test_finds_a_news_post_by_a_piece_of_its_title_in_any_case():
    post = _news("InnoMix FJSTI — innovatsion loyihalar tanlovi boshlandi!", "innomix-fjsti", category="tanlovlar-arxivi")
    _news("Boshqa yangilik", "boshqa")
    body = _client().get(URL, {"q": "innomix"}).json()
    assert [item["id"] for item in body["news"]] == [post.pk]
    item = body["news"][0]
    assert item["title"].startswith("InnoMix FJSTI")
    assert item["category"] == "tanlovlar-arxivi" and item["category_name"] == "tanlovlar-arxivi" and item["status"] == 1 and item["date"]


@pytest.mark.django_db
def test_a_draft_is_found_too_and_says_it_is_a_draft():
    _news("Yashirin qoralama", "yashirin", published=False)
    item = _client().get(URL, {"q": "qoralama"}).json()["news"][0]
    assert item["status"] == 0


@pytest.mark.django_db
def test_newest_first_and_at_most_six_news():
    for number in range(9):
        _news(f"Tanlov {number}", f"tanlov-{number}", days_ago=number)
    titles = [i["title"] for i in _client().get(URL, {"q": "tanlov"}).json()["news"]]
    assert titles == [f"Tanlov {number}" for number in range(6)]


@pytest.mark.django_db
def test_finds_a_page_by_its_title_its_address_or_its_menu_label():
    own = Page.objects.create(slug="mening-sahifam", title_uz="Qabul tartibi", title_ru="x", title_en="x")
    imported = Page.objects.create(slug="bakalavriat-uchun-yoriqnoma")
    MenuItem.objects.create(label_uz="Bakalavr uchun yo'riqnoma", label_ru="x", label_en="x", url="/blog/2124/bakalavriat-uchun-yoriqnoma")
    client = _client()
    assert [p["id"] for p in client.get(URL, {"q": "qabul tartibi"}).json()["pages"]] == [own.pk]
    assert [p["id"] for p in client.get(URL, {"q": "mening-sahifam"}).json()["pages"]] == [own.pk]
    found = client.get(URL, {"q": "yo'riqnoma"}).json()["pages"]
    assert [p["id"] for p in found] == [imported.pk]
    assert found[0]["title"] == "Bakalavr uchun yo'riqnoma"  # a page with no title of its own is shown under its menu label


@pytest.mark.django_db
def test_the_body_page_of_a_news_post_is_not_listed_as_a_page():
    _news("Innovatsiya haftaligi", "innovatsiya-haftaligi")
    body = _client().get(URL, {"q": "innovatsiya"}).json()
    assert len(body["news"]) == 1 and body["pages"] == []


@pytest.mark.django_db
@pytest.mark.parametrize("q", ["", " ", "a", "%", "_" * 3])
def test_a_too_short_or_odd_query_returns_empty_lists_not_an_error(q):
    _news("Anatomiya", "anatomiya")
    response = _client().get(URL, {"q": q})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"news", "pages"}
    if len(q.strip()) < 2:
        assert body == {"news": [], "pages": []}


@pytest.mark.django_db
def test_a_very_long_query_is_cut_not_rejected():
    assert _client().get(URL, {"q": "x" * 5000}).status_code == 200
