"""The virtual library: the public catalogue (only published records, filters, search, pages) and the staff API that
creates records (only an existing PDF / picture of the media library, nothing else)."""
import pytest
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.documents.models import LibraryPublication

User = get_user_model()
PDF = b"%PDF-1.4 a small test file"


def _file(path: str, content: bytes = PDF) -> str:
    return default_storage.save(path, ContentFile(content))


def _book(title="Anatomiya", **fields):
    values = dict(
        author="Karimov", subject="Anatomiya", publication_type="Darslik", language="Oʻzbek", year=2024,
        pdf=_file(f"uploads/library/{title}.pdf"), published=True,
    )
    values.update(fields)
    return LibraryPublication.objects.create(title=title, **values)


@pytest.fixture
def api():
    return APIClient()


def _admin():
    user = User.objects.create_user(username="admin", password="x", is_staff=True)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return client


# --- the public catalogue ------------------------------------------------------------------------------------------

@pytest.mark.django_db
def test_only_published_records_are_listed(api):
    _book("Ochiq")
    _book("Yopiq", published=False)
    body = api.get("/api/v1/library/").json()
    assert [item["title"] for item in body["items"]] == ["Ochiq"]
    assert body["total"] == 1


@pytest.mark.django_db
def test_newest_year_first_and_title_sort_on_request(api):
    _book("Zoologiya", year=2020)
    _book("Anatomiya", year=2024)
    assert [i["title"] for i in api.get("/api/v1/library/").json()["items"]] == ["Anatomiya", "Zoologiya"]
    assert [i["title"] for i in api.get("/api/v1/library/?sort=title").json()["items"]] == ["Anatomiya", "Zoologiya"]
    _book("Botanika", year=2000)
    assert [i["title"] for i in api.get("/api/v1/library/?sort=title").json()["items"]] == ["Anatomiya", "Botanika", "Zoologiya"]


@pytest.mark.django_db
def test_filters_combine_and_accept_several_values(api):
    _book("A", subject="Anatomiya", language="Oʻzbek", year=2024)
    _book("B", subject="Fiziologiya", language="Rus", year=2023)
    _book("C", subject="Kimyo", language="Inglizcha", year=2023)
    titles = lambda url: sorted(i["title"] for i in api.get(url).json()["items"])  # noqa: E731
    assert titles("/api/v1/library/?subject=Anatomiya&subject=Kimyo") == ["A", "C"]
    assert titles("/api/v1/library/?year=2023") == ["B", "C"]
    assert titles("/api/v1/library/?year=2023&language=Rus") == ["B"]
    junk = api.get("/api/v1/library/?year=abc&year=12345678")
    assert (junk.status_code, junk.json()["items"]) == (200, [])  # a year that does not exist finds nothing; it is not an error


@pytest.mark.django_db
def test_search_ignores_case_and_every_kind_of_apostrophe_and_matches_the_author(api):
    _book("Oʻzbekiston tibbiyoti", author="Aliyev")
    _book("Kimyo", author="G‘ofurov")
    found = lambda q: [i["title"] for i in api.get("/api/v1/library/", {"q": q}).json()["items"]]  # noqa: E731
    assert found("ozbekiston") == ["Oʻzbekiston tibbiyoti"]
    assert found("O'zbekiston") == ["Oʻzbekiston tibbiyoti"]
    assert found("TIBBIYOTI uzbekiston") == []  # every word has to match, in the title or the author
    assert found("tibbiyoti aliyev") == ["Oʻzbekiston tibbiyoti"]
    assert found("gofurov") == ["Kimyo"]


@pytest.mark.django_db
def test_pages_of_twenty_and_a_junk_page_number_means_the_first_page(api):
    for number in range(25):
        _book(f"Kitob {number:02d}", year=2000 + number)
    first = api.get("/api/v1/library/").json()
    assert (len(first["items"]), first["total"], first["total_pages"], first["page"]) == (20, 25, 2, 1)
    assert len(api.get("/api/v1/library/?page=2").json()["items"]) == 5
    assert api.get("/api/v1/library/?page=xyz").json()["page"] == 1
    assert api.get("/api/v1/library/?page=99999").json()["page"] == 2  # past the end: the last page, not an error


@pytest.mark.django_db
def test_saved_ids_show_only_those_records_and_ignore_junk(api):
    a, b = _book("A"), _book("B")
    unpublished = _book("C", published=False)
    ids = f"{a.pk},{unpublished.pk},abc,,-1,{'9' * 30}"
    assert [i["id"] for i in api.get("/api/v1/library/", {"saved_ids": ids}).json()["items"]] == [a.pk]
    assert b.pk not in [i["id"] for i in api.get("/api/v1/library/", {"saved_ids": ids}).json()["items"]]


@pytest.mark.django_db
def test_filter_choices_come_only_from_published_records(api):
    _book("A", subject="Anatomiya", year=2024)
    _book("B", subject="Anatomiya", year=2022)
    _book("Yopiq", subject="Yashirin fan", year=1999, published=False)
    choices = api.get("/api/v1/library/filters/").json()
    assert choices["subject"] == ["Anatomiya"]
    assert choices["year"] == [2024, 2022]
    assert "Yashirin fan" not in str(choices)


@pytest.mark.django_db
def test_a_record_page_exists_only_for_a_published_record(api):
    shown, hidden = _book("Ochiq"), _book("Yopiq", published=False)
    assert api.get(f"/api/v1/library/{shown.pk}/").status_code == 200
    assert api.get(f"/api/v1/library/{hidden.pk}/").status_code == 404


@pytest.mark.django_db
def test_file_addresses_are_paths_on_this_site_not_full_urls(api):
    _book("Ochiq")
    item = api.get("/api/v1/library/").json()["items"][0]
    assert item["pdf"].startswith("/media/uploads/library/")
    assert "://" not in item["pdf"]


# --- the staff API ---------------------------------------------------------------------------------------------------

ADMIN_URL = "/api/v1/admin/library"


def _payload(**extra):
    payload = dict(title="Yangi kitob", subject="Anatomiya", publication_type="Darslik", language="Oʻzbek", year=2024,
                   pdf=_file("uploads/library/yangi.pdf"))
    payload.update(extra)
    return payload


@pytest.mark.django_db
def test_the_staff_api_is_closed_to_visitors_and_ordinary_accounts(api):
    assert api.get(ADMIN_URL).status_code == 401
    user = User.objects.create_user(username="visitor", password="x", is_staff=False)
    ordinary = APIClient()
    ordinary.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    assert ordinary.get(ADMIN_URL).status_code == 403
    assert ordinary.post(ADMIN_URL, _payload(), format="json").status_code == 403


@pytest.mark.django_db
def test_a_record_is_created_from_a_pdf_of_the_media_library_and_its_size_is_measured():
    response = _admin().post(ADMIN_URL, _payload(), format="json")
    assert response.status_code == 201, response.content
    record = LibraryPublication.objects.get(title="Yangi kitob")
    assert record.size_bytes == len(PDF)
    assert record.published is False  # a new record stays hidden until staff publish it


@pytest.mark.django_db
@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: _file("uploads/library/x.txt", PDF), id="not a pdf extension"),
        pytest.param(lambda: _file("uploads/library/fake.pdf", b"<html><script>alert(1)</script>"), id="a page named .pdf"),
        pytest.param(lambda: "uploads/library/does-not-exist.pdf", id="a file that is not there"),
        pytest.param(lambda: _file("other/outside.pdf"), id="outside uploads/"),
        pytest.param(lambda: "uploads/../settings.pdf", id="path traversal"),
        pytest.param(lambda: "uploads\\library\\x.pdf", id="backslashes"),
        pytest.param(lambda: _file("uploads/private/secret.pdf"), id="the private area"),
    ],
)
def test_a_pdf_that_is_not_a_real_pdf_of_the_media_library_is_refused(build):
    response = _admin().post(ADMIN_URL, _payload(pdf=build()), format="json")
    assert response.status_code == 400, response.content
    assert "pdf" in response.json()
    assert LibraryPublication.objects.count() == 0


@pytest.mark.django_db
def test_the_cover_has_to_be_a_picture_of_the_media_library():
    admin = _admin()
    ok = admin.post(ADMIN_URL, _payload(cover=_file("uploads/library/cover.jpg", b"\xff\xd8\xff")), format="json")
    assert ok.status_code == 201, ok.content
    refused = admin.post(ADMIN_URL, _payload(title="Boshqa", cover=_file("uploads/library/cover.exe", b"MZ")), format="json")
    assert refused.status_code == 400
    assert "cover" in refused.json()
