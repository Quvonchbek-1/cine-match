from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.urls import reverse
from django.utils.text import slugify

# Kirill harflarini lotinga o'girish (slug uchun)
_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu",
    "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h", "ʻ": "", "ʼ": "", "'": "",
}


def make_slug(text):
    text = (text or "").lower()
    text = "".join(_TRANSLIT.get(ch, ch) for ch in text)
    return slugify(text)[:200]


def unique_slug(model, base, instance_pk=None):
    base = base or "item"
    slug = base
    n = 2
    qs = model.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


class Genre(models.Model):
    name = models.CharField("Nomi", max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    tmdb_id = models.IntegerField(null=True, blank=True, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Janr"
        verbose_name_plural = "Janrlar"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Genre, make_slug(self.name), self.pk)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("genre_detail", args=[self.slug])


class Person(models.Model):
    name = models.CharField("Ism", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    tmdb_id = models.IntegerField(null=True, blank=True, unique=True)
    photo_url = models.URLField("Rasm", blank=True)
    department = models.CharField("Soha", max_length=100, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Aktyor"
        verbose_name_plural = "Aktyorlar"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Person, make_slug(self.name) or "aktyor", self.pk)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("person_detail", args=[self.slug])


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_published=True)


class Movie(models.Model):
    KIND_MOVIE = "movie"
    KIND_TV = "tv"
    KIND_CHOICES = [(KIND_MOVIE, "Film"), (KIND_TV, "Serial")]

    kind = models.CharField("Turi", max_length=10, choices=KIND_CHOICES, default=KIND_MOVIE)
    tmdb_id = models.IntegerField("TMDB ID", null=True, blank=True)
    imdb_id = models.CharField("IMDb ID", max_length=20, blank=True)

    title = models.CharField("Nomi", max_length=255)
    original_title = models.CharField("Asl nomi", max_length=255, blank=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    tagline = models.CharField("Shior", max_length=255, blank=True)
    overview = models.TextField("Tavsif", blank=True)

    poster_url = models.URLField("Poster", max_length=500, blank=True)
    backdrop_url = models.URLField("Fon rasmi", max_length=500, blank=True)

    release_date = models.DateField("Chiqqan sana", null=True, blank=True)
    year = models.PositiveSmallIntegerField("Yil", null=True, blank=True, db_index=True)
    runtime = models.PositiveSmallIntegerField("Davomiyligi (daqiqa)", null=True, blank=True)
    countries = models.CharField("Davlatlar", max_length=255, blank=True)
    origin_country = models.CharField(
        "Ishlab chiqarilgan davlat kodi", max_length=50, blank=True, db_index=True,
        help_text="ISO kodlar vergul bilan, masalan: UZ yoki US,GB",
    )
    original_language = models.CharField("Asl tili", max_length=10, blank=True)
    age_rating = models.CharField("Yosh chegarasi", max_length=10, blank=True, help_text="Masalan: 12+, 16+, 18+")

    rating = models.DecimalField("TMDB reytingi", max_digits=3, decimal_places=1, default=0)
    vote_count = models.PositiveIntegerField("Ovozlar soni", default=0)

    trailer_key = models.CharField(
        "YouTube treyler ID", max_length=50, blank=True,
        help_text="YouTube havolasidagi v= dan keyingi qism yoki to'liq havola",
    )
    video_url = models.URLField(
        "Video havolasi", max_length=500, blank=True,
        help_text="Faqat ko'rsatishga huquqingiz bor video: o'zingizning, litsenziyali yoki bepul tarqatiladigan film "
                  "(YouTube, Vimeo yoki .mp4 havola).",
    )

    video_license = models.CharField(
        "Video litsenziyasi", max_length=200, blank=True,
        help_text="Masalan: Jamoat mulki (Public Domain) yoki CC BY — Blender Foundation",
    )

    genres = models.ManyToManyField(Genre, related_name="movies", blank=True, verbose_name="Janrlar")
    cast = models.ManyToManyField(Person, through="Credit", related_name="movies", blank=True)

    is_published = models.BooleanField("Saytda ko'rinsin", default=True)
    is_featured = models.BooleanField("Bosh sahifa slayderida", default=False)
    views = models.PositiveIntegerField("Ko'rishlar", default=0)

    created_at = models.DateTimeField("Qo'shilgan", auto_now_add=True)
    updated_at = models.DateTimeField("Yangilangan", auto_now=True)

    objects = models.Manager()
    published = PublishedManager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Film"
        verbose_name_plural = "Filmlar"
        constraints = [
            models.UniqueConstraint(fields=["kind", "tmdb_id"], name="unique_kind_tmdb_id"),
        ]

    def __str__(self):
        return f"{self.title} ({self.year})" if self.year else self.title

    def save(self, *args, **kwargs):
        if self.release_date and not self.year:
            self.year = self.release_date.year
        if self.trailer_key:
            self.trailer_key = extract_youtube_id(self.trailer_key) or self.trailer_key
        if not self.slug:
            base = make_slug(self.title) or make_slug(self.original_title) or "film"
            if self.year:
                base = f"{base}-{self.year}"
            self.slug = unique_slug(Movie, base, self.pk)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("movie_detail", args=[self.slug])

    @property
    def is_uzbek(self):
        return "UZ" in (self.origin_country or "").split(",") or self.original_language == "uz"

    @property
    def runtime_display(self):
        if not self.runtime:
            return ""
        h, m = divmod(self.runtime, 60)
        return f"{h} soat {m} daq" if h else f"{m} daq"

    @property
    def trailer_embed_url(self):
        if not self.trailer_key:
            return ""
        return f"https://www.youtube-nocookie.com/embed/{self.trailer_key}"

    @property
    def video_embed(self):
        """Video turini aniqlaydi: ('youtube'|'vimeo'|'file'|'iframe', url)."""
        url = self.video_url
        if not url:
            return None
        yt = extract_youtube_id(url)
        if yt:
            return ("iframe", f"https://www.youtube-nocookie.com/embed/{yt}")
        parsed = urlparse(url)
        if parsed.netloc.endswith("archive.org") and parsed.path.startswith(("/details/", "/embed/")):
            ident = parsed.path.split("/")[2]
            return ("iframe", f"https://archive.org/embed/{ident}")
        if "vimeo.com" in parsed.netloc:
            vid = parsed.path.strip("/").split("/")[-1]
            return ("iframe", f"https://player.vimeo.com/video/{vid}")
        if parsed.path.lower().endswith((".mp4", ".webm", ".m3u8")):
            return ("file", url)
        return ("iframe", url)

    def user_rating(self):
        return self.reviews.filter(is_approved=True).aggregate(avg=Avg("rating"))["avg"]


def extract_youtube_id(value):
    value = (value or "").strip()
    if not value:
        return ""
    if "/" not in value and "." not in value:
        return value
    parsed = urlparse(value if "://" in value else f"https://{value}")
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        return parsed.path.strip("/").split("/")[0]
    if "youtube" in host:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [""])[0]
        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] in ("embed", "shorts", "v", "live"):
            return parts[1]
    return ""


class Credit(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="credits")
    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="credits")
    character = models.CharField("Rol", max_length=255, blank=True)
    order = models.PositiveSmallIntegerField("Tartib", default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = "Rol"
        verbose_name_plural = "Rollar"
        constraints = [models.UniqueConstraint(fields=["movie", "person"], name="unique_movie_person")]

    def __str__(self):
        return f"{self.person} — {self.character}"


class WatchLink(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="watch_links")
    platform = models.CharField("Platforma", max_length=100, help_text="Masalan: Netflix, Kinopoisk, Okko, Megogo")
    url = models.URLField("Havola", max_length=500)
    is_free = models.BooleanField("Bepul", default=False)

    class Meta:
        verbose_name = "Qayerda ko'rish mumkin"
        verbose_name_plural = "Qayerda ko'rish mumkin (qonuniy havolalar)"

    def __str__(self):
        return self.platform


class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(
        "Baho", validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    text = models.TextField("Fikr", max_length=3000, blank=True)
    is_approved = models.BooleanField("Tasdiqlangan", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Izoh"
        verbose_name_plural = "Izohlar"
        constraints = [models.UniqueConstraint(fields=["movie", "user"], name="unique_review_per_user")]

    def __str__(self):
        return f"{self.user} → {self.movie}: {self.rating}"


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Sevimli"
        verbose_name_plural = "Sevimlilar"
        constraints = [models.UniqueConstraint(fields=["user", "movie"], name="unique_favorite")]

    def __str__(self):
        return f"{self.user} ♥ {self.movie}"
