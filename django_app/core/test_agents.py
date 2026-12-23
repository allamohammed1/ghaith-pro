from datetime import date
from unittest.mock import patch
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from rest_framework.exceptions import PermissionDenied, ValidationError
from . import agents, services
from .models import Agent, AgentProposal, AgentRun, Organization, Stock, User

class AgentFlows(TransactionTestCase):
    def setUp(self):
        org = Organization.objects.create(name="o", region="r", verified=True)
        make = lambda n, role, **kw: User.objects.create_user(n, password="Str0ng-pass-99x", role=role, **kw)
        keeper = make("k", "org", organization=org)
        self.admin, self.rev = make("a", "admin"), make("v", "reviewer", region="r")
        self.person = make("b", "beneficiary", region="r")
        Stock.objects.create(organization=org, category="food", received=5, available=5)
        self.req = services.submit(self.person, "food", quantity=2, description="secret-need", contact="secret-phone")
        # TransactionTestCase flushes seeded rows, so build the agent here
        self.agent = Agent.objects.create(name="t", purpose="t", tools=["review_queue"])

    def test_propose_then_human_approves(self):
        out = agents.run(self.rev, self.agent.pk)
        self.assertNotIn("secret", str(out))
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "submitted")  # the agent changed nothing
        agents.run(self.rev, self.agent.pk)
        item = AgentProposal.objects.get()
        with self.assertRaises(PermissionDenied):
            agents.decide(self.admin, item.pk, True, "x")
        agents.decide(self.rev, item.pk, True, "ok")
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "approved")

    def test_roles_and_isolation(self):
        with self.assertRaises(PermissionDenied):
            agents.run(self.person, self.agent.pk)
        agents.run(self.rev, self.agent.pk)
        agents.set_state(self.admin, self.agent.pk, "isolated", "x")
        self.assertFalse(AgentProposal.objects.filter(status="pending").exists())
        with self.assertRaises(ValidationError):
            agents.run(self.rev, self.agent.pk)

    def test_data_stays_inside_the_callers_scope(self):
        other = User.objects.create_user("v2", password="Str0ng-pass-99x", role="reviewer", region="z")
        agent = Agent.objects.create(name="all", purpose="t",
                                     tools=["review_queue", "region_balance", "data_quality", "report", "delivery_watch"])
        out = agents.run(other, agent.pk)
        self.assertNotIn(f"الطلب {self.req.pk}", str(out))
        self.assertFalse(AgentProposal.objects.exists())

    def test_disable_and_enable(self):
        agents.set_state(self.admin, self.agent.pk, "disabled", "x")
        with self.assertRaises(ValidationError):
            agents.run(self.rev, self.agent.pk)
        agents.set_state(self.admin, self.agent.pk, "enabled", "x")
        self.assertTrue(agents.run(self.rev, self.agent.pk)["ok"])
        with self.assertRaises(PermissionDenied):
            agents.set_state(self.rev, self.agent.pk, "disabled", "x")

    def test_failure_is_logged_and_others_continue(self):
        Agent.objects.create(name="second", purpose="t", tools=["report"])
        real = agents._run_tool

        def broken(tool, user):
            if tool == "review_queue":
                raise RuntimeError("boom")
            return real(tool, user)

        with patch.object(agents, "_run_tool", broken), self.assertLogs("core.agents", "ERROR"):
            out = agents.orchestrate(self.rev)
        self.assertEqual([r["ok"] for r in out], [False, True])
        self.assertEqual(AgentRun.objects.get(ok=False).error, "RuntimeError")

    def test_failed_approval_is_not_reported_as_done(self):
        agents.run(self.rev, self.agent.pk)
        item = AgentProposal.objects.get()
        Stock.objects.update(expires=date(2000, 1, 1))
        with self.assertRaises(ValidationError):
            agents.decide(self.rev, item.pk, True, "x")
        item.refresh_from_db()
        self.req.refresh_from_db()
        self.assertEqual((item.status, self.req.status), ("pending", "submitted"))

    def test_builder_and_http_endpoints(self):
        client = APIClient()
        self.assertEqual(client.get("/api/v1/agents", secure=True).status_code, 401)
        client.force_authenticate(self.admin)
        body = {"name": "new", "purpose": "p", "tools": "report"}
        self.assertEqual(client.post("/api/v1/agents/create", body, secure=True).status_code, 200)
        self.assertEqual(Agent.objects.get(name="new").state, "disabled")
        self.assertEqual(client.post("/api/v1/agents/create", {**body, "name": "bad", "tools": "sql"},
                                     secure=True).status_code, 400)
        client.force_authenticate(self.person)
        self.assertEqual(client.post("/api/v1/agents/create", body, secure=True).status_code, 403)
        for path in ("/agents", "/agents.js"):
            self.assertEqual(client.get(path, secure=True).status_code, 200)
