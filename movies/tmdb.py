"""TMDB (The Movie Database) API bilan ishlash.

Bepul kalit olish: https://www.themoviedb.org/settings/api
TMDB_API_KEY ga "API Key" (qisqa) yoki "API Read Access Token" (uzun, eyJ... bilan boshlanadi) qo'yish mumkin.
"""
import logging
from datetime import date
from decimal import Decimal

import requests
from django.conf import settings
from django.db import transaction

import threading
import time

from .models import Credit, Genre, Movie, Person, make_slug

log = logging.getLogger(__name__)

API_URL = "https://api.themoviedb.org/3"
IMG_URL = "https://image.tmdb.org/t/p"

# TMDB janr ID lari -> o'zbekcha nomlar (TMDBda o'zbekcha janr nomlari yo'q)
UZ_GENRES = {
    28: "Jangari", 12: "Sarguzasht", 16: "Multfilm", 35: "Komediya", 80: "Kriminal",
    99: "Hujjatli", 18: "Drama", 10751: "Oilaviy", 14: "Fentezi", 878: "Fantastika",
    36: "Tarixiy", 27: "Qo'rqinchli", 10402: "Musiqiy", 9648: "Detektiv", 10749: "Melodrama",
    10770: "Telefilm", 53: "Triller", 10752: "Harbiy", 37: "Vestern",
    10759: "Jangari va sarguzasht", 10762: "Bolalar uchun", 10763: "Yangiliklar",
    10764: "Realiti-shou", 10765: "Fantastika va fentezi", 10766: "Teleserial",
    10767: "Tok-shou", 10768: "Urush va siyosat",
}

US_CERT = {"G": "0+", "PG": "6+", "PG-13": "12+", "R": "16+", "NC-17": "18+",
           "TV-Y": "0+", "TV-Y7": "6+", "TV-G": "0+", "TV-PG": "6+", "TV-14": "14+", "TV-MA": "18+"}


class TMDBError(Exception):
    pass


_local = threading.local()


def is_configured():
    return bool(settings.TMDB_API_KEY)


def _request(path, **params):
    key = settings.TMDB_API_KEY
    if not key:
        raise TMDBError("TMDB_API_KEY sozlanmagan. .env yoki hosting sozlamalariga qo'shing.")
    headers = {"Accept": "application/json"}
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    else:
        params["api_key"] = key
    session = getattr(_local, "session", None)
    if session is None:
        session = _local.session = requests.Session()
    for attempt in range(4):
        try:
            resp = session.get(f"{API_URL}{path}", params=params, headers=headers, timeout=20)
        except requests.RequestException as exc:
            if attempt == 3:
                raise TMDBError(f"TMDB bilan bog'lanib bo'lmadi: {exc}") from exc
            time.sleep(2 * (attempt + 1))
            continue
        if resp.status_code == 429 or resp.status_code >= 500:
            if attempt == 3:
                break
            time.sleep(float(resp.headers.get("Retry-After", 2 * (attempt + 1))))
            continue
        break
    if resp.status_code == 401:
        raise TMDBError("TMDB kaliti noto'g'ri (401).")
    if resp.status_code == 404:
        raise TMDBError("TMDBda bunday film topilmadi (404).")
    if resp.status_code >= 400:
        raise TMDBError(f"TMDB xatosi: {resp.status_code}")
    return resp.json()


def img(path, size="w500"):
    return f"{IMG_URL}/{size}{path}" if path else ""


def _lang():
    return settings.TMDB_LANGUAGES[0] if settings.TMDB_LANGUAGES else "en-US"


def search(query, kind="movie", page=1):
    data = _request(f"/search/{kind}", query=query, page=page, language=_lang(), include_adult="false")
    return [_short(item, kind) for item in data.get("results", [])]


def listing_page(kind="movie", category="popular", page=1, check_exists=True):
    """Bitta sahifa natijalari va umumiy sahifalar soni.

    category: popular | top_rated | trending | now_playing | upcoming | on_the_air | airing_today | uzbek
    """
    if category == "trending":
        data = _request(f"/trending/{kind}/week", page=page, language=_lang())
    elif category == "uzbek":
        # O'zbekistonda ishlangan filmlar/seriallar
        data = _request(f"/discover/{kind}", page=page, language=_lang(), with_origin_country="UZ",
                        sort_by="popularity.desc", include_adult="false")
    elif category == "uzbek_lang":
        # O'zbek tilida suratga olingan (boshqa davlatlarda ham)
        data = _request(f"/discover/{kind}", page=page, language=_lang(), with_original_language="uz",
                        sort_by="popularity.desc", include_adult="false")
    else:
        data = _request(f"/{kind}/{category}", page=page, language=_lang())
    results = [_short(item, kind, check_exists) for item in data.get("results", [])]
    return results, min(data.get("total_pages") or 1, 500)


def listing(kind="movie", category="popular", page=1, check_exists=True):
    return listing_page(kind, category, page, check_exists)[0]


def _short(item, kind, check_exists=True):
    title = item.get("title") or item.get("name") or ""
    released = item.get("release_date") or item.get("first_air_date") or ""
    return {
        "tmdb_id": item["id"],
        "kind": kind,
        "title": title,
        "original_title": item.get("original_title") or item.get("original_name") or "",
        "year": released[:4],
        "poster": img(item.get("poster_path"), "w185"),
        "rating": item.get("vote_average") or 0,
        "vote_count": item.get("vote_count") or 0,
        "has_poster": bool(item.get("poster_path")),
        "adult": bool(item.get("adult")),
        "exists": Movie.objects.filter(kind=kind, tmdb_id=item["id"]).exists() if check_exists else None,
    }


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _age_rating(data, kind):
    if kind == "movie":
        entries = (data.get("release_dates") or {}).get("results", [])
        by_country = {e["iso_3166_1"]: [d.get("certification") for d in e.get("release_dates", []) if d.get("certification")]
                      for e in entries}
    else:
        entries = (data.get("content_ratings") or {}).get("results", [])
        by_country = {e["iso_3166_1"]: [e.get("rating")] if e.get("rating") else [] for e in entries}
    ru = by_country.get("RU") or []
    if ru:
        cert = ru[0]
        return cert if cert.endswith("+") else f"{cert}+"
    us = by_country.get("US") or []
    if us:
        return US_CERT.get(us[0], "")
    return ""


def _pick_trailer(videos):
    results = [v for v in (videos or {}).get("results", []) if v.get("site") == "YouTube"]
    langs = [lang.split("-")[0] for lang in settings.TMDB_LANGUAGES]

    def score(v):
        lang_rank = langs.index(v.get("iso_639_1")) if v.get("iso_639_1") in langs else len(langs)
        type_rank = 0 if v.get("type") == "Trailer" else 1 if v.get("type") == "Teaser" else 2
        return (type_rank, lang_rank, 0 if v.get("official") else 1)

    results.sort(key=score)
    return results[0]["key"] if results else ""


def sync_genres(items):
    genres = []
    for g in items:
        name = UZ_GENRES.get(g["id"], g.get("name", ""))
        genre, _ = Genre.objects.get_or_create(tmdb_id=g["id"], defaults={"name": name})
        genres.append(genre)
    return genres


def fetch_item(tmdb_id, kind="movie"):
    """Faqat TMDBdan ma'lumot oladi (bazaga tegmaydi, parallel ishlatish mumkin). dict qaytaradi."""
    if kind not in ("movie", "tv"):
        raise TMDBError("kind 'movie' yoki 'tv' bo'lishi kerak")
    extra = "credits,videos,external_ids," + ("release_dates" if kind == "movie" else "content_ratings")
    video_langs = ",".join(sorted({lang.split("-")[0] for lang in settings.TMDB_LANGUAGES})) + ",null"

    languages = settings.TMDB_LANGUAGES or ["en-US"]
    data = _request(f"/{kind}/{tmdb_id}", language=languages[0], append_to_response=extra,
                    include_video_language=video_langs)

    title = data.get("title") or data.get("name") or ""
    overview = data.get("overview") or ""
    tagline = data.get("tagline") or ""
    # Tavsif bo'lmasa keyingi tillarni sinab ko'ramiz
    for lang in languages[1:]:
        if overview:
            break
        alt = _request(f"/{kind}/{tmdb_id}", language=lang)
        overview = alt.get("overview") or ""
        if overview:
            title = alt.get("title") or alt.get("name") or title
            tagline = alt.get("tagline") or tagline

    released = _parse_date(data.get("release_date") or data.get("first_air_date"))
    runtime = data.get("runtime")
    if kind == "tv":
        runtimes = data.get("episode_run_time") or []
        runtime = runtimes[0] if runtimes else None

    imdb_id = data.get("imdb_id") or (data.get("external_ids") or {}).get("imdb_id") or ""

    origin = list(data.get("origin_country") or [])
    if not origin:
        origin = [c.get("iso_3166_1") for c in data.get("production_countries", []) if c.get("iso_3166_1")]
    if data.get("original_language") == "uz" and "UZ" not in origin:
        origin.append("UZ")

    cast, seen = [], set()
    for c in (data.get("credits") or {}).get("cast", []):
        if c["id"] in seen:  # bir aktyor ikki rolda bo'lishi mumkin
            continue
        seen.add(c["id"])
        cast.append({
            "tmdb_id": c["id"],
            "name": (c.get("name") or "")[:200],
            "photo_url": img(c.get("profile_path"), "w185"),
            "department": (c.get("known_for_department") or "")[:100],
            "character": (c.get("character") or "")[:255],
        })
        if len(cast) >= 15:
            break

    return {
        "tmdb_id": tmdb_id,
        "kind": kind,
        "fields": {
            "title": title[:255],
            "original_title": (data.get("original_title") or data.get("original_name") or "")[:255],
            "tagline": tagline[:255],
            "overview": overview,
            "poster_url": img(data.get("poster_path"), "w500"),
            "backdrop_url": img(data.get("backdrop_path"), "w1280"),
            "release_date": released,
            "year": released.year if released else None,
            "runtime": runtime,
            "countries": ", ".join(c.get("name", "") for c in data.get("production_countries", []))[:255],
            "rating": Decimal(str(round(data.get("vote_average") or 0, 1))),
            "vote_count": data.get("vote_count") or 0,
            "imdb_id": (imdb_id or "")[:20],
            "origin_country": ",".join(origin)[:50],
            "original_language": (data.get("original_language") or "")[:10],
        },
        "age_rating": _age_rating(data, kind),
        "trailer_key": _pick_trailer(data.get("videos")),
        "genres": data.get("genres", []),
        "cast": cast,
    }


def _person_slug(name, tmdb_id):
    return f"{make_slug(name) or 'aktyor'}-{tmdb_id}"[:220]


@transaction.atomic
def save_item(item, with_cast=True):
    """fetch_item natijasini bazaga yozadi (kam so'rov bilan). Movie qaytaradi."""
    kind, tmdb_id = item["kind"], item["tmdb_id"]
    movie = Movie.objects.filter(kind=kind, tmdb_id=tmdb_id).first()
    if movie is None:
        movie = Movie(kind=kind, tmdb_id=tmdb_id)
    for field, value in item["fields"].items():
        setattr(movie, field, value)
    if not movie.age_rating:
        movie.age_rating = item["age_rating"]
    if not movie.trailer_key:
        movie.trailer_key = item["trailer_key"]
    movie.save()

    movie.genres.set(sync_genres(item["genres"]))

    if with_cast:
        cast = item["cast"]
        ids = [c["tmdb_id"] for c in cast]
        existing = {p.tmdb_id: p for p in Person.objects.filter(tmdb_id__in=ids)}
        new = [
            Person(tmdb_id=c["tmdb_id"], name=c["name"], photo_url=c["photo_url"], department=c["department"],
                   slug=_person_slug(c["name"], c["tmdb_id"]))
            for c in cast if c["tmdb_id"] not in existing
        ]
        if new:
            Person.objects.bulk_create(new, ignore_conflicts=True)
            existing.update({p.tmdb_id: p for p in Person.objects.filter(tmdb_id__in=[p.tmdb_id for p in new])})
        movie.credits.all().delete()
        Credit.objects.bulk_create([
            Credit(movie=movie, person=existing[c["tmdb_id"]], character=c["character"], order=i)
            for i, c in enumerate(cast) if c["tmdb_id"] in existing
        ])

    log.info("TMDB import: %s (%s %s)", movie, kind, tmdb_id)
    return movie


def import_item(tmdb_id, kind="movie", with_cast=True):
    """TMDBdan bitta film/serialni olib, bazaga qo'shadi yoki yangilaydi. Movie qaytaradi."""
    return save_item(fetch_item(tmdb_id, kind), with_cast=with_cast)
