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


def find_tmdb_id(title, year):
    data = tmdb._request("/search/movie", query=title, year=year, include_adult="false", language="en-US")
    results = data.get("results", [])
    for r in results:
        if (r.get("release_date") or "")[:4] == str(year):
            return r["id"]
    return results[0]["id"] if results else None


class Command(BaseCommand):
    help = "Qonuniy bepul to'liq filmlarni (Blender ochiq filmlari, Public Domain klassikalar) qo'shadi"

    def handle(self, *args, **opts):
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
                movie = Movie.objects.filter(title=title, year=year).first() or Movie(title=title, year=year)
            movie.video_url = url
            movie.video_license = license_text
            movie.is_published = True
            movie.save()
            done += 1
            self.stdout.write(f"  ✓ {movie} — {url}")
        cache.delete("nav_genres")
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {done} ta to'liq film."))
