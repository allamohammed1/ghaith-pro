"""Agent manager, orchestrator, tools and human approval.
An agent never sees more than the person running it, and never writes business data itself."""
import logging
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from . import agents_engine as engine
from . import services
from .models import (Agent, AgentProposal, AgentRun, Allocation, AssistanceRequest,
                     Organization, Region, Stock)

LIMIT = 200  # rows one tool may read per run
ACTIONS = {"approve": services.approve, "release": services.release}

def _scope(u):
    reqs, allocs, stock = (AssistanceRequest.objects.none(), Allocation.objects.none(), Stock.objects.none())
    if u.role == "admin":
        reqs, allocs, stock = AssistanceRequest.objects.all(), Allocation.objects.all(), Stock.objects.all()
    elif u.role == "reviewer":
        reqs = AssistanceRequest.objects.filter(region=u.region)
        allocs = Allocation.objects.filter(request__region=u.region)
    elif u.role == "org":
        allocs = Allocation.objects.filter(stock__organization=u.organization_id)
        stock = Stock.objects.filter(organization=u.organization_id)
    elif u.role == "beneficiary":
        reqs = AssistanceRequest.objects.filter(person=u)
    return reqs, allocs, stock

def _count(rows):
    return {r["status"]: r["n"] for r in rows.values("status").annotate(n=Count("pk")).order_by()}

def _run_tool(tool, u):
    reqs, allocs, stock = _scope(u)
    today, reviewer = timezone.localdate(), u.role == "reviewer"
    if tool == "guide":
        return engine.guide(u.role)
    if tool == "my_requests":
        return engine.my_requests(list(reqs.order_by("-pk").values("id", "status")[:LIMIT]))
    if tool == "review_queue":
        rows = list(reqs.filter(status="submitted").order_by("created", "pk")
                    .values("id", "category", "region", "quantity", "description", "contact", "created")[:LIMIT])
        for r in rows:
            r["created"] = timezone.localtime(r["created"]).date()
        usable = (Stock.objects.filter(organization__verified=True, available__gt=0)
                  .exclude(expires__lt=today).values("organization__region", "category").annotate(n=Sum("available")).order_by())
        units = {(s["organization__region"], s["category"]): s["n"] for s in usable}
        return engine.review_queue(rows, units, today, reviewer)
    if tool == "stock_check":
        return engine.stock_check(list(stock.filter(available__gt=0).order_by("expires", "pk")
                                       .values("id", "available", "expires")[:LIMIT]), today)
    if tool == "delivery_watch":
        rows = allocs.filter(status__in=("reserved", "dispatched", "failed")).order_by("pk").values(
            "id", "status", "stock__expires", "request__region")[:LIMIT]
        return engine.delivery_watch([{"id": r["id"], "status": r["status"], "expires": r["stock__expires"],
                                       "region": r["request__region"]} for r in rows], today, reviewer)
    if tool == "report":
        return engine.report(_count(reqs), _count(allocs))
    if tool == "region_balance":
        demand = {(r["region"], r["category"]): r["n"] for r in reqs.filter(status="submitted")
                  .values("region", "category").annotate(n=Sum("quantity")).order_by()}
        usable = (Stock.objects.filter(organization__verified=True, available__gt=0).exclude(expires__lt=today))
        if reviewer:
            usable = usable.filter(organization__region=u.region)
        supply = {(s["organization__region"], s["category"]): s["n"] for s in
                  usable.values("organization__region", "category").annotate(n=Sum("available")).order_by()}
        names = {region for region, _ in set(demand) | set(supply)}
        mapped = set(Region.objects.filter(name__in=names, latitude__isnull=False).values_list("name", flat=True))
        return engine.region_balance(demand, supply, mapped)
    if tool == "data_quality":
        names = set(reqs.values_list("region", flat=True).distinct())
        mapped = set(Region.objects.filter(name__in=names, latitude__isnull=False).values_list("name", flat=True))
        unverified = []
        if u.role == "admin":
            unverified = list(Organization.objects.filter(verified=False, stock__available__gt=0)
                              .values_list("pk", flat=True).distinct()[:LIMIT])
        return engine.data_quality(list(reqs.filter(contact="", status="submitted").values_list("pk", flat=True)[:LIMIT]),
                                   sorted(names - mapped)[:LIMIT], unverified)
    raise ValidationError("unknown tool")

def run(actor, agent_id):
    agent = Agent.objects.filter(pk=agent_id).first()
    if agent is None:
        raise ValidationError("not found")
    if agent.state != "enabled":
        raise ValidationError("agent is not enabled")
    tools = engine.allowed(agent.tools, actor.role)
    if not tools:
        raise PermissionDenied()
    findings = []
    try:
        with transaction.atomic():
            for tool in tools:
                found, proposals = _run_tool(tool, actor)
                findings += found
                for p in proposals:
                    try:
                        with transaction.atomic():
                            AgentProposal.objects.create(agent=agent, **p)
                    except IntegrityError:
                        pass  # the same suggestion is already waiting
    except Exception as exc:
        logging.getLogger(__name__).exception("agent %s failed", agent.pk)
        AgentRun.objects.create(agent=agent, actor=actor, ok=False, error=type(exc).__name__)
        return {"agent": agent.name, "ok": False, "findings": []}
    AgentRun.objects.create(agent=agent, actor=actor, ok=True, findings=len(findings))
    return {"agent": agent.name, "ok": True, "findings": findings}

def orchestrate(actor):
    """Run every enabled agent this role may use, in registry order."""
    results = []
    for a in Agent.objects.filter(state="enabled").order_by("pk"):
        if engine.allowed(a.tools, actor.role):
            try:
                results.append(run(actor, a.pk))
            except (ValidationError, PermissionDenied):  # changed while the others were running
                results.append({"agent": a.name, "ok": False, "findings": []})
    return results

def overview(actor):
    agents = []
    for a in Agent.objects.order_by("pk"):
        usable = engine.allowed(a.tools, actor.role)
        if actor.role != "admin" and not usable:
            continue
        runs = AgentRun.objects.filter(agent=a)
        if actor.role != "admin":
            runs = runs.filter(actor=actor)
        agents.append({"id": a.pk, "name": a.name, "purpose": a.purpose, "tools": a.tools, "state": a.state,
                       "can_run": bool(usable) and a.state == "enabled",
                       "roles": sorted({r for t in a.tools for r in engine.TOOLS.get(t, ())}),
                       "last": runs.order_by("-pk").values("at", "ok", "findings", "error").first()})
    pending = []
    if actor.role == "reviewer":
        # A suggestion is shown only while the record it talks about can still take that action.
        actionable = (Q(action="approve", target__in=AssistanceRequest.objects.filter(status="submitted").values("pk"))
                      | Q(action="release", target__in=Allocation.objects.filter(status="reserved").values("pk")))
        pending = list(AgentProposal.objects.filter(actionable, status="pending", region=actor.region,
                                                    agent__state="enabled")
                       .order_by("pk").values("id", "agent__name", "action", "target", "reason")[:100])
    logs = AgentRun.objects.all() if actor.role == "admin" else AgentRun.objects.filter(actor=actor)
    return {"role": actor.role, "engine": "rules", "llm": None, "tools": list(engine.TOOLS),
            "agents": agents, "proposals": pending,
            "logs": list(logs.order_by("-pk").values("agent__name", "actor__role", "ok", "findings", "at")[:20])}

def _tools(value):
    value = list(dict.fromkeys(t.strip() for t in value.split(",") if t.strip()))
    if not value or any(t not in engine.TOOLS for t in value):
        raise ValidationError("unknown tool")
    return value

@transaction.atomic
def create(actor, name, purpose, tools):
    """Agent builder. A new agent starts disabled until the admin enables it."""
    services._need(actor, "admin")
    try:
        with transaction.atomic():
            agent = Agent.objects.create(name=name, purpose=purpose, tools=_tools(tools), state="disabled")
    except IntegrityError:
        raise ValidationError("agent exists") from None
    services._log(actor, "agent_create", agent, ",".join(agent.tools)[:300])
    return agent

@transaction.atomic
def set_state(actor, agent_id, state, reason):
    services._need(actor, "admin")
    agent = services._locked(Agent, agent_id)
    if state not in ("enabled", "disabled", "isolated"):
        raise ValidationError("unknown state")
    agent.state = state
    agent.save(update_fields=["state"])
    if state == "isolated":
        AgentProposal.objects.filter(agent=agent, status="pending").update(status="dismissed", decided_by=actor)
    services._log(actor, "agent_state", agent, f"{state}: {reason}"[:300])
    return agent

@transaction.atomic
def decide(actor, proposal_id, accept, reason):
    """The approving person is the actor, so every normal business rule still applies."""
    services._need(actor, "reviewer")
    item = services._locked(AgentProposal, proposal_id)
    if item.region != actor.region:
        raise PermissionDenied()
    if item.status != "pending" or item.agent.state != "enabled":
        raise ValidationError("invalid transition")
    if accept:
        ACTIONS[item.action](actor, item.target, reason)
    item.status, item.decided_by = ("approved" if accept else "dismissed"), actor
    item.save(update_fields=["status", "decided_by"])
    services._log(actor, "agent_decision", item, f"{item.status}: {reason}"[:300])
    return item
