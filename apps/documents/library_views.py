from django.core.paginator import Paginator
from django.db.models import Q, Value
from django.db.models.functions import Lower, Replace
from rest_framework import serializers
from rest_framework.generics import GenericAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import LibraryPublication


FILTER_FIELDS = {
    "subject": "subject",
    "type": "publication_type",
    "language": "language",
    "year": "year",
}
APOSTROPHES = "'‘’ʻʼ"


class LibraryPublicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryPublication
        fields = [
            "id", "title", "author", "subject", "publication_type", "language",
            "year", "description", "pdf", "cover", "size_bytes",
        ]


class PublishedLibraryView(GenericAPIView):
    queryset = LibraryPublication.objects.filter(published=True)
    serializer_class = LibraryPublicationSerializer
    permission_classes = [AllowAny]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context.pop("request", None)
        return context


class LibraryCatalogView(PublishedLibraryView):
    def get(self, request):
        queryset = self.get_queryset()
        params = request.query_params
        for parameter, field in FILTER_FIELDS.items():
            values = params.getlist(parameter)
            if values:
                if parameter == "year":
                    values = [int(value) for value in values if value.isascii() and value.isdigit() and len(value) <= 4]
                queryset = queryset.filter(**{f"{field}__in": values})

        if "saved_ids" in params:
            ids = [
                int(value) for value in params["saved_ids"].split(",")
                if value.isascii() and value.isdigit() and len(value) <= 18
            ]
            queryset = queryset.filter(pk__in=ids)

        query = (params.get("q") or "")[:255].strip().translate(str.maketrans("", "", APOSTROPHES))
        if query:
            title, author = Lower("title"), Lower("author")
            for mark in APOSTROPHES:
                title = Replace(title, Value(mark), Value(""))
                author = Replace(author, Value(mark), Value(""))
            queryset = queryset.alias(search_title=title, search_author=author)
            for word in query.split():
                queryset = queryset.filter(Q(search_title__icontains=word) | Q(search_author__icontains=word))

        if params.get("sort") == "title":
            queryset = queryset.order_by(Lower("title"), "pk")

        requested_page = params.get("page", "1")
        paginator = Paginator(queryset, 20)
        page_number = int(requested_page) if requested_page.isascii() and requested_page.isdigit() and len(requested_page) <= 12 else 1
        page = paginator.get_page(max(1, page_number))
        return Response({
            "items": self.get_serializer(page.object_list, many=True).data,
            "total": paginator.count,
            "page": page.number,
            "total_pages": paginator.num_pages,
        })


class LibraryFiltersView(PublishedLibraryView):
    def get(self, request):
        queryset = self.get_queryset()
        return Response({
            parameter: list(queryset.order_by("-year" if field == "year" else field).values_list(field, flat=True).distinct())
            for parameter, field in FILTER_FIELDS.items()
        })


class LibraryDetailView(PublishedLibraryView, RetrieveAPIView):
    pass
