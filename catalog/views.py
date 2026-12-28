from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET
from rest_framework import generics, serializers

from .models import Movie


@require_GET
def health(request):
    """Report HTTP process availability without querying the database."""
    return JsonResponse({"status": "healthy", "service": "django-imdb"})


@require_GET
def index(request):
    return render(request, "index.html", {"movies": Movie.objects.all()})


@require_GET
def detail(request, pk):
    return render(request, "detail.html", {"movie": get_object_or_404(Movie, pk=pk)})


class MovieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Movie
        fields = ("id", "title", "year", "rating", "description")


class MovieList(generics.ListAPIView):
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer


class MovieDetail(generics.RetrieveAPIView):
    queryset = Movie.objects.all()
    serializer_class = MovieSerializer
