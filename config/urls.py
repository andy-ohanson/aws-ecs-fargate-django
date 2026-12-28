from django.contrib import admin
from django.urls import path

from catalog import views


urlpatterns = [
    path("health/", views.health, name="health"),
    path("", views.index, name="index"),
    path("movie/<int:pk>/", views.detail, name="detail"),
    path("api/movies/", views.MovieList.as_view(), name="movie-list"),
    path("api/movies/<int:pk>/", views.MovieDetail.as_view(), name="movie-detail"),
    path("admin/", admin.site.urls),
]
