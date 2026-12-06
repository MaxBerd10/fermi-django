"""The admin LISTS of news and pages (title, date, status ...) do not need the body of every row. They used to build it anyway (three languages, every
block of every post), which made a list slow, and let one broken picture of one post turn the whole list into a 500 error: nobody could open ANY news."""
import datetime

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.content.models import ContentBlock, Page
from apps.news.models import NewsCategory, NewsPost

User = get_user_model()


def _admin():
    user = User.objects.create_user(username="admin", password="x", is_staff=True)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


def _post():
    cat = NewsCategory.objects.create(slug="elonlar", name_uz="E", name_ru="E", name_en="E")
    page = Page.objects.create(slug="news-bir")
    ContentBlock.objects.create(page=page, order=0, block_type="paragraph", data={lang: {"text": "Matn"} for lang in ("uz", "ru", "en")})
    return NewsPost.objects.create(
        slug="bir", page=page, category=cat, is_published=True, published_at=timezone.now() - datetime.timedelta(days=1),
        title_uz="Bir", title_ru="Bir", title_en="Bir", excerpt_uz="x", excerpt_ru="x", excerpt_en="x",
    )


@pytest.fixture
def bodies_forbidden(monkeypatch):
    """Any attempt to build a body fails the test."""
    def boom(*args, **kwargs):
        raise AssertionError("the list built the body of a row")

    monkeypatch.setattr("apps.admin_api.news_views.blocks_to_html", boom)
    monkeypatch.setattr("apps.admin_api.pages_views.blocks_to_html", boom)


@pytest.mark.django_db
def test_the_news_list_does_not_build_any_body(bodies_forbidden):
    _post()
    response = _admin().get("/api/v1/admin/news")
    assert response.status_code == 200, response.content
    body = response.json()
    row = (body.get("data") or body.get("results"))[0]
    assert row["title_uz"] == "Bir" and row["status"] == 1 and row["category_id"]


@pytest.mark.django_db
def test_the_pages_list_does_not_build_any_body(bodies_forbidden):
    Page.objects.create(slug="mening-sahifam", title_uz="Sahifa", title_ru="x", title_en="x")
    response = _admin().get("/api/v1/admin/pages")
    assert response.status_code == 200, response.content
    body = response.json()
    assert (body.get("data") or body.get("results"))[0]["slug"] == "mening-sahifam"


@pytest.mark.django_db
def test_opening_one_news_post_still_has_its_text():
    post = _post()
    body = _admin().get(f"/api/v1/admin/news/{post.pk}").json()
    body = body.get("data", body)
    assert "Matn" in body["content_uz"]


@pytest.mark.django_db
def test_opening_one_page_still_has_its_text():
    page = Page.objects.create(slug="matnli", title_uz="Matnli", title_ru="x", title_en="x")
    ContentBlock.objects.create(page=page, order=0, block_type="paragraph", data={lang: {"text": "Salom"} for lang in ("uz", "ru", "en")})
    body = _admin().get(f"/api/v1/admin/pages/{page.pk}").json()
    body = body.get("data", body)
    assert "Salom" in body["content_uz"]
