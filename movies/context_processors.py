from django.conf import settings
from django.core.cache import cache
from django.db.models import Count, Q

from .models import Genre


def site(request):
    genres = cache.get("nav_genres")
    if genres is None:
        genres = list(
            Genre.objects.annotate(n=Count("movies", filter=Q(movies__is_published=True)))
            .filter(n__gt=0)
            .order_by("-n")
            .values("name", "slug")[:18]
        )
        cache.set("nav_genres", genres, 300)

    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_BASE": base,
        "CANONICAL_URL": f"{base}{request.path}",
        "GOOGLE_SITE_VERIFICATION": settings.GOOGLE_SITE_VERIFICATION,
        "nav_genres": genres,
    }
