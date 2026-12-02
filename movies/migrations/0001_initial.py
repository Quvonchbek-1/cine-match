import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Genre",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, verbose_name="Nomi")),
                ("slug", models.SlugField(blank=True, max_length=120, unique=True)),
                ("tmdb_id", models.IntegerField(blank=True, null=True, unique=True)),
            ],
            options={
                "verbose_name": "Janr",
                "verbose_name_plural": "Janrlar",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Person",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200, verbose_name="Ism")),
                ("slug", models.SlugField(blank=True, max_length=220, unique=True)),
                ("tmdb_id", models.IntegerField(blank=True, null=True, unique=True)),
                ("photo_url", models.URLField(blank=True, verbose_name="Rasm")),
                ("department", models.CharField(blank=True, max_length=100, verbose_name="Soha")),
            ],
            options={
                "verbose_name": "Aktyor",
                "verbose_name_plural": "Aktyorlar",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="Movie",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("movie", "Film"), ("tv", "Serial")], default="movie", max_length=10, verbose_name="Turi")),
                ("tmdb_id", models.IntegerField(blank=True, null=True, verbose_name="TMDB ID")),
                ("imdb_id", models.CharField(blank=True, max_length=20, verbose_name="IMDb ID")),
                ("title", models.CharField(max_length=255, verbose_name="Nomi")),
                ("original_title", models.CharField(blank=True, max_length=255, verbose_name="Asl nomi")),
                ("slug", models.SlugField(blank=True, max_length=220, unique=True)),
                ("tagline", models.CharField(blank=True, max_length=255, verbose_name="Shior")),
                ("overview", models.TextField(blank=True, verbose_name="Tavsif")),
                ("poster_url", models.URLField(blank=True, max_length=500, verbose_name="Poster")),
                ("backdrop_url", models.URLField(blank=True, max_length=500, verbose_name="Fon rasmi")),
                ("release_date", models.DateField(blank=True, null=True, verbose_name="Chiqqan sana")),
                ("year", models.PositiveSmallIntegerField(blank=True, db_index=True, null=True, verbose_name="Yil")),
                ("runtime", models.PositiveSmallIntegerField(blank=True, null=True, verbose_name="Davomiyligi (daqiqa)")),
                ("countries", models.CharField(blank=True, max_length=255, verbose_name="Davlatlar")),
                ("age_rating", models.CharField(blank=True, help_text="Masalan: 12+, 16+, 18+", max_length=10, verbose_name="Yosh chegarasi")),
                ("rating", models.DecimalField(decimal_places=1, default=0, max_digits=3, verbose_name="TMDB reytingi")),
                ("vote_count", models.PositiveIntegerField(default=0, verbose_name="Ovozlar soni")),
                ("trailer_key", models.CharField(blank=True, help_text="YouTube havolasidagi v= dan keyingi qism yoki to'liq havola", max_length=50, verbose_name="YouTube treyler ID")),
                ("video_url", models.URLField(blank=True, help_text="Faqat ko'rsatishga huquqingiz bor video: o'zingizning, litsenziyali yoki bepul tarqatiladigan film (YouTube, Vimeo yoki .mp4 havola).", max_length=500, verbose_name="Video havolasi")),
                ("is_published", models.BooleanField(default=True, verbose_name="Saytda ko'rinsin")),
                ("is_featured", models.BooleanField(default=False, verbose_name="Bosh sahifa slayderida")),
                ("views", models.PositiveIntegerField(default=0, verbose_name="Ko'rishlar")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Qo'shilgan")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="Yangilangan")),
                ("genres", models.ManyToManyField(blank=True, related_name="movies", to="movies.genre", verbose_name="Janrlar")),
            ],
            options={
                "verbose_name": "Film",
                "verbose_name_plural": "Filmlar",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Credit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("character", models.CharField(blank=True, max_length=255, verbose_name="Rol")),
                ("order", models.PositiveSmallIntegerField(default=0, verbose_name="Tartib")),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="credits", to="movies.movie")),
                ("person", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="credits", to="movies.person")),
            ],
            options={
                "verbose_name": "Rol",
                "verbose_name_plural": "Rollar",
                "ordering": ["order"],
            },
        ),
        migrations.AddField(
            model_name="movie",
            name="cast",
            field=models.ManyToManyField(blank=True, related_name="movies", through="movies.Credit", to="movies.person"),
        ),
        migrations.CreateModel(
            name="WatchLink",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("platform", models.CharField(help_text="Masalan: Netflix, Kinopoisk, Okko, Megogo", max_length=100, verbose_name="Platforma")),
                ("url", models.URLField(max_length=500, verbose_name="Havola")),
                ("is_free", models.BooleanField(default=False, verbose_name="Bepul")),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="watch_links", to="movies.movie")),
            ],
            options={
                "verbose_name": "Qayerda ko'rish mumkin",
                "verbose_name_plural": "Qayerda ko'rish mumkin (qonuniy havolalar)",
            },
        ),
        migrations.CreateModel(
            name="Review",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rating", models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(10)], verbose_name="Baho")),
                ("text", models.TextField(blank=True, max_length=3000, verbose_name="Fikr")),
                ("is_approved", models.BooleanField(default=True, verbose_name="Tasdiqlangan")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reviews", to="movies.movie")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reviews", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Izoh",
                "verbose_name_plural": "Izohlar",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Favorite",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("movie", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favorited_by", to="movies.movie")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="favorites", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Sevimli",
                "verbose_name_plural": "Sevimlilar",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="movie",
            constraint=models.UniqueConstraint(fields=("kind", "tmdb_id"), name="unique_kind_tmdb_id"),
        ),
        migrations.AddConstraint(
            model_name="credit",
            constraint=models.UniqueConstraint(fields=("movie", "person"), name="unique_movie_person"),
        ),
        migrations.AddConstraint(
            model_name="review",
            constraint=models.UniqueConstraint(fields=("movie", "user"), name="unique_review_per_user"),
        ),
        migrations.AddConstraint(
            model_name="favorite",
            constraint=models.UniqueConstraint(fields=("user", "movie"), name="unique_favorite"),
        ),
    ]
