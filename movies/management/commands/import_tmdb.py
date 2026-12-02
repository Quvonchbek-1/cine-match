from django.core.management.base import BaseCommand, CommandError

from movies import tmdb


class Command(BaseCommand):
    help = "TMDBdan filmlar import qilish. Misollar:\n" \
           "  python manage.py import_tmdb --popular --pages 3\n" \
           "  python manage.py import_tmdb --id 550 --id 27205\n" \
           "  python manage.py import_tmdb --kind tv --top_rated --pages 2"

    def add_arguments(self, parser):
        parser.add_argument("--kind", choices=["movie", "tv"], default="movie")
        parser.add_argument("--id", type=int, action="append", default=[], help="TMDB ID (bir necha marta berish mumkin)")
        parser.add_argument("--popular", action="store_true")
        parser.add_argument("--top_rated", action="store_true")
        parser.add_argument("--trending", action="store_true")
        parser.add_argument("--pages", type=int, default=1)
        parser.add_argument("--feature", type=int, default=0, help="Birinchi N ta filmni slayderga qo'yish")

    def handle(self, *args, **opts):
        if not tmdb.is_configured():
            raise CommandError("TMDB_API_KEY sozlanmagan.")
        kind = opts["kind"]
        ids = list(opts["id"])
        categories = [c for c in ("popular", "top_rated", "trending") if opts[c]]
        for category in categories:
            for page in range(1, opts["pages"] + 1):
                ids += [r["tmdb_id"] for r in tmdb.listing(kind, category, page)]

        seen, done = set(), 0
        for tmdb_id in ids:
            if tmdb_id in seen:
                continue
            seen.add(tmdb_id)
            try:
                movie = tmdb.import_item(tmdb_id, kind)
            except tmdb.TMDBError as exc:
                self.stderr.write(f"  ✗ {tmdb_id}: {exc}")
                continue
            done += 1
            if done <= opts["feature"] and movie.backdrop_url:
                movie.is_featured = True
                movie.save(update_fields=["is_featured"])
            self.stdout.write(f"  ✓ {movie}")
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {done} ta import qilindi."))
