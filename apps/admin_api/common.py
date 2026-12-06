"""Shared plumbing for every admin_api resource endpoint -- see
frontend/src/api/admin.ts::adminResource() for the exact contract every
view here has to satisfy (list/get/create/update/delete against
/api/v1/admin/<resource>, all requiring a signed-in staff user)."""
from urllib.parse import unquote, urlparse

from django.conf import settings
from django.db.models import Q
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission

from apps.content.admin_content import blocks_to_html, write_blocks_from_html
from apps.media_lib.models import Document, Image


class AdminPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "pageSize"
    max_page_size = 200


class AdminSearchMixin:
    """The admin list pages' "Qidirish" box sends ?search=<text>; without this,
    every resource but users silently ignored it and returned the whole list --
    so finding one news post among hundreds meant paging through all of them.
    Case-insensitive substring match over `search_fields`, any one hit suffices."""

    search_fields: tuple[str, ...] = ()

    def get_queryset(self):
        queryset = super().get_queryset()
        term = (self.request.query_params.get("search") or "").strip()
        if term and self.search_fields:
            condition = Q()
            for field in self.search_fields:
                condition |= Q(**{f"{field}__icontains": term})
            queryset = queryset.filter(condition)
        return queryset


class IsAdminStaff(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


def media_relative_path(value: str) -> str:
    """Normalizes whatever an admin form sends back for a media field to a
    MEDIA_ROOT-relative storage path. MediaPicker/uploads hand over a bare
    path ("uploads/admin/a.jpg"), but a record opened for editing echoes
    back the absolute URL its serializer produced
    ("http://host/media/uploads/admin/a.jpg") -- without this, re-saving an
    untouched form stored that URL as a new, broken Image row."""
    value = (value or "").strip()
    if value.startswith(("http://", "https://")):
        value = urlparse(value).path
    value = unquote(value)
    media_prefix = "/" + settings.MEDIA_URL.strip("/") + "/"
    if value.startswith(media_prefix):
        value = value[len(media_prefix):]
    return value.lstrip("/")


def resolve_or_create_image(path: str | None) -> Image | None:
    """MediaPicker (see its own docstring) hands back a bare storage path,
    not an Image id -- a field bound to it (e.g. NewsPost.cover) needs a
    real Image row to point its FK at. Reuses one if this exact file was
    already picked for something else; otherwise wraps the already-
    uploaded file (it exists on disk via MediaUploadView/MediaLibraryModal
    already) in a new Image row rather than re-uploading it."""
    if not path:
        return None
    path = media_relative_path(path)
    existing = Image.objects.filter(file=path).first()
    if existing:
        return existing
    image = Image(file=path, alt_text="")
    image.save()
    return image


def resolve_or_create_document(path: str | None) -> Document | None:
    """Same idea as resolve_or_create_image, for a "media" field bound to
    a Document FK (e.g. ScheduleFile.document)."""
    if not path:
        return None
    path = media_relative_path(path)
    existing = Document.objects.filter(file=path).first()
    if existing:
        return existing
    document = Document(file=path, title="")
    document.save()
    return document


class SingletonAdminViewSet:
    """For a one-row config resource (setting/logo/counter -- see
    SingletonFormPage.tsx, which always lists then updates id=1, never
    creates/deletes). `model` must be a models.Model with a get_solo()
    classmethod (see site_settings/models.py::_SingletonModel) that
    get-or-creates that one row -- called here so the very first GET
    (before anyone has ever saved anything) still finds a real row to
    return instead of an empty list the frontend can't PUT to."""

    model = None
    # One record that always exists: it is read and changed, never created (a second POST was a 500 "duplicate key") or deleted.
    http_method_names = ["get", "put", "patch", "head", "options"]

    def get_queryset(self):
        self.model.get_solo()
        return self.model.objects.all()


class OwnedPageCleanupMixin:
    """For a ViewSet whose model owns a Page via OneToOneField(on_delete=
    PROTECT) (Faculty/Department/NewsPost -- see their own models.py):
    deleting the parent through this API must also delete its Page, or
    PROTECT leaves it behind forever with nothing pointing at it -- a
    permanent leak that (worse) starts showing up in the standalone
    "Sahifalar" list (AdminPageViewSet's queryset can't tell an orphan
    like that from a real standalone page)."""

    def perform_destroy(self, instance):
        page = instance.page
        instance.delete()
        page.delete()


class PageContentSerializerMixin:
    """For any admin resource whose "lang-html" body field (see
    entityConfigs.ts) is really `obj.page.blocks` under the hood (Faculty,
    Department, ...): declare content_uz/content_ru/content_en as
    SerializerMethodField() in the subclass and it'll resolve through
    these two shared methods instead of repeating them per resource."""

    def get_content_uz(self, obj):
        return blocks_to_html(obj.page, "uz", request=self.context.get("request"))

    def get_content_ru(self, obj):
        return blocks_to_html(obj.page, "ru", request=self.context.get("request"))

    def get_content_en(self, obj):
        return blocks_to_html(obj.page, "en", request=self.context.get("request"))

    def save_page_content(self, page):
        request = self.context["request"]
        write_blocks_from_html(page, {
            "uz": request.data.get("content_uz") or "",
            "ru": request.data.get("content_ru") or "",
            "en": request.data.get("content_en") or "",
        })
