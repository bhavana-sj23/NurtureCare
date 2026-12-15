"""Root URL configuration for NurtureCare."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

handler404 = "apps.core.views.error_404_view"
handler500 = "apps.core.views.error_500_view"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    # Serve PWA manifest and service worker at root scope
    path(
        "manifest.json",
        TemplateView.as_view(
            template_name="pwa/manifest.json",
            content_type="application/manifest+json",
        ),
        name="pwa_manifest",
    ),
    path(
        "sw.js",
        TemplateView.as_view(
            template_name="pwa/sw.js",
            content_type="application/javascript",
        ),
        name="pwa_sw",
    ),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("vaccines/", include("apps.vaccines.urls")),
    path("nutrition/", include("apps.nutrition.urls")),
    path("clinics/", include("apps.clinics.urls")),
    path("remedies/", include("apps.remedies.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
