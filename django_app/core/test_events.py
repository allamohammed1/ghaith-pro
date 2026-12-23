"""Events reach the right people, and agent suggestions follow the real data."""
from django.core.cache import cache
from rest_framework.test import APITestCase
from . import agents, auth, services
from .models import Agent, User

PASSWORD = "Str0ng-pass-99x"

class Base(APITestCase):
    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser("adm", password=PASSWORD)
        self.org = services.register_organization(self.admin, "o1", "r")
        services.set_verified(self.admin, self.org.pk, True, "ok")
        self.keeper = services.create_user(self.admin, "keep", PASSWORD, "org", org_id=self.org.pk)
        self.reviewer = services.create_user(self.admin, "rev", PASSWORD, "reviewer", region="r")
        self.outsider = services.create_user(self.admin, "rev2", PASSWORD, "reviewer", region="z")
        self.person = services.create_user(self.admin, "ben", PASSWORD, "beneficiary", region="r")
        self.other = services.create_user(self.admin, "ben2", PASSWORD, "beneficiary", region="z")
        self.stock = services.receive_stock(self.keeper, "food", 5)
        self.req = services.submit(self.person, "food", quantity=2, description="d", contact="secret-phone")

class ProposalTests(Base):
    def pending(self):
        return agents.overview(self.reviewer)["proposals"]

    def test_decided_elsewhere_leaves_the_queue(self):
        agent = Agent.objects.create(name="t", purpose="p", tools=["review_queue"])
        agents.run(self.reviewer, agent.pk)
        self.assertEqual(len(self.pending()), 1)
        services.approve(self.reviewer, self.req.pk, "from the requests page")
        self.assertEqual(self.pending(), [])

class NotificationTests(Base):
    def get(self, user):
        self.client.credentials(HTTP_AUTHORIZATION="Token " + auth.issue(user))
        res = self.client.get("/api/v1/notifications")
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("secret-phone", res.content.decode())
        return [e["action"] for e in res.json()]

    def test_scope(self):
        services.approve(self.reviewer, self.req.pk, "private reason")
        self.assertEqual(self.get(self.person), ["approve", "reserve", "submit"])
        self.assertEqual(self.get(self.other), [])
        self.assertEqual(self.get(self.outsider), [])
        self.assertEqual(self.get(self.reviewer), ["approve", "reserve", "submit", "receive_stock"])
        self.assertEqual(self.get(self.keeper), ["reserve", "receive_stock", "set_verified"])
        self.assertIn("create_user", self.get(self.admin))

    def test_anonymous_refused(self):
        self.assertEqual(self.client.get("/api/v1/notifications").status_code, 401)
