from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Genre, Movie, Person

PROTOCOL = "http" if settings.DEBUG else "https"


class MovieSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9
    protocol = PROTOCOL
    limit = 5000

    def items(self):
        return Movie.published.order_by("-updated_at")

    def lastmod(self, obj):
        return obj.updated_at


class GenreSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.6
    protocol = PROTOCOL

    def items(self):
        return Genre.objects.filter(movies__is_published=True).distinct().order_by("pk")


class PersonSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.4
    protocol = PROTOCOL
    limit = 5000

    def items(self):
        return Person.objects.filter(movies__is_published=True).distinct().order_by("pk")


class StaticSitemap(Sitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = PROTOCOL

    def items(self):
        return ["home", "movie_list", "series_list", "uzbek_list", "free_list", "about"]

    def location(self, item):
        return reverse(item)


sitemaps = {
    "static": StaticSitemap,
    "films": MovieSitemap,
    "genres": GenreSitemap,
    "people": PersonSitemap,
}
