"""Thin HTTP layer: validate types, call a service. No business rules here."""
import hashlib
from django.contrib.auth import authenticate
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.urls import path
from rest_framework import serializers as s
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.fields import empty
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from . import agents, auth, public, services
from .models import CATEGORIES, AccessToken, Allocation, AssistanceRequest, AuditEvent, Organization, Region, Stock

text = lambda: s.CharField(max_length=80)
number = lambda: s.IntegerField(min_value=1, max_value=1_000_000)
reason = lambda: s.CharField(max_length=300)

api_view_defaults = []  # no project-wide throttle

class PasswordThrottle(UserRateThrottle):
    """A stolen session must not allow guessing the current password."""
    scope = "password"

def action(service, throttles=(), **fields):
    form = type("Form", (s.Serializer,), fields)
    @api_view(["POST"])
    @throttle_classes(list(throttles) or api_view_defaults)
    def view(request):
        data = form(data=request.data)
        data.is_valid(raise_exception=True)
        return Response({"id": service(request.user, **data.validated_data).pk})
    return view

def page(request, rows, *fields):
    """Keyset pagination: pass ?after=<last id> for the next 100 rows."""
    after = s.IntegerField(min_value=0).run_validation(request.query_params.get("after", 0))
    return Response(list(rows.filter(pk__gt=after).order_by("pk").values(*fields)[:100]))

@api_view(["GET"])
def requests_list(request):
    user, rows = request.user, AssistanceRequest.objects.none()
    if user.role == "beneficiary":
        rows = AssistanceRequest.objects.filter(person=user)
    elif user.role == "reviewer":
        rows = AssistanceRequest.objects.filter(region=user.region)
    # Only the owner and the region's reviewers reach these rows, so personal details stay with them.
    return page(request, rows, "id", "person__username", "category", "region", "quantity", "status",
                "description", "contact")

@api_view(["GET"])
def categories(request):
    return Response(list(CATEGORIES))

@api_view(["GET"])
def allocations_list(request):
    user, rows = request.user, Allocation.objects.none()
    if user.role == "org":
        rows = Allocation.objects.filter(stock__organization=user.organization_id)
    elif user.role == "reviewer":
        rows = Allocation.objects.filter(request__region=user.region)
    return page(request, rows, "id", "request_id", "quantity", "status")

@api_view(["GET"])
def me(request):
    return Response({"username": request.user.username, "role": request.user.role})

@api_view(["GET"])
def stocks_list(request):
    user = request.user
    rows = Stock.objects.filter(organization=user.organization_id) if user.role == "org" else Stock.objects.none()
    return page(request, rows, "id", "category", "available", "written_off", "expires")

@api_view(["GET"])
def organizations_list(request):
    rows = Organization.objects.all() if request.user.role == "admin" else Organization.objects.none()
    return page(request, rows, "id", "name", "region", "verified")

class Credentials(s.Serializer):
    username = s.CharField(max_length=150)
    password = s.CharField(max_length=128, trim_whitespace=False)

class UsernameThrottle(SimpleRateThrottle):
    """Per account and address, so a stranger cannot lock the real owner out."""
    scope = "login_user"

    def get_cache_key(self, request, view):
        data = request.data
        name = str(data.get("username", ""))[:150] if isinstance(data, dict) else ""
        return "login:" + hashlib.sha256(f"{self.get_ident(request)}\n{name}".encode()).hexdigest()

class Login(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle, UsernameThrottle]

    def post(self, request):
        form = Credentials(data=request.data)
        form.is_valid(raise_exception=True)
        user = authenticate(request, **form.validated_data)
        if user is None:
            raise s.ValidationError("invalid credentials")
        return Response({"token": auth.issue(user)})

@api_view(["GET"])
def summary(request):
    """Live counts, limited to what this user may already see."""
    u = request.user
    reqs, allocs = AssistanceRequest.objects.none(), Allocation.objects.none()
    if u.role == "admin":
        reqs, allocs = AssistanceRequest.objects.all(), Allocation.objects.all()
    elif u.role == "reviewer":
        reqs, allocs = AssistanceRequest.objects.filter(region=u.region), Allocation.objects.filter(request__region=u.region)
    elif u.role == "beneficiary":
        reqs = AssistanceRequest.objects.filter(person=u)
    elif u.role == "org":
        allocs = Allocation.objects.filter(stock__organization=u.organization_id)
    count = lambda rows, field: {r[field]: r["n"] for r in rows.values(field).annotate(n=Count("pk")).order_by(field)}
    data = {"requests": count(reqs, "status"), "allocations": count(allocs, "status")}
    if u.role in ("admin", "reviewer"):
        data["regions"] = count(reqs, "region")
    if u.role == "org":
        data["available"] = Stock.objects.filter(organization=u.organization_id).aggregate(n=Sum("available"))["n"] or 0
    return Response(data)

@api_view(["GET"])
def activity(request):
    """Latest events and monthly request counts: admin (all) or reviewer (own region). No names or reasons."""
    u, rows = request.user, AuditEvent.objects.none()
    if u.role == "admin":
        rows = AuditEvent.objects.all()
    elif u.role == "reviewer":
        rows = AuditEvent.objects.filter(request_id_ref__in=AssistanceRequest.objects.filter(region=u.region).values("pk"))
    months = rows.filter(action="submit").annotate(month=TruncMonth("at")).values("month").annotate(n=Count("pk")).order_by("-month")[:6]
    return Response({"events": list(rows.order_by("-pk").values("action", "request_id_ref", "at")[:6]),
                     "months": [{"month": m["month"].strftime("%Y-%m"), "n": m["n"]} for m in reversed(list(months))]})

# What an organization account may hear about: its own stock and allocations, never account administration.
ORG_EVENTS = ("receive_stock", "write_off", "reserve", "release", "dispatch", "delivered", "failed",
              "returned", "set_verified")

@api_view(["GET"])
def notifications(request):
    """The newest events this user may know about. They come from the audit log, which is written in the
    same transaction as the change itself. No names, reasons or contact details."""
    u, rows = request.user, AuditEvent.objects.none()
    if u.role == "admin":
        rows = AuditEvent.objects.all()
    elif u.role == "reviewer":
        rows = AuditEvent.objects.filter(
            Q(request_id_ref__in=AssistanceRequest.objects.filter(region=u.region).values("pk"))
            | Q(action__in=("receive_stock", "write_off"),
                organization_id_ref__in=Organization.objects.filter(region=u.region).values("pk")))
    elif u.role == "org":
        rows = AuditEvent.objects.filter(organization_id_ref=u.organization_id, action__in=ORG_EVENTS)
    elif u.role == "beneficiary":
        rows = AuditEvent.objects.filter(
            request_id_ref__in=AssistanceRequest.objects.filter(person=u).values("pk"))
    return Response(list(rows.order_by("-pk").values("id", "action", "request_id_ref", "at")[:30]))

@api_view(["GET"])
def map_data(request):
    """Totals per region only: no names, contacts or descriptions leave this view."""
    u = request.user
    reqs, allocs = AssistanceRequest.objects.none(), Allocation.objects.none()
    if u.role == "admin":
        reqs, allocs = AssistanceRequest.objects.all(), Allocation.objects.all()
    elif u.role == "reviewer":
        reqs, allocs = AssistanceRequest.objects.filter(region=u.region.casefold()), Allocation.objects.filter(request__region=u.region.casefold())
    elif u.role == "beneficiary":
        reqs = AssistanceRequest.objects.filter(person=u)
    elif u.role == "org":
        allocs = Allocation.objects.filter(stock__organization=u.organization_id)
    status = request.query_params.get("status")
    if status:
        reqs, allocs = reqs.filter(status=status), allocs.filter(request__status=status)
    totals = {}
    def put(name, key, n):
        totals.setdefault(name, {"region": name, "requests": 0, "allocations": 0, "delivered": 0})[key] = n
    for r in reqs.values("region").annotate(n=Count("pk")).order_by():
        put(r["region"], "requests", r["n"])
    for key, rows in (("allocations", allocs), ("delivered", allocs.filter(status="delivered"))):
        for r in rows.values("request__region").annotate(n=Count("pk")).order_by():
            put(r["request__region"], key, r["n"])
    points = {p.name: p for p in Region.objects.filter(name__in=totals)}
    box = {k: s.FloatField(min_value=-180, max_value=180).run_validation(request.query_params[k])
           for k in ("south", "west", "north", "east") if k in request.query_params}
    located, unlocated = [], []
    for name, row in sorted(totals.items()):
        p = points.get(name)
        if p is None or p.latitude is None:
            unlocated.append(row)
            continue
        if len(box) == 4:
            w, e, x = box["west"], box["east"], p.longitude
            inside_x = w <= x <= e if w <= e else x >= w or x <= e
            if not (box["south"] <= p.latitude <= box["north"] and inside_x):
                continue
        located.append({**row, "latitude": p.latitude, "longitude": p.longitude})
    return Response({"regions": located, "unlocated": unlocated})

@api_view(["GET"])
def reconciliation(request):
    return Response(services.reconcile(request.user))

@api_view(["POST"])
def logout(request):
    request.auth.delete()  # this session only
    return Response({"ok": True})

@api_view(["POST"])
def logout_all(request):
    AccessToken.objects.filter(user=request.user).delete()
    return Response({"ok": True})

@api_view(["GET"])
def trace(request, rid):
    """Every organization's allocations and every event for one request."""
    req = AssistanceRequest.objects.filter(pk=rid).first()
    if req is None or request.user.role not in ("admin", "reviewer") or (
            request.user.role == "reviewer" and req.region != request.user.region):
        raise PermissionDenied()
    return Response({"status": req.status,
        "allocations": list(req.allocation_set.order_by("pk").values(
            "id", "stock__organization_id", "quantity", "status")),
        "events": list(AuditEvent.objects.filter(request_id_ref=rid).order_by("pk").values(
            "action", "actor__role", "reason", "at"))})

@api_view(["GET"])
def agents_overview(request):
    return Response(agents.overview(request.user))

@api_view(["POST"])
def agents_run(request):
    data = request.data if isinstance(request.data, dict) else {}
    aid = number().run_validation(data.get("agent_id", empty))
    return Response(agents.run(request.user, aid))

@api_view(["POST"])
def agents_run_all(request):
    return Response(agents.orchestrate(request.user))

urlpatterns = [
    path("agents", agents_overview),
    path("agents/run", agents_run),
    path("agents/run_all", agents_run_all),
    path("agents/create", action(agents.create, name=text(), purpose=reason(), tools=reason())),
    path("agents/state", action(agents.set_state, agent_id=number(), state=text(), reason=reason())),
    path("agents/decide", action(agents.decide, proposal_id=number(), accept=s.BooleanField(), reason=reason())),
    path("login", Login.as_view()),
    path("public/needs", public.needs),
    path("public/offer", public.offer),
    path("offers", public.offers),
    path("logout", logout),
    path("me", me),
    path("summary", summary),
    path("map_data", map_data),
    path("activity", activity),
    path("notifications", notifications),
    path("set_region", action(services.set_region, name=text(), reason=reason(),
        latitude=s.FloatField(min_value=-90, max_value=90), longitude=s.FloatField(min_value=-180, max_value=180))),
    path("categories", categories),
    path("stocks", stocks_list),
    path("organizations", organizations_list),
    path("logout_all", logout_all),
    path("reconciliation", reconciliation),
    path("appeal", action(services.appeal, rid=number(), reason=reason())),
    path("release", action(services.release, aid=number(), reason=reason())),
    path("write_off", action(services.write_off, stock_id=number(), quantity=number(), reason=reason())),
    path("requests/<int:rid>/trace", trace),
    path("reallocate", action(services.reallocate, rid=number(), reason=reason())),
    path("cancel", action(services.cancel, rid=number(), reason=reason())),
    path("close", action(services.close, rid=number(), reason=reason())),
    path("register_organization", action(services.register_organization, name=s.CharField(max_length=120), region=text())),
    path("create_user", action(services.create_user, username=s.RegexField(r"^[\w.@+-]+$", max_length=150),
        password=s.CharField(max_length=128, trim_whitespace=False), role=text(), region=s.CharField(max_length=80, required=False),
        org_id=s.IntegerField(min_value=1, required=False))),
    path("set_membership", action(services.set_membership, user_id=number(), org_id=number())),
    path("set_active", action(services.set_active, user_id=number(), active=s.BooleanField(), reason=reason())),
    path("change_password", action(services.change_password, [PasswordThrottle], old_password=s.CharField(max_length=128, trim_whitespace=False),
        new_password=s.CharField(max_length=128, trim_whitespace=False))),
    path("requests", requests_list),
    path("allocations", allocations_list),
    path("submit", action(services.submit, category=text(), region=s.CharField(max_length=80, required=False), quantity=number(),
        description=s.CharField(max_length=500, required=False, allow_blank=True),
        contact=s.CharField(max_length=120, required=False, allow_blank=True))),
    path("receive_stock", action(services.receive_stock, category=text(), quantity=number(),
                                 expires=s.DateField(required=False), key=s.CharField(max_length=64))),
    path("approve", action(services.approve, rid=number(), reason=reason())),
    path("reject", action(services.reject, rid=number(), reason=reason())),
    path("dispatch", action(services.dispatch, aid=number())),
    path("confirm", action(services.confirm, aid=number(), reason=reason())),
    path("fail", action(services.fail, aid=number(), reason=reason())),
    path("confirm_return", action(services.confirm_return, aid=number(), reason=reason())),
    path("set_verified", action(services.set_verified, org_id=number(), verified=s.BooleanField(), reason=reason())),
]
