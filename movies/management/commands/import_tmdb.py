import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from movies import tmdb
from movies.models import Movie

UZBEK_CATEGORIES = {"uzbek", "uzbek_lang"}


class Command(BaseCommand):
    help = (
        "TMDBdan filmlar import qilish. Misollar:\n"
        "  python manage.py import_tmdb --category popular --category top_rated --pages 50\n"
        "  python manage.py import_tmdb --kind tv --category popular --pages 20\n"
        "  python manage.py import_tmdb --kind both --category uzbek --category uzbek_lang\n"
        "  python manage.py import_tmdb --id 550 --id 27205\n"
        "  python manage.py import_tmdb --category trending --pages 1 --feature 6"
    )

    def add_arguments(self, parser):
        parser.add_argument("--kind", choices=["movie", "tv", "both"], default="movie")
        parser.add_argument("--category", action="append", default=[],
                            help="popular, top_rated, trending, now_playing, upcoming, on_the_air, uzbek, uzbek_lang")
        parser.add_argument("--id", type=int, action="append", default=[], help="TMDB ID (bir necha marta berish mumkin)")
        parser.add_argument("--pages", type=int, default=1, help="Har bir kategoriyadan nechta sahifa (1 sahifa = 20 ta)")
        parser.add_argument("--min-votes", type=int, default=30,
                            help="Kam ovozli (noma'lum) filmlarni o'tkazib yuborish. O'zbek kategoriyalariga qo'llanmaydi")
        parser.add_argument("--update", action="store_true", help="Bazada borlarini ham qayta yangilash")
        parser.add_argument("--workers", type=int, default=8)
        parser.add_argument("--feature", type=int, default=0,
                            help="Ro'yxatdagi birinchi N ta filmni bosh sahifa slayderiga qo'yish (eskilari olib tashlanadi)")
        # eski bayroqlar bilan moslik
        parser.add_argument("--popular", action="store_true", help=argparse_hidden())
        parser.add_argument("--top_rated", action="store_true", help=argparse_hidden())
        parser.add_argument("--trending", action="store_true", help=argparse_hidden())

    def handle(self, *args, **opts):
        if not tmdb.is_configured():
            raise CommandError("TMDB_API_KEY sozlanmagan.")
        categories = list(opts["category"])
        for legacy in ("popular", "top_rated", "trending"):
            if opts[legacy] and legacy not in categories:
                categories.append(legacy)
        kinds = ["movie", "tv"] if opts["kind"] == "both" else [opts["kind"]]

        started = time.time()
        self.listing_errors = 0
        targets = []  # (kind, tmdb_id) tartib bilan
        for kind in kinds:
            targets += [(kind, i) for i in opts["id"]]
            for category in categories:
                targets += self._collect(kind, category, opts)

        # Takrorlarni olib tashlash (tartib saqlanadi)
        seen, ordered = set(), []
        for t in targets:
            if t not in seen:
                seen.add(t)
                ordered.append(t)

        if not opts["update"]:
            existing = set(Movie.objects.filter(tmdb_id__isnull=False).values_list("kind", "tmdb_id"))
            todo = [t for t in ordered if t not in existing]
        else:
            todo = ordered
        self.stdout.write(f"Topildi: {len(ordered)} ta, import qilinadi: {len(todo)} ta")
        if not ordered and self.listing_errors:
            from django.conf import settings
            key = settings.TMDB_API_KEY
            kind_of_key = "Read Access Token" if key.startswith("eyJ") else "API Key" if len(key) == 32 else "noma'lum format"
            raise CommandError(
                f"TMDB ro'yxatlarini olib bo'lmadi — TMDB_API_KEY ni tekshiring "
                f"(kalit turi: {kind_of_key}, uzunligi: {len(key)} belgi)."
            )

        done = failed = 0
        with ThreadPoolExecutor(max_workers=max(1, opts["workers"])) as pool:
            futures = {pool.submit(tmdb.fetch_item, tmdb_id, kind): (kind, tmdb_id) for kind, tmdb_id in todo}
            for future in as_completed(futures):
                kind, tmdb_id = futures[future]
                try:
                    item = future.result()
                    movie = tmdb.save_item(item)
                except Exception as exc:  # bitta film xatosi butun importni to'xtatmasin
                    failed += 1
                    self.stderr.write(f"  ✗ {kind} {tmdb_id}: {exc}")
                    close_old_connections()
                    continue
                done += 1
                if done % 50 == 0:
                    rate = done / max(time.time() - started, 1)
                    self.stdout.write(f"  … {done}/{len(todo)} ({rate:.1f} ta/s) — oxirgisi: {movie}")

        if opts["feature"]:
            self._refeature(ordered, opts["feature"])

        cache.delete("nav_genres")
        minutes = (time.time() - started) / 60
        self.stdout.write(self.style.SUCCESS(
            f"Tayyor: {done} ta qo'shildi/yangilandi, {failed} ta xato, {minutes:.1f} daqiqa. "
            f"Bazada jami: {Movie.objects.count()} ta."
        ))

    def _collect(self, kind, category, opts):
        if kind == "tv" and category in ("now_playing", "upcoming"):
            return []
        if kind == "movie" and category in ("on_the_air", "airing_today"):
            return []
        uzbek = category in UZBEK_CATEGORIES
        min_votes = 0 if uzbek else opts["min_votes"]
        found, page, total = [], 1, 1
        max_pages = 500 if uzbek else opts["pages"]
        while page <= min(max_pages, total):
            try:
                results, total = tmdb.listing_page(kind, category, page, check_exists=False)
            except tmdb.TMDBError as exc:
                self.stderr.write(f"  ✗ {kind}/{category} sahifa {page}: {exc}")
                self.listing_errors += 1
                break
            for r in results:
                if r["adult"] or not r["has_poster"]:
                    continue
                if r["vote_count"] < min_votes:
                    continue
                found.append((kind, r["tmdb_id"]))
            page += 1
        self.stdout.write(f"{kind}/{category}: {len(found)} ta ({page - 1} sahifa)")
        return found

    def _refeature(self, ordered, n):
        picked = []
        for kind, tmdb_id in ordered:
            m = Movie.objects.filter(kind=kind, tmdb_id=tmdb_id, is_published=True).exclude(backdrop_url="").first()
            if m and m.overview:
                picked.append(m.pk)
            if len(picked) >= n:
                break
        if picked:
            Movie.objects.filter(is_featured=True).exclude(pk__in=picked).update(is_featured=False)
            Movie.objects.filter(pk__in=picked).update(is_featured=True)
            self.stdout.write(f"Slayderga {len(picked)} ta film qo'yildi.")


def argparse_hidden():
    import argparse

    return argparse.SUPPRESS
