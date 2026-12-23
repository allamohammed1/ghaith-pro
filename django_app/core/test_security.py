"""Regressions for the problems found in the security review."""
from django.core.cache import cache
from rest_framework.test import APITestCase
from . import auth
from .models import User

class SecurityTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_superuser("adm", password="Str0ng-pass-99x")

    def sign_in(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth.issue(self.user))

    def test_forged_address_does_not_skip_login_limit(self):
        codes = [self.client.post("/api/v1/login", {"username": "adm", "password": "no"}, format="json",
                                  HTTP_X_FORWARDED_FOR=f"9.9.9.{i}").status_code for i in range(8)]
        self.assertIn(429, codes)

    def test_password_guessing_is_limited(self):
        self.sign_in()
        codes = [self.client.post("/api/v1/change_password", {"old_password": str(i), "new_password": "x"},
                                  format="json").status_code for i in range(8)]
        self.assertEqual(codes[-1], 429)

    def test_malformed_body_is_rejected_not_crashed(self):
        self.sign_in()
        self.assertEqual(self.client.post("/api/v1/agents/run", [1], format="json").status_code, 400)

    def test_api_answers_are_not_cached(self):
        self.sign_in()
        res = self.client.get("/api/v1/me")
        self.assertEqual(res["Cache-Control"], "no-store")
        self.assertEqual(res["X-Frame-Options"], "SAMEORIGIN")
