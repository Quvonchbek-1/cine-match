import json

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


def _ld(data):
    text = json.dumps(data, ensure_ascii=False)
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return mark_safe(f'<script type="application/ld+json">{text}</script>')


@register.simple_tag(takes_context=True)
def movie_jsonld(context, movie, credits=None, user_rating=None, review_count=0):
    base = context.get("SITE_BASE", "")
    data = {
        "@context": "https://schema.org",
        "@type": "TVSeries" if movie.kind == "tv" else "Movie",
        "name": movie.title,
        "url": f"{base}{movie.get_absolute_url()}",
        "description": (movie.overview or "")[:500],
        "genre": [g.name for g in movie.genres.all()],
    }
    if movie.original_title and movie.original_title != movie.title:
        data["alternateName"] = movie.original_title
    if movie.poster_url:
        data["image"] = movie.poster_url
    if movie.release_date:
        data["datePublished"] = movie.release_date.isoformat()
    if movie.runtime and movie.kind == "movie":
        data["duration"] = f"PT{movie.runtime}M"
    if credits:
        data["actor"] = [{"@type": "Person", "name": c.person.name} for c in list(credits)[:10]]
    if user_rating and review_count:
        data["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": round(float(user_rating), 1),
            "bestRating": 10,
            "worstRating": 1,
            "ratingCount": review_count,
        }
    if movie.trailer_key:
        data["trailer"] = {
            "@type": "VideoObject",
            "name": f"{movie.title} — treyler",
            "embedUrl": movie.trailer_embed_url,
            "thumbnailUrl": f"https://i.ytimg.com/vi/{movie.trailer_key}/hqdefault.jpg",
            "uploadDate": (movie.release_date or movie.created_at.date()).isoformat(),
            "description": f"{movie.title} filmining rasmiy treyleri",
        }
    return _ld(data)


@register.simple_tag(takes_context=True)
def site_jsonld(context):
    base = context.get("SITE_BASE", "")
    return _ld({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": context.get("SITE_NAME", ""),
        "url": f"{base}/",
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{base}/qidiruv/?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    })


@register.filter
def rating_class(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "r-none"
    if v >= 7:
        return "r-high"
    if v >= 5:
        return "r-mid"
    return "r-low" if v > 0 else "r-none"


@register.simple_tag(takes_context=True)
def query_with(context, **kwargs):
    """Joriy GET parametrlarini saqlab, berilganlarini almashtiradi (filtr va sahifalash uchun)."""
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    if "page" not in kwargs:
        params.pop("page", None)
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"
