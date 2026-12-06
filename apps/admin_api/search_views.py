from django.db.models import Q
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import Page
from apps.news.models import NewsPost

from .common import IsAdminStaff
from .pages_views import menu_titles_by_slug

MIN_QUERY = 2
MAX_QUERY = 80
NEWS_LIMIT = 6
PAGES_LIMIT = 8


class AdminContentSearchView(APIView):
    """The quick search of the panel (Ctrl K / the box at the top): the news posts and the pages a person is looking for, by what
    they are called. Before this it only found the panel's own SECTIONS ("Yangiliklar", "Sahifalar"), so finding one post meant
    opening the list and searching again."""

    permission_classes = [IsAuthenticated, IsAdminStaff]

    def get(self, request):
        term = (request.query_params.get("q") or "").strip()[:MAX_QUERY]
        if len(term) < MIN_QUERY:
            return Response({"news": [], "pages": []})

        news = (
            NewsPost.objects.filter(
                Q(title_uz__icontains=term) | Q(title_ru__icontains=term) | Q(title_en__icontains=term) | Q(slug__icontains=term)
            )
            .select_related("category")
            .order_by("-published_at", "-pk")[:NEWS_LIMIT]
        )

        titles = menu_titles_by_slug()
        by_menu = [slug for slug, label in titles.items() if term.lower() in label.lower()]
        pages = (
            Page.objects.filter(department__isnull=True, faculty__isnull=True, news_post__isnull=True)
            .filter(
                Q(title_uz__icontains=term) | Q(title_ru__icontains=term) | Q(title_en__icontains=term) | Q(slug__icontains=term) | Q(slug__in=by_menu)
            )
            .order_by("-updated_at", "-pk")[:PAGES_LIMIT]
        )

        return Response({
            "news": [
                {
                    "id": post.pk,
                    "title": post.title_uz or post.slug,
                    "date": post.published_at.isoformat() if post.published_at else None,
                    "category": post.category.slug if post.category else None,
                    "category_name": post.category.name_uz if post.category else None,
                    "status": 1 if post.is_published else 0,
                }
                for post in news
            ],
            "pages": [
                {"id": page.pk, "title": page.title_uz or titles.get(page.slug) or page.slug, "slug": page.slug}
                for page in pages
            ],
        })
