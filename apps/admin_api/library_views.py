from pathlib import PurePosixPath

from django.core.files.storage import default_storage
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.documents.models import LibraryPublication
from apps.media_lib.private import is_private_path

from .common import AdminPagination, AdminSearchMixin, IsAdminStaff, media_relative_path


def validate_media(value, extensions):
    name = media_relative_path(value)
    if (
        not name.startswith("uploads/")
        or is_private_path(name)
        or "\\" in name
        or ".." in PurePosixPath(name).parts
        or PurePosixPath(name).suffix.lower() not in extensions
        or not default_storage.exists(name)
    ):
        raise serializers.ValidationError("Media kutubxonasidan mos faylni tanlang.")
    return name


class AdminLibrarySerializer(serializers.ModelSerializer):
    pdf = serializers.CharField(max_length=500)
    cover = serializers.CharField(max_length=500, required=False, allow_blank=True)
    year = serializers.IntegerField(min_value=1, max_value=9999)

    class Meta:
        model = LibraryPublication
        fields = [
            "id", "title", "author", "subject", "publication_type", "language",
            "year", "description", "pdf", "cover", "published",
        ]

    def validate_pdf(self, value):
        name = validate_media(value, {".pdf"})
        with default_storage.open(name, "rb") as file:
            if not file.read(5).startswith(b"%PDF-"):
                raise serializers.ValidationError("Fayl PDF formatida boʻlishi kerak.")
        return name

    def validate_cover(self, value):
        return validate_media(value, {".jpg", ".jpeg", ".png", ".webp", ".avif"}) if value else ""

    def validate(self, attrs):
        if "pdf" in attrs:
            attrs["size_bytes"] = default_storage.size(attrs["pdf"])
        return attrs


class AdminLibraryViewSet(AdminSearchMixin, viewsets.ModelViewSet):
    queryset = LibraryPublication.objects.all()
    serializer_class = AdminLibrarySerializer
    permission_classes = [IsAuthenticated, IsAdminStaff]
    pagination_class = AdminPagination
    search_fields = ("title", "author", "subject")
