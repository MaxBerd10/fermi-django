from django.urls import path
from rest_framework.routers import DefaultRouter

from .admission_results_views import (
    AdminResultCategoryViewSet,
    AdminResultFileViewSet,
    AdminResultsPageViewSet,
)
from .banner_views import AdminBannerViewSet
from .dashboard_views import AdminDashboardView, AdminLocateView
from .library_views import AdminLibraryViewSet
from .search_views import AdminContentSearchView
from .documents_views import AdminDocumentItemViewSet, AdminDocumentViewSet
from .home_views import (
    AdminHomeFactViewSet,
    AdminHomePartnerViewSet,
    AdminHomeProjectViewSet,
    AdminHomeToolViewSet,
    AdminHomeVoiceViewSet,
    AdminHomeWhyViewSet,
)
from .forms_views import (
    AdminAcceptanceViewSet,
    AdminContactViewSet,
    AdminContestSubmissionViewSet,
    AdminVirtualSubmissionViewSet,
)
from .leaders_views import AdminLeaderCategoryViewSet, AdminLeaderViewSet
from .media_content_views import (
    AdminConnectLeaderViewSet,
    AdminCourseViewSet,
    AdminGalleryPhotoViewSet,
    AdminScheduleFileViewSet,
    AdminVideoClipViewSet,
)
from .media_views import MediaListView, MediaUploadView
from .menu_views import AdminMenuMoveView, AdminMenuNodeDetailView, AdminMenuTreeView
from .news_views import AdminPostcategoryViewSet, AdminPostViewSet
from .pages_views import AdminPageViewSet
from .settings_views import (
    AdminCounterViewSet,
    AdminLogoViewSet,
    AdminNetworkViewSet,
    AdminSettingViewSet,
    AdminUsefulSiteViewSet,
)
from .site_texts_views import AdminSiteTextsView
from .structure_views import AdminDepartmentViewSet, AdminFacultyViewSet
from .telegram_views import AdminTelegramBotView, AdminTelegramUserViewSet
from .translate_views import TranslateView
from .users_views import AdminUserViewSet

# trailing_slash=False -- the frontend's generic adminResource client
# (frontend/src/api/admin.ts, carried over unmodified from the old Yii2
# backend's URL convention, same as apps.forms/apps.accounts/apps.site_settings
# elsewhere in this project) calls every admin/<resource> URL without a
# trailing slash. GETs silently survived DRF's default trailing-slash
# redirect (fetch follows it), but POST/PUT/DELETE can't be redirected with
# their body intact -- Django raises instead, so every admin create/update/
# delete was actually failing with a 500 until this matched the rest of the
# project's no-trailing-slash convention.
router = DefaultRouter(trailing_slash=False)
router.register("admin/news", AdminPostViewSet, basename="admin-news")
router.register("admin/postcategories", AdminPostcategoryViewSet, basename="admin-postcategories")
router.register("admin/faculty", AdminFacultyViewSet, basename="admin-faculty")
router.register("admin/departments", AdminDepartmentViewSet, basename="admin-departments")
router.register("admin/gallery-images", AdminGalleryPhotoViewSet, basename="admin-gallery-images")
router.register("admin/videos", AdminVideoClipViewSet, basename="admin-videos")
router.register("admin/courses", AdminCourseViewSet, basename="admin-courses")
router.register("admin/schedules", AdminScheduleFileViewSet, basename="admin-schedules")
router.register("admin/connect-leaders", AdminConnectLeaderViewSet, basename="admin-connect-leaders")
router.register("admin/pages", AdminPageViewSet, basename="admin-pages")
router.register("admin/leaders", AdminLeaderViewSet, basename="admin-leaders")
router.register("admin/leadercategories", AdminLeaderCategoryViewSet, basename="admin-leadercategories")
router.register("admin/library", AdminLibraryViewSet, basename="admin-library")
router.register("admin/documents", AdminDocumentViewSet, basename="admin-documents")
router.register("admin/documents-items", AdminDocumentItemViewSet, basename="admin-documents-items")
router.register("admin/setting", AdminSettingViewSet, basename="admin-setting")
router.register("admin/logo", AdminLogoViewSet, basename="admin-logo")
router.register("admin/counter", AdminCounterViewSet, basename="admin-counter")
router.register("admin/networks", AdminNetworkViewSet, basename="admin-networks")
router.register("admin/useful-sites", AdminUsefulSiteViewSet, basename="admin-useful-sites")
router.register("admin/contacts", AdminContactViewSet, basename="admin-contacts")
router.register("admin/acceptances", AdminAcceptanceViewSet, basename="admin-acceptances")
router.register("admin/virtual-submissions", AdminVirtualSubmissionViewSet, basename="admin-virtual-submissions")
router.register("admin/contest-submissions", AdminContestSubmissionViewSet, basename="admin-contest-submissions")
router.register("admin/corusel", AdminBannerViewSet, basename="admin-corusel")
router.register("admin/home-partners", AdminHomePartnerViewSet, basename="admin-home-partners")
router.register("admin/home-projects", AdminHomeProjectViewSet, basename="admin-home-projects")
router.register("admin/home-voices", AdminHomeVoiceViewSet, basename="admin-home-voices")
router.register("admin/home-facts", AdminHomeFactViewSet, basename="admin-home-facts")
router.register("admin/home-why", AdminHomeWhyViewSet, basename="admin-home-why")
router.register("admin/home-tools", AdminHomeToolViewSet, basename="admin-home-tools")
router.register("admin/telegram-users", AdminTelegramUserViewSet, basename="admin-telegram-users")
router.register("admin/users", AdminUserViewSet, basename="admin-users")
router.register("admin/result-categories", AdminResultCategoryViewSet, basename="admin-result-categories")
router.register("admin/result-files", AdminResultFileViewSet, basename="admin-result-files")
router.register("admin/results-page", AdminResultsPageViewSet, basename="admin-results-page")

urlpatterns = router.urls + [
    path("admin/dashboard", AdminDashboardView.as_view()),
    path("admin/telegram-bot", AdminTelegramBotView.as_view()),
    path("admin/locate", AdminLocateView.as_view()),
    path("admin/search", AdminContentSearchView.as_view()),
    path("admin/site-texts", AdminSiteTextsView.as_view()),
    path("admin/media/list", MediaListView.as_view()),
    path("admin/media/upload", MediaUploadView.as_view()),
    path("admin/translate", TranslateView.as_view()),
    path("admin/menu-tree", AdminMenuTreeView.as_view()),
    path("admin/menu-tree/<int:pk>", AdminMenuNodeDetailView.as_view()),
    path("admin/menu-tree/<int:pk>/move", AdminMenuMoveView.as_view()),
]
