"""Qonuniy ravishda to'liq ko'rsatish mumkin bo'lgan filmlarni qo'shadi.

- Blender Foundation / Blender Studio ochiq filmlari (Creative Commons BY), rasmiy Blender YouTube kanalidan
- Jamoat mulki (Public Domain) klassik filmlar, Internet Archive'dan

python manage.py add_free_films
"""
from django.core.cache import cache
from django.core.management.base import BaseCommand

from movies import tmdb
from movies.models import Movie

BLENDER = "Creative Commons BY — Blender Foundation (ochiq film)"
PD = "Jamoat mulki (Public Domain) — Internet Archive"

# (TMDB qidiruv nomi, yil, video havolasi, litsenziya)
FREE_FILMS = [
    ("Big Buck Bunny", 2008, "https://www.youtube.com/watch?v=aqz-KE-bpKQ", BLENDER),
    ("Elephants Dream", 2006, "https://www.youtube.com/watch?v=TLkA0RELQ1g", BLENDER),
    ("Sintel", 2010, "https://www.youtube.com/watch?v=eRsGyueVLvQ", BLENDER),
    ("Tears of Steel", 2012, "https://www.youtube.com/watch?v=R6MlUcmOul8", BLENDER),
    ("Cosmos Laundromat", 2015, "https://www.youtube.com/watch?v=Y-rmzh0PI3c", BLENDER),
    ("Caminandes 3: Llamigos", 2016, "https://www.youtube.com/watch?v=SkVqJ1SGeL0", BLENDER),
    ("Agent 327: Operation Barbershop", 2017, "https://www.youtube.com/watch?v=mN0zPOpADL4", BLENDER),
    ("Spring", 2019, "https://www.youtube.com/watch?v=WhWc3b3KhnY", BLENDER),
    ("Coffee Run", 2020, "https://www.youtube.com/watch?v=PVGeM40dABA", BLENDER),
    ("Sprite Fright", 2021, "https://www.youtube.com/watch?v=_cMxraX_5RE", BLENDER),
    ("Charge", 2022, "https://www.youtube.com/watch?v=UXqq0ZvbOnk", BLENDER),
    ("Wing It!", 2023, "https://www.youtube.com/watch?v=u9lj-c29dxI", BLENDER),
    ("Night of the Living Dead", 1968, "https://archive.org/details/Night.Of.The.Living.Dead_1080p", PD),
    ("The General", 1926, "https://archive.org/details/The_General_Buster_Keaton", PD),
    ("Nosferatu", 1922, "https://archive.org/details/Nosferatu_DVD_quality", PD),
    ("Battleship Potemkin", 1925, "https://archive.org/details/BattleshipPotemkin", PD),
    ("His Girl Friday", 1940, "https://archive.org/details/his_girl_friday", PD),
    ("Carnival of Souls", 1962, "https://archive.org/details/CarnivalofSouls", PD),
    ("The Phantom of the Opera", 1925, "https://archive.org/details/ThePhantomoftheOpera", PD),
    ("The Lost World", 1925, "https://archive.org/details/lost_world", PD),
    ("Steamboat Bill, Jr.", 1928, "https://archive.org/details/SteamboatBillJr", PD),
    ("The Little Shop of Horrors", 1960, "https://archive.org/details/The.Little.Shop.of.Horrors.60", PD),
]


def _norm(text):
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


def find_tmdb_id(title, year):
    """Faqat nomi va yili (±1) mos kelgan natijani qaytaradi, aks holda None."""
    data = tmdb._request("/search/movie", query=title, include_adult="false", language="en-US")
    want = _norm(title)
    for r in data.get("results", []):
        names = {_norm(r.get("title")), _norm(r.get("original_title"))}
        ryear = (r.get("release_date") or "")[:4]
        if want in names and ryear.isdigit() and abs(int(ryear) - year) <= 1:
            return r["id"]
    return None


def _youtube_images(url):
    from movies.models import extract_youtube_id

    vid = extract_youtube_id(url)
    if not vid:
        return "", ""
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"


class Command(BaseCommand):
    help = "Qonuniy bepul to'liq filmlarni (Blender ochiq filmlari, Public Domain klassikalar) qo'shadi"

    def handle(self, *args, **opts):
        # Avvalgi (ehtimol noto'g'ri topilgan) bog'lanishlarni tozalab, qaytadan biriktiramiz
        urls = [f[2] for f in FREE_FILMS]
        Movie.objects.filter(video_url__in=urls).update(video_url="", video_license="")
        done = 0
        for title, year, url, license_text in FREE_FILMS:
            movie = None
            if tmdb.is_configured():
                try:
                    tmdb_id = find_tmdb_id(title, year)
                    if tmdb_id:
                        movie = tmdb.import_item(tmdb_id, "movie")
                except tmdb.TMDBError as exc:
                    self.stderr.write(f"  ! TMDB {title}: {exc}")
            if movie is None:
                self.stdout.write(f"  · {title}: TMDBda aniq topilmadi, qo'lda yaratiladi")
                movie = Movie.objects.filter(title=title, year=year).first() or Movie(title=title, year=year)
                poster, backdrop = _youtube_images(url)
                movie.poster_url = movie.poster_url or poster
                movie.backdrop_url = movie.backdrop_url or backdrop
            movie.video_url = url
            movie.video_license = license_text
            movie.is_published = True
            movie.save()
            done += 1
            self.stdout.write(f"  ✓ {movie} — {url}")
        cache.delete("nav_genres")
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {done} ta to'liq film."))
