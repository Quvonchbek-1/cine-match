from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from movies.sitemaps import sitemaps
from movies.views import robots_txt

admin.site.site_header = "CineMatch — admin panel"
admin.site.site_title = "CineMatch admin"
admin.site.index_title = "Boshqaruv"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("", include("movies.urls")),
]

handler404 = "movies.views.page_not_found"
