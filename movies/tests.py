from datetime import date
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from . import tmdb
from .models import Favorite, Genre, Movie, Person, Review, extract_youtube_id, make_slug


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
    SECURE_SSL_REDIRECT=False,
)
class SiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.drama = Genre.objects.create(name="Drama")
        cls.movie = Movie.objects.create(
            title="Avatar", original_title="Avatar", release_date=date(2009, 12, 18), rating=7.6,
            vote_count=30000, overview="Pandora sayyorasi haqida.", poster_url="https://image.tmdb.org/t/p/w500/a.jpg",
            backdrop_url="https://image.tmdb.org/t/p/w1280/b.jpg", trailer_key="https://www.youtube.com/watch?v=5PSNL1qE6VY",
            is_featured=True,
        )
        cls.movie.genres.add(cls.drama)
        cls.hidden = Movie.objects.create(title="Yashirin", is_published=False)
        cls.series = Movie.objects.create(title="Шерлок", kind="tv", release_date=date(2010, 7, 25))
        cls.actor = Person.objects.create(name="Sam Worthington")
        cls.movie.credits.create(person=cls.actor, character="Jake", order=0)
        cls.user = User.objects.create_user("ali", password="Parol-12345")

    def test_slug_and_helpers(self):
        self.assertEqual(self.movie.slug, "avatar-2009")
        self.assertEqual(self.movie.year, 2009)
        self.assertEqual(self.movie.trailer_key, "5PSNL1qE6VY")
        self.assertEqual(self.series.slug, "sherlok-2010")
        self.assertEqual(make_slug("Qo'rqinchli"), "qorqinchli")
        self.assertEqual(extract_youtube_id("https://youtu.be/abc123"), "abc123")
        self.assertEqual(extract_youtube_id("https://example.com/x.mp4"), "")
        dup = Movie.objects.create(title="Avatar", release_date=date(2009, 1, 1))
        self.assertEqual(dup.slug, "avatar-2009-2")

    def test_public_pages(self):
        for url in [reverse("home"), reverse("movie_list"), reverse("series_list"),
                    reverse("genre_detail", args=[self.drama.slug]), self.movie.get_absolute_url(),
                    self.actor.get_absolute_url(), reverse("search") + "?q=ava", reverse("about"),
                    reverse("login"), reverse("signup"), "/robots.txt", "/sitemap.xml",
                    reverse("movie_list") + "?yil=2000-2009&sort=rating&janr=drama&page=2"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_detail_content_and_views(self):
        r = self.client.get(self.movie.get_absolute_url())
        self.assertContains(r, "application/ld+json")
        self.assertContains(r, "youtube-nocookie.com/embed/5PSNL1qE6VY")
        self.assertEqual(r["Referrer-Policy"], "strict-origin-when-cross-origin")
        self.client.get(self.movie.get_absolute_url())
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.views, 1)

    def test_unpublished_hidden(self):
        self.assertEqual(self.client.get(self.hidden.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get(reverse("movie_list")), "Yashirin")
        self.assertEqual(self.client.get("/yoq-sahifa/").status_code, 404)

    def test_uzbek_section(self):
        uz = Movie.objects.create(title="Shaytanat", origin_country="UZ", release_date=date(1998, 1, 1))
        self.assertTrue(uz.is_uzbek)
        self.assertFalse(self.movie.is_uzbek)
        r = self.client.get(reverse("uzbek_list"))
        self.assertContains(r, "Shaytanat")
        self.assertNotContains(r, "Avatar")
        self.assertContains(self.client.get(reverse("home")), "O&#x27;zbek kinolari")

    def test_free_films_section(self):
        free = Movie.objects.create(title="Nosferatu", release_date=date(1922, 3, 4),
                                    video_url="https://archive.org/details/Nosferatu_DVD_quality",
                                    video_license="Jamoat mulki (Public Domain) — Internet Archive")
        self.assertEqual(free.video_embed, ("iframe", "https://archive.org/embed/Nosferatu_DVD_quality"))
        r = self.client.get(reverse("free_list"))
        self.assertContains(r, "Nosferatu")
        self.assertNotContains(r, "Avatar")
        r = self.client.get(free.get_absolute_url())
        self.assertContains(r, "archive.org/embed/Nosferatu_DVD_quality")
        self.assertContains(r, "Public Domain")
        self.assertContains(self.client.get(reverse("home")), "To&#x27;liq tomosha qilish mumkin")

    def test_add_free_films_without_tmdb(self):
        from django.core.management import call_command

        from .management.commands.add_free_films import FREE_FILMS
        with self.settings(TMDB_API_KEY=""):
            call_command("add_free_films", stdout=mock.MagicMock(), stderr=mock.MagicMock())
        self.assertEqual(Movie.objects.exclude(video_url="").count(), len(FREE_FILMS))
        # qayta ishga tushirish dublikat yaratmaydi
        call_command("add_free_films", stdout=mock.MagicMock(), stderr=mock.MagicMock())
        self.assertEqual(Movie.objects.exclude(video_url="").count(), len(FREE_FILMS))

    def test_free_film_match_requires_title_and_year(self):
        from .management.commands import add_free_films as cmd
        fake = {"results": [{"id": 1, "title": "Террор", "original_title": "Sprite Fright", "release_date": "2024-01-01"},
                            {"id": 2, "title": "Sprite Fright", "original_title": "Sprite Fright", "release_date": "2021-10-29"}]}
        with mock.patch.object(tmdb, "_request", return_value=fake):
            self.assertEqual(cmd.find_tmdb_id("Sprite Fright", 2021), 2)
            self.assertIsNone(cmd.find_tmdb_id("Charge", 2022))

    def test_search_api(self):
        data = self.client.get(reverse("search_api") + "?q=worth").json()
        self.assertEqual(data["results"][0]["title"], "Avatar")

    def test_sitemap_lists_movie(self):
        self.assertContains(self.client.get("/sitemap.xml"), self.movie.get_absolute_url())

    def test_signup(self):
        r = self.client.post(reverse("signup"), {"username": "vali", "password1": "Kino-sayt-2026", "password2": "Kino-sayt-2026"})
        self.assertRedirects(r, reverse("home"))
        self.assertTrue(User.objects.filter(username="vali").exists())

    def test_favorite_and_review(self):
        self.client.login(username="ali", password="Parol-12345")
        r = self.client.post(reverse("favorite_toggle", args=[self.movie.slug]), HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json(), {"favorite": True})
        self.assertTrue(Favorite.objects.filter(user=self.user, movie=self.movie).exists())
        self.client.post(reverse("favorite_toggle", args=[self.movie.slug]))
        self.assertFalse(Favorite.objects.filter(user=self.user).exists())

        self.client.post(reverse("review_submit", args=[self.movie.slug]), {"rating": 9, "text": "Zo'r"})
        self.client.post(reverse("review_submit", args=[self.movie.slug]), {"rating": 8, "text": "Yaxshi"})
        self.assertEqual(Review.objects.get(user=self.user).rating, 8)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 200)

    def test_login_required(self):
        r = self.client.post(reverse("favorite_toggle", args=[self.movie.slug]))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("login"), r["Location"])

    def test_admin_pages(self):
        User.objects.create_superuser("admin", "a@a.uz", "Admin-12345")
        self.client.login(username="admin", password="Admin-12345")
        self.assertEqual(self.client.get(reverse("admin:movies_movie_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:movies_movie_change", args=[self.movie.pk])).status_code, 200)
        with self.settings(TMDB_API_KEY=""):
            r = self.client.get(reverse("admin:movies_movie_tmdb_import"))
        self.assertContains(r, "TMDB_API_KEY")


FAKE_DETAIL = {
    "id": 19995, "title": "Avatar", "original_title": "Avatar", "overview": "", "tagline": "",
    "release_date": "2009-12-15", "runtime": 162, "vote_average": 7.58, "vote_count": 31000,
    "poster_path": "/p.jpg", "backdrop_path": "/b.jpg", "imdb_id": "tt0499549",
    "production_countries": [{"iso_3166_1": "US", "name": "США"}],
    "genres": [{"id": 28, "name": "боевик"}, {"id": 878, "name": "фантастика"}],
    "credits": {"cast": [
        {"id": 65731, "name": "Sam Worthington", "character": "Jake Sully", "profile_path": "/s.jpg", "known_for_department": "Acting"},
        {"id": 65731, "name": "Sam Worthington", "character": "Narrator", "profile_path": "/s.jpg", "known_for_department": "Acting"},
    ]},
    "videos": {"results": [
        {"site": "YouTube", "type": "Teaser", "key": "TEASER", "iso_639_1": "en", "official": True},
        {"site": "YouTube", "type": "Trailer", "key": "RUTRAILER", "iso_639_1": "ru", "official": True},
    ]},
    "release_dates": {"results": [{"iso_3166_1": "US", "release_dates": [{"certification": "PG-13"}]}]},
}


@override_settings(TMDB_API_KEY="test", TMDB_LANGUAGES=["uz-UZ", "ru-RU", "en-US"])
class TMDBImportTests(TestCase):
    def test_import_item(self):
        def fake(path, **params):
            if params.get("language") == "ru-RU":
                return {"title": "Аватар", "overview": "Бывший морпех...", "tagline": ""}
            return FAKE_DETAIL

        with mock.patch.object(tmdb, "_request", side_effect=fake):
            movie = tmdb.import_item(19995, "movie")
            tmdb.import_item(19995, "movie")  # qayta import dublikat yaratmasligi kerak

        self.assertEqual(Movie.objects.count(), 1)
        self.assertEqual(movie.title, "Аватар")
        self.assertEqual(movie.slug, "avatar-2009")
        self.assertEqual(movie.trailer_key, "RUTRAILER")
        self.assertEqual(movie.age_rating, "12+")
        self.assertEqual(movie.runtime, 162)
        self.assertEqual(sorted(movie.genres.values_list("name", flat=True)), ["Fantastika", "Jangari"])
        self.assertEqual(movie.credits.count(), 1)
        self.assertEqual(movie.credits.first().person.slug, "sam-worthington-65731")
        self.assertTrue(movie.poster_url.endswith("/w500/p.jpg"))
        self.assertEqual(movie.origin_country, "US")

    def test_key_cleanup(self):
        import importlib
        import os

        from kinosayt import settings as s
        cases = {
            " Bearer eyJhbG.ciOi\n JIUz.I1 \n": "eyJhbG.ciOiJIUz.I1",
            "API Read Access Token eyJa.b.c": "eyJa.b.c",
            "API Key 0123456789abcdef0123456789abcdef ": "0123456789abcdef0123456789abcdef",
        }
        for raw, expected in cases.items():
            with mock.patch.dict(os.environ, {"TMDB_API_KEY": raw, "DATABASE_URL": ""}):
                importlib.reload(s)
                self.assertEqual(s.TMDB_API_KEY, expected)
        importlib.reload(s)

    def test_import_command(self):
        from django.core.management import call_command

        def fake_listing(kind, category, page, check_exists=True):
            base = {"kind": kind, "title": "x", "original_title": "", "year": "", "poster": "", "rating": 0,
                    "exists": None, "adult": False}
            results = [
                {**base, "tmdb_id": 19995, "vote_count": 500, "has_poster": True},
                {**base, "tmdb_id": 111, "vote_count": 2, "has_poster": True},    # kam ovoz -> o'tkaziladi
                {**base, "tmdb_id": 222, "vote_count": 900, "has_poster": False},  # poster yo'q -> o'tkaziladi
            ]
            return results, 1

        def fake_request(path, **params):
            if params.get("language") == "ru-RU":
                return {"title": "Аватар", "overview": "Бывший морпех...", "tagline": ""}
            return FAKE_DETAIL

        with mock.patch.object(tmdb, "listing_page", side_effect=fake_listing), \
                mock.patch.object(tmdb, "_request", side_effect=fake_request):
            call_command("import_tmdb", "--category", "popular", "--pages", "1", "--feature", "1", "--workers", "2",
                         stdout=mock.MagicMock(), stderr=mock.MagicMock())
            # ikkinchi marta: bazada borlari o'tkazib yuboriladi
            call_command("import_tmdb", "--category", "popular", stdout=mock.MagicMock(), stderr=mock.MagicMock())

        self.assertEqual(list(Movie.objects.values_list("tmdb_id", flat=True)), [19995])
        self.assertTrue(Movie.objects.get().is_featured)
