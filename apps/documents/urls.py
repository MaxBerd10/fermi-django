from django.urls import path
from rest_framework.routers import DefaultRouter

from .library_views import LibraryCatalogView, LibraryDetailView, LibraryFiltersView
from .views import DocumentViewSet

router = DefaultRouter()
router.register("documents", DocumentViewSet, basename="document")

urlpatterns = [
    path("library/", LibraryCatalogView.as_view(), name="library-catalog"),
    path("library/filters/", LibraryFiltersView.as_view(), name="library-filters"),
    path("library/<int:pk>/", LibraryDetailView.as_view(), name="library-detail"),
    *router.urls,
]
