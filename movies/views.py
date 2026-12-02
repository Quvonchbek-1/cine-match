from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .forms import ReviewForm, SignUpForm
from .models import Favorite, Genre, Movie, Person, Review

SORTS = {
    "new": ("-created_at", "Yangi qo'shilgan"),
    "popular": ("-views", "Ommabop"),
    "rating": ("-rating", "Reyting bo'yicha"),
    "year": ("-year", "Chiqqan yili"),
}


UZBEK_Q = Q(origin_country__contains="UZ") | Q(original_language="uz")


def _cards(qs):
    return qs.only("title", "slug", "poster_url", "year", "rating", "kind", "age_rating", "video_url")


def home(request):
    pub = Movie.published.all()
    featured = list(pub.filter(is_featured=True).exclude(backdrop_url="").order_by("-updated_at")[:6])
    if not featured:
        featured = list(pub.exclude(backdrop_url="").order_by("-rating")[:5])

    rows = [
        ("▶ To'liq tomosha qilish mumkin", reverse("free_list"),
         _cards(pub.exclude(video_url="").order_by("-rating"))[:14]),
        ("Yangi qo'shilganlar", reverse("movie_list") + "?sort=new", _cards(pub.order_by("-created_at"))[:14]),
        ("O'zbek kinolari", reverse("uzbek_list"), _cards(pub.filter(UZBEK_Q).order_by("-created_at"))[:14]),
        ("Ommabop", reverse("movie_list") + "?sort=popular", _cards(pub.order_by("-views", "-rating"))[:14]),
        ("Eng yuqori reyting", reverse("movie_list") + "?sort=rating",
         _cards(pub.filter(vote_count__gte=200).order_by("-rating"))[:14]),
        ("Seriallar", reverse("series_list"), _cards(pub.filter(kind=Movie.KIND_TV).order_by("-created_at"))[:14]),
    ]
    top_genres = (
        Genre.objects.annotate(n=Count("movies", filter=Q(movies__is_published=True)))
        .filter(n__gte=4).order_by("-n")[:4]
    )
    for g in top_genres:
        rows.append((g.name, g.get_absolute_url(), _cards(pub.filter(genres=g).order_by("-rating"))[:14]))

    rows = [r for r in rows if r[2]]
    return render(request, "home.html", {"featured": featured, "rows": rows})


def movie_list(request, kind=None, genre_slug=None, uzbek=False, free=False):
    qs = Movie.published.all()
    genre = None
    if free:
        qs = qs.exclude(video_url="")
    if uzbek:
        qs = qs.filter(UZBEK_Q)
    if kind:
        qs = qs.filter(kind=kind)
    if genre_slug:
        genre = get_object_or_404(Genre, slug=genre_slug)
        qs = qs.filter(genres=genre)
    elif request.GET.get("janr"):
        qs = qs.filter(genres__slug=request.GET["janr"])

    year = request.GET.get("yil", "")
    if year.isdigit():
        qs = qs.filter(year=int(year))
    elif "-" in year:
        start, _, end = year.partition("-")
        if start.isdigit() and end.isdigit():
            qs = qs.filter(year__gte=int(start), year__lte=int(end))

    sort = request.GET.get("sort", "new")
    qs = qs.order_by(SORTS.get(sort, SORTS["new"])[0], "-pk").distinct()

    page = Paginator(_cards(qs), 24).get_page(request.GET.get("page"))

    if free:
        heading = "To'liq tomosha qilinadigan filmlar"
    elif uzbek:
        heading = "O'zbek kinolari"
    elif genre:
        heading = f"{genre.name} filmlar"
    elif kind == Movie.KIND_TV:
        heading = "Seriallar"
    else:
        heading = "Barcha filmlar"

    years = [("2020-2030", "2020-yillar"), ("2010-2019", "2010-yillar"), ("2000-2009", "2000-yillar"),
             ("1990-1999", "1990-yillar"), ("1900-1989", "1990 gacha")]
    return render(request, "movies/movie_list.html", {
        "page": page, "heading": heading, "genre": genre, "kind": kind, "uzbek": uzbek, "free": free,
        "sorts": [(k, v[1]) for k, v in SORTS.items()], "sort": sort,
        "years": years, "year": year,
        "all_genres": Genre.objects.filter(movies__is_published=True).distinct(),
        "selected_genre": genre.slug if genre else request.GET.get("janr", ""),
    })


def movie_detail(request, slug):
    movie = get_object_or_404(Movie.objects.prefetch_related("genres", "watch_links"), slug=slug)
    if not movie.is_published and not request.user.is_staff:
        raise Http404

    seen = request.session.get("seen_movies", [])
    if movie.pk not in seen:
        Movie.objects.filter(pk=movie.pk).update(views=F("views") + 1)
        request.session["seen_movies"] = (seen + [movie.pk])[-200:]

    genre_ids = list(movie.genres.values_list("pk", flat=True))
    similar = (
        Movie.published.filter(genres__in=genre_ids).exclude(pk=movie.pk)
        .annotate(shared=Count("genres")).order_by("-shared", "-rating")
    )
    similar = _cards(similar)[:12]

    credits = movie.credits.select_related("person")[:15]
    reviews = movie.reviews.filter(is_approved=True).select_related("user")[:30]

    user_review = None
    is_favorite = False
    if request.user.is_authenticated:
        user_review = Review.objects.filter(movie=movie, user=request.user).first()
        is_favorite = Favorite.objects.filter(movie=movie, user=request.user).exists()

    return render(request, "movies/movie_detail.html", {
        "movie": movie,
        "credits": credits,
        "similar": similar,
        "reviews": reviews,
        "user_rating": movie.user_rating(),
        "review_form": ReviewForm(instance=user_review),
        "user_review": user_review,
        "is_favorite": is_favorite,
    })


@login_required
@require_POST
def review_submit(request, slug):
    movie = get_object_or_404(Movie.published, slug=slug)
    instance = Review.objects.filter(movie=movie, user=request.user).first()
    form = ReviewForm(request.POST, instance=instance)
    if form.is_valid():
        review = form.save(commit=False)
        review.movie = movie
        review.user = request.user
        review.save()
        messages.success(request, "Fikringiz saqlandi. Rahmat!")
    else:
        messages.error(request, "Baho 1 dan 10 gacha bo'lishi kerak.")
    return redirect(movie.get_absolute_url() + "#izohlar")


@login_required
@require_POST
def favorite_toggle(request, slug):
    movie = get_object_or_404(Movie.published, slug=slug)
    fav, created = Favorite.objects.get_or_create(user=request.user, movie=movie)
    if not created:
        fav.delete()
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"favorite": created})
    return redirect(request.POST.get("next") or movie.get_absolute_url())


def person_detail(request, slug):
    person = get_object_or_404(Person, slug=slug)
    movies = _cards(Movie.published.filter(cast=person).order_by("-year").distinct())
    return render(request, "movies/person_detail.html", {"person": person, "movies": movies})


def _search_qs(q):
    return (
        Movie.published.filter(Q(title__icontains=q) | Q(original_title__icontains=q) | Q(cast__name__icontains=q))
        .distinct().order_by("-views", "-rating")
    )


def search(request):
    q = request.GET.get("q", "").strip()[:100]
    page = None
    if q:
        page = Paginator(_cards(_search_qs(q)), 24).get_page(request.GET.get("page"))
    return render(request, "movies/search.html", {"q": q, "page": page})


@require_GET
def search_api(request):
    q = request.GET.get("q", "").strip()[:100]
    if len(q) < 2:
        return JsonResponse({"results": []})
    data = [
        {"title": m.title, "year": m.year, "url": m.get_absolute_url(), "poster": m.poster_url,
         "rating": float(m.rating)}
        for m in _cards(_search_qs(q))[:8]
    ]
    return JsonResponse({"results": data})


@login_required
def profile(request):
    favorites = [f.movie for f in Favorite.objects.filter(user=request.user).select_related("movie")]
    reviews = request.user.reviews.select_related("movie")[:50]
    return render(request, "movies/profile.html", {"favorites": favorites, "reviews": reviews})


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Xush kelibsiz, {user.username}!")
        return redirect("home")
    return render(request, "registration/signup.html", {"form": form})


def about(request):
    return render(request, "about.html")


def robots_txt(request):
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /profil/",
        "Disallow: /api/",
        "Disallow: /qidiruv/",
        "",
        f"Sitemap: {base}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def page_not_found(request, exception=None):
    return render(request, "404.html", status=404)
