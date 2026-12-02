from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .models import Movie

urlpatterns = [
    path("", views.home, name="home"),
    path("filmlar/", views.movie_list, name="movie_list"),
    path("seriallar/", views.movie_list, {"kind": Movie.KIND_TV}, name="series_list"),
    path("bepul-filmlar/", views.movie_list, {"free": True}, name="free_list"),
    path("ozbek-kinolar/", views.movie_list, {"uzbek": True}, name="uzbek_list"),
    path("janr/<slug:genre_slug>/", views.movie_list, name="genre_detail"),
    path("film/<slug:slug>/", views.movie_detail, name="movie_detail"),
    path("film/<slug:slug>/izoh/", views.review_submit, name="review_submit"),
    path("film/<slug:slug>/sevimli/", views.favorite_toggle, name="favorite_toggle"),
    path("aktyor/<slug:slug>/", views.person_detail, name="person_detail"),
    path("qidiruv/", views.search, name="search"),
    path("api/qidiruv/", views.search_api, name="search_api"),
    path("profil/", views.profile, name="profile"),
    path("biz-haqimizda/", views.about, name="about"),
    path("royxatdan-otish/", views.signup, name="signup"),
    path("kirish/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("chiqish/", auth_views.LogoutView.as_view(), name="logout"),
]
