from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from . import tmdb
from .models import Credit, Favorite, Genre, Movie, Person, Review, WatchLink


class WatchLinkInline(admin.TabularInline):
    model = WatchLink
    extra = 1


class CreditInline(admin.TabularInline):
    model = Credit
    extra = 0
    autocomplete_fields = ["person"]
    fields = ["person", "character", "order"]


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    change_list_template = "admin/movies/movie/change_list.html"
    list_display = ["thumb", "title", "year", "kind", "rating", "views", "full_video", "is_published", "is_featured"]
    list_display_links = ["thumb", "title"]
    list_editable = ["is_published", "is_featured"]
    list_filter = ["kind", "is_published", "is_featured", "original_language", "genres", "year"]
    search_fields = ["title", "original_title", "imdb_id"]
    filter_horizontal = ["genres"]
    readonly_fields = ["preview", "views", "created_at", "updated_at"]
    inlines = [WatchLinkInline, CreditInline]
    actions = ["publish", "unpublish", "feature", "unfeature", "refresh_from_tmdb"]
    list_per_page = 30
    fieldsets = [
        ("Asosiy", {"fields": ["preview", "kind", "title", "original_title", "slug", "tagline", "overview", "genres"]}),
        ("Ma'lumotlar", {"fields": ["release_date", "year", "runtime", "countries", "origin_country", "original_language", "age_rating", "rating", "vote_count"]}),
        ("Rasmlar", {"fields": ["poster_url", "backdrop_url"]}),
        ("Video", {"fields": ["trailer_key", "video_url", "video_license"],
                   "description": "Treyler YouTube'dan ko'rsatiladi. 'Video havolasi'ga faqat huquqingiz bor filmni qo'ying."}),
        ("Holat", {"fields": ["is_published", "is_featured", "views", "tmdb_id", "imdb_id", "created_at", "updated_at"]}),
    ]

    @admin.display(description="Poster")
    def thumb(self, obj):
        if obj.poster_url:
            return format_html('<img src="{}" style="height:60px;border-radius:4px">', obj.poster_url)
        return "—"

    @admin.display(description="To'liq video", boolean=True)
    def full_video(self, obj):
        return bool(obj.video_url)

    @admin.display(description="Ko'rinishi")
    def preview(self, obj):
        if obj.poster_url:
            return format_html('<img src="{}" style="height:220px;border-radius:6px">', obj.poster_url)
        return "Poster yo'q"

    @admin.action(description="Saytda ko'rsatish")
    def publish(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Saytdan yashirish")
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)

    @admin.action(description="Bosh sahifa slayderiga qo'shish")
    def feature(self, request, queryset):
        queryset.update(is_featured=True)

    @admin.action(description="Slayderdan olib tashlash")
    def unfeature(self, request, queryset):
        queryset.update(is_featured=False)

    @admin.action(description="TMDBdan ma'lumotlarni yangilash")
    def refresh_from_tmdb(self, request, queryset):
        ok = 0
        for movie in queryset.exclude(tmdb_id=None):
            try:
                tmdb.import_item(movie.tmdb_id, movie.kind)
                ok += 1
            except tmdb.TMDBError as exc:
                self.message_user(request, f"{movie}: {exc}", messages.ERROR)
        self.message_user(request, f"{ok} ta film yangilandi.", messages.SUCCESS)

    def get_urls(self):
        custom = [
            path("tmdb-import/", self.admin_site.admin_view(self.tmdb_import_view), name="movies_movie_tmdb_import"),
        ]
        return custom + super().get_urls()

    def tmdb_import_view(self, request):
        if not self.has_add_permission(request):
            return redirect("admin:index")

        if request.method == "POST":
            kind = request.POST.get("kind", "movie")
            ids = request.POST.getlist("tmdb_id")
            done = 0
            for tmdb_id in ids:
                try:
                    tmdb.import_item(int(tmdb_id), kind)
                    done += 1
                except (tmdb.TMDBError, ValueError) as exc:
                    messages.error(request, f"ID {tmdb_id}: {exc}")
            if done:
                messages.success(request, f"{done} ta film qo'shildi / yangilandi.")
            back = request.POST.get("next") or reverse("admin:movies_movie_tmdb_import")
            return redirect(back)

        kind = request.GET.get("kind", "movie")
        if kind not in ("movie", "tv"):
            kind = "movie"
        query = request.GET.get("q", "").strip()
        category = request.GET.get("category", "popular")
        page = request.GET.get("page", "1")
        page = int(page) if page.isdigit() else 1
        results, error = [], ""
        if tmdb.is_configured():
            try:
                if query:
                    results = tmdb.search(query, kind, page)
                else:
                    results = tmdb.listing(kind, category, page)
            except tmdb.TMDBError as exc:
                error = str(exc)
        else:
            error = "TMDB_API_KEY sozlanmagan. Avval themoviedb.org dan bepul kalit oling va hosting sozlamalariga qo'shing."

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": "TMDBdan film qo'shish",
            "results": results,
            "error": error,
            "query": query,
            "kind": kind,
            "category": category,
            "page": page,
            "categories": [("popular", "Ommabop"), ("trending", "Hafta trendi"), ("top_rated", "Eng yuqori reyting"),
                           ("uzbek", "O'zbek filmlari"), ("uzbek_lang", "O'zbek tilida"),
                           ("now_playing" if kind == "movie" else "on_the_air", "Hozir efirda / kinoteatrlarda")],
        }
        return render(request, "admin/movies/tmdb_import.html", context)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "movie_count"]
    search_fields = ["name"]

    @admin.display(description="Filmlar")
    def movie_count(self, obj):
        return obj.movies.count()


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ["name", "department"]
    search_fields = ["name"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["movie", "user", "rating", "short_text", "is_approved", "created_at"]
    list_editable = ["is_approved"]
    list_filter = ["is_approved", "rating"]
    search_fields = ["text", "movie__title", "user__username"]
    actions = ["approve", "reject"]

    @admin.display(description="Fikr")
    def short_text(self, obj):
        return (obj.text[:80] + "…") if len(obj.text) > 80 else obj.text

    @admin.action(description="Tasdiqlash")
    def approve(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description="Yashirish")
    def reject(self, request, queryset):
        queryset.update(is_approved=False)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ["user", "movie", "created_at"]
    search_fields = ["user__username", "movie__title"]
