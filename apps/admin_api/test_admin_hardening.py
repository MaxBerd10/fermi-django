"""Found by sending every admin endpoint ordinary and awkward requests: three kinds of bare 500 error.
 1. A text longer than its column (a long headline pasted into a title) was a 500 and the form only said "error", nothing was saved.
 2. A POST to a one-record settings page (setting, logo, counter, the results page) was a 500 instead of a plain 405.
 3. A junk ?page= on the list of leader categories was a 500."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.news.models import NewsCategory

User = get_user_model()


def _admin():
    user = User.objects.create_user(username="admin", password="x", is_staff=True)
    client = APIClient(raise_request_exception=False)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


@pytest.mark.django_db
def test_a_title_longer_than_255_letters_is_a_clear_400_not_a_500():
    category = NewsCategory.objects.create(slug="elonlar", name_uz="E", name_ru="E", name_en="E")
    response = _admin().post("/api/v1/admin/news", {"title_uz": "x" * 300, "content_uz": "<p>a</p>", "category_id": category.id}, format="json")
    assert response.status_code == 400, response.content[:200]
    assert "255" in str(response.json())


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/api/v1/admin/result-categories", "/api/v1/admin/courses", "/api/v1/admin/faculty", "/api/v1/admin/departments"])
def test_the_same_for_the_other_resources_with_a_title(url):
    response = _admin().post(url, {"title_uz": "x" * 300, "name_uz": "x" * 300}, format="json")
    assert response.status_code < 500, (url, response.status_code)


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/api/v1/admin/setting", "/api/v1/admin/logo", "/api/v1/admin/counter", "/api/v1/admin/results-page"])
def test_a_one_record_settings_page_cannot_be_created_twice(url):
    client = _admin()
    assert client.get(url).status_code == 200  # opening it makes the one record
    assert client.post(url, {}, format="json").status_code == 405
    assert client.delete(url).status_code in (404, 405)


@pytest.mark.django_db
@pytest.mark.parametrize("query", ["?page=abc", "?page=0", "?page=-3", "?pageSize=abc", "?pageSize=0", "?pageSize=999999999999999999999", "?page=99999999999999999999"])
def test_junk_paging_on_the_leader_categories_is_not_an_error(query):
    response = _admin().get("/api/v1/admin/leadercategories" + query)
    assert response.status_code == 200, (query, response.status_code)
    assert "results" in response.json()


@pytest.mark.django_db
def test_a_video_without_a_link_or_a_file_is_refused_not_saved_empty():
    from apps.video.models import VideoClip

    response = _admin().post("/api/v1/admin/videos", {}, format="json")
    assert response.status_code == 400, response.content[:200]
    assert "url" in response.json()
    assert VideoClip.objects.count() == 0


@pytest.mark.django_db
def test_a_video_link_that_is_not_youtube_is_refused_with_a_clear_message():
    response = _admin().post("/api/v1/admin/videos", {"url": "https://example.com/not-a-video"}, format="json")
    assert response.status_code == 400
    assert "YouTube" in str(response.json()["url"])


@pytest.mark.django_db
def test_a_youtube_video_is_still_saved_and_can_be_edited():
    client = _admin()
    created = client.post("/api/v1/admin/videos", {"url": "https://youtu.be/dQw4w9WgXcQ"}, format="json")
    assert created.status_code == 201, created.content[:200]
    edited = client.put(f"/api/v1/admin/videos/{created.json()['id']}", {"url": "https://youtu.be/dQw4w9WgXcQ"}, format="json")
    assert edited.status_code == 200
    cleared = client.put(f"/api/v1/admin/videos/{created.json()['id']}", {"url": ""}, format="json")
    assert cleared.status_code == 400  # a video must keep a link or a file
