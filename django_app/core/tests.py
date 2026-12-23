from django.conf import settings
from django.test import override_settings
import threading
from django.core.cache import cache
from django.db import IntegrityError, connections, transaction
from django.test import TransactionTestCase, override_settings
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient
from . import services
from .models import AssistanceRequest, Organization, Stock, User

PASSWORD = "Str0ng-pass-99x"

class Flows(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.org = Organization.objects.create(name="o", region="r", verified=True)
        self.keeper = self.user("keeper", "org", organization=self.org)
        self.reviewer = self.user("rev", "reviewer", region="r")
        self.person = self.user("ben", "beneficiary", region="r")

    def user(self, name, role, **extra):
        return User.objects.create_user(name, password=PASSWORD, role=role, **extra)

    def request(self, person=None, quantity=2):
        return services.submit(person or self.person, "food", quantity=quantity,
                               description="need", contact="phone")

    def get(self, user, path):
        client = APIClient()
        client.force_authenticate(user)
        return client.get("/api/v1/" + path, secure=True).data

    def test_map_page_and_policy(self):
        client = APIClient()
        with override_settings(GEOCODER_URL=""):  # independent of the machine's environment
            page = client.get("/map", secure=True)
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("nominatim", page["Content-Security-Policy"])
        with override_settings(GEOCODER_URL="https://nominatim.openstreetmap.org"):
            self.assertIn("nominatim", client.get("/map", secure=True)["Content-Security-Policy"])
            self.assertIn("nominatim", client.get("/map.json", secure=True).json()["geocoder"])
        for path in ("/map.js", "/map.css"):
            self.assertEqual(client.get(path, secure=True).status_code, 200)

    def test_old_client_calls_still_work(self):
        client = APIClient()
        client.force_authenticate(self.person)
        reply = client.post("/api/v1/submit", {"category": "Blankets", "quantity": 1}, format="json", secure=True)
        self.assertEqual(reply.status_code, 200)

    def test_anonymous_gets_no_data(self):
        from .urls import urlpatterns
        for route in urlpatterns:
            path = "/api/v1/" + str(route.pattern).replace("<int:rid>", "1")
            if path in ("/api/v1/login", "/api/v1/public/needs", "/api/v1/public/offer"):  # public on purpose, see test_public
                continue
            client = APIClient()
            codes = {client.get(path, secure=True).status_code, client.post(path, secure=True).status_code}
            self.assertTrue(codes <= {401, 405}, (path, codes))

    def test_full_delivery(self):
        services.receive_stock(self.keeper, "food", 5)
        req = self.request()
        services.approve(self.reviewer, req.pk, "ok")
        item = req.allocation_set.get()
        services.dispatch(self.keeper, item.pk)
        services.confirm(self.reviewer, item.pk, "got")
        req.refresh_from_db()
        self.assertEqual(req.status, "closed")
        self.assertEqual(services.reconcile(self.keeper), [])

    def test_unknown_category_and_region(self):
        with override_settings(STRICT_CATEGORIES=True), self.assertRaises(ValidationError):
            services.receive_stock(self.keeper, "fod", 1)
        admin = self.user("boss", "admin")
        with override_settings(REGIONS=["r"]), self.assertRaises(ValidationError):
            services.register_organization(admin, "x", "typo")

    def test_personal_details_visibility(self):
        self.request()
        self.assertEqual(self.get(self.reviewer, "requests")[0]["contact"], "phone")
        self.assertEqual(self.get(self.keeper, "requests"), [])
        far = self.user("far", "reviewer", region="z")
        self.assertEqual(self.get(far, "requests"), [])

    def test_other_region_cannot_decide(self):
        req = self.request()
        far = self.user("far", "reviewer", region="z")
        with self.assertRaises(PermissionDenied):
            services.approve(far, req.pk, "no")

    @override_settings(REST_FRAMEWORK={**settings.REST_FRAMEWORK, "NUM_PROXIES": 1})  # as deployed behind Caddy
    def test_stranger_cannot_lock_out_owner(self):
        def login(address, password):
            return APIClient().post("/api/v1/login", {"username": "rev", "password": password},
                format="json", secure=True, HTTP_X_FORWARDED_FOR=address).status_code
        codes = [login("10.0.0.1", "wrong") for _ in range(6)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(login("10.0.0.2", PASSWORD), 200)

    def test_database_blocks_illegal_transition(self):
        req = self.request()
        with self.assertRaises(IntegrityError), transaction.atomic():
            AssistanceRequest.objects.filter(pk=req.pk).update(status="closed")

    def test_concurrent_approvals_never_oversell(self):
        stock = services.receive_stock(self.keeper, "food", 3)
        requests = [self.request(), self.request(self.user("b2", "beneficiary", region="r"))]
        barrier = threading.Barrier(2)
        errors = []
        def approve(req):
            try:
                barrier.wait()
                services.approve(self.reviewer, req.pk, "ok")
            except Exception as exc:
                errors.append(exc)
            finally:
                connections.close_all()
        threads = [threading.Thread(target=approve, args=(r,)) for r in requests]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(errors, [])
        stock.refresh_from_db()
        self.assertEqual(stock.available, 0)
        held = [sum(a.quantity for a in r.allocation_set.all()) for r in requests]
        self.assertEqual(sorted(held), [1, 2])


class Regions(Flows.__bases__[0]):
    setUp, user, request, get = Flows.setUp, Flows.user, Flows.request, Flows.get

    def test_totals_scope_and_location(self):
        self.request()
        data = self.get(self.person, "map_data")
        self.assertEqual(data["unlocated"][0]["requests"], 1)
        self.assertNotIn("phone", str(data))
        admin = self.user("boss", "admin")
        with self.assertRaises(PermissionDenied):
            services.set_region(self.reviewer, "r", 1, 2, "x")
        services.set_region(admin, "r", 33.5, -7.6, "centre")
        self.assertEqual(self.get(self.reviewer, "map_data")["regions"][0]["latitude"], 33.5)
        self.assertEqual(self.get(admin, "map_data?south=0&west=0&north=10&east=10")["regions"], [])
        self.assertEqual(self.get(admin, "map_data?status=approved")["regions"], [])
        stranger = self.user("other", "beneficiary", region="r")
        self.assertEqual(self.get(stranger, "map_data"), {"regions": [], "unlocated": []})

class RegionMigration(Flows.__bases__[0]):
    def test_forward_and_back_keep_data(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        def move(name):
            executor = MigrationExecutor(connection)
            executor.migrate([("core", name)])
            executor = MigrationExecutor(connection)
            return executor.loader.project_state([("core", name)]).apps
        try:
            old = move("0005_request_details")
            old.get_model("core", "Organization").objects.create(name="m", region="Casa")
            new = move("0006_region")
            self.assertTrue(new.get_model("core", "Region").objects.filter(name="casa").exists())
            back = move("0005_request_details")
            self.assertEqual(back.get_model("core", "Organization").objects.get(name="m").region, "Casa")
        finally:
            move("0006_region")
