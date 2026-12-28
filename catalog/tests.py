import os
from runpy import run_path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings

from config import settings
from .models import Movie


@override_settings(ALLOWED_HOSTS=["localhost"])
class HealthTests(SimpleTestCase):
    def test_health_without_database_access(self):
        response = self.client.get("/health/", HTTP_HOST="localhost")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"status": "healthy", "service": "django-imdb"})

    def test_unlisted_host_rejected(self):
        self.assertEqual(self.client.get("/health/", HTTP_HOST="invalid.example").status_code, 400)

    def test_post_rejected(self):
        self.assertEqual(self.client.post("/health/", HTTP_HOST="localhost").status_code, 405)

    def test_missing_key_rejected(self):
        with patch.dict(os.environ, DJANGO_SECRET_KEY=" "):
            with self.assertRaises(ImproperlyConfigured):
                run_path(settings.__file__)

    def test_wildcard_rejected(self):
        with patch.dict(os.environ, DJANGO_ALLOWED_HOSTS="localhost,*"):
            with self.assertRaises(ImproperlyConfigured):
                run_path(settings.__file__)


@override_settings(ALLOWED_HOSTS=["testserver"])
class CatalogTests(TestCase):
    def test_empty_catalog(self):
        self.assertContains(self.client.get("/"), "No movies yet")
        self.assertEqual(self.client.get("/api/movies/").json(), [])

    def test_list_and_detail(self):
        movie = Movie.objects.create(title="Example film", year=2026, rating=8)
        self.assertContains(self.client.get("/"), movie.title)
        self.assertContains(self.client.get(f"/movie/{movie.pk}/"), movie.title)
        item = self.client.get(f"/api/movies/{movie.pk}/").json()
        self.assertEqual(item["title"], movie.title)
        self.assertEqual(self.client.get("/api/movies/").json(), [item])

    def test_missing_movie(self):
        for path in ("/movie/999/", "/api/movies/999/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_api_is_read_only(self):
        self.assertEqual(self.client.post("/api/movies/").status_code, 405)
        self.assertFalse(Movie.objects.exists())

    def test_anonymous_admin_access_requires_login(self):
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")
