"""All business rules. Each write is one transaction and checks the actor.
Lock order everywhere: organization -> request -> allocation -> stock."""
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import CATEGORIES, AccessToken, Allocation, AssistanceRequest, AuditEvent, Organization, Stock, StockMovement, User, Region

OPEN = ("reserved", "dispatched", "failed")   # still needs someone to act
HELD = ("reserved", "dispatched", "delivered")  # counts toward the requested quantity

def _need(actor, *roles):
    if not actor.is_active or actor.role not in roles:
        raise PermissionDenied()

def _log(actor, action, obj, reason="", request=None, org=None):
    AuditEvent.objects.create(actor=actor, action=action, entity=obj.pk, reason=reason,
                              request_id_ref=request, organization_id_ref=org)

def _category(value):
    value = value.casefold()
    if settings.STRICT_CATEGORIES and value not in CATEGORIES:
        raise ValidationError("unknown category")
    return value

def _region(value):
    value = value.casefold()
    if value and settings.REGIONS and value not in settings.REGIONS:
        raise ValidationError("unknown region")
    return value

def _locked(model, pk):
    obj = model.objects.select_for_update().filter(pk=pk).first()
    if obj is None:
        raise ValidationError("not found")
    return obj

def _set(obj, status):
    obj.status = status
    obj.save(update_fields=["status"])

def _total(req, statuses):
    return req.allocation_set.filter(status__in=statuses).aggregate(n=Sum("quantity"))["n"] or 0

def _review(actor, rid):
    _need(actor, "reviewer")
    req = _locked(AssistanceRequest, rid)
    if req.region != actor.region:
        raise PermissionDenied()
    return req

def _second_reviewer(actor, req):
    """After an appeal, whoever rejected the request may not decide it again."""
    if AuditEvent.objects.filter(request_id_ref=req.pk, action="reject", actor=actor).exists():
        raise PermissionDenied("another reviewer must decide an appeal")

def _restock(item):
    stock = _locked(Stock, item.stock_id)
    stock.available += item.quantity
    stock.save(update_fields=["available"])

def _release(actor, item, reason):
    _restock(item)
    _set(item, "released")
    _log(actor, "release", item, reason, item.request_id, item.stock.organization_id)

def _reopen_if_empty(actor, req, reason):
    """An approved request with nothing held or open goes back to the review queue."""
    if req.status == "approved" and not _total(req, ("reserved", "dispatched", "failed", "delivered")):
        _set(req, "submitted")
        _log(actor, "reopen", req, reason, req.pk)

@transaction.atomic
def receive_stock(actor, category, quantity, expires=None, key=None):
    _need(actor, "org")
    if quantity <= 0:
        raise ValidationError("quantity must be positive")
    category = _category(category)
    if key:
        _locked(Organization, actor.organization_id)  # serializes retries of one receipt
        old = Stock.objects.filter(organization=actor.organization_id, receipt_key=key).first()
        if old:
            if (old.category, old.received, old.expires) != (category, quantity, expires):
                raise ValidationError("receipt key already used for a different receipt")
            return old
    stock = Stock.objects.create(organization=actor.organization, category=category,
                                 received=quantity, available=quantity, expires=expires, receipt_key=key)
    _log(actor, "receive_stock", stock, org=actor.organization_id)
    return stock

@transaction.atomic
def submit(actor, category, region=None, quantity=1, description="", contact=""):
    _need(actor, "beneficiary")
    own = actor.region.casefold()
    if not own or (region is not None and region.casefold() != own):
        raise PermissionDenied("region not authorized")
    category = _category(category)
    try:
        with transaction.atomic():
            req = AssistanceRequest.objects.create(person=actor, category=category, region=own,
                                                   quantity=quantity, description=description, contact=contact)
    except IntegrityError:
        raise ValidationError("invalid or duplicate active request") from None
    _log(actor, "submit", req, request=req.pk)
    return req

@transaction.atomic
def reject(actor, rid, reason):
    req = _review(actor, rid)
    _second_reviewer(actor, req)
    if req.status != "submitted":
        raise ValidationError("invalid transition")
    _set(req, "rejected")
    _log(actor, "reject", req, reason, req.pk)
    return req

def _allocate(actor, rid, reason, expected, action):
    _need(actor, "reviewer")
    list(Organization.objects.select_for_update().filter(region=actor.region).order_by("pk"))
    req = _review(actor, rid)
    if expected == "submitted":
        _second_reviewer(actor, req)
    if req.status != expected:
        raise ValidationError("invalid transition")
    # A failed delivery must be returned before its quantity is allocated again.
    need = req.quantity - _total(req, HELD + ("failed",))
    stocks = Stock.objects.select_for_update().filter(
        Q(expires__isnull=True) | Q(expires__gte=timezone.localdate()), category=req.category, available__gt=0,
        organization__in=Organization.objects.filter(verified=True, region=req.region)).order_by("expires", "pk")
    made = 0
    for stock in stocks:
        take = min(need, stock.available)
        if take <= 0:
            break
        stock.available -= take
        stock.save(update_fields=["available"])
        item = Allocation.objects.create(request=req, stock=stock, quantity=take)
        _log(actor, "reserve", item, reason, req.pk, stock.organization_id)
        need -= take
        made += 1
    if not made:
        raise ValidationError("nothing to reserve")
    if req.status != "approved":
        _set(req, "approved")
    _log(actor, action, req, reason, req.pk)
    return req

@transaction.atomic
def approve(actor, rid, reason):
    return _allocate(actor, rid, reason, "submitted", "approve")

@transaction.atomic
def reallocate(actor, rid, reason):
    return _allocate(actor, rid, reason, "approved", "reallocate")

@transaction.atomic
def cancel(actor, rid, reason):
    _need(actor, "beneficiary", "reviewer")
    req = _locked(AssistanceRequest, rid)
    allowed = req.person_id == actor.pk if actor.role == "beneficiary" else req.region == actor.region
    if not allowed:
        raise PermissionDenied()
    if req.status not in AssistanceRequest.ACTIVE or _total(req, ("dispatched", "failed", "delivered")):
        raise ValidationError("invalid transition")
    for item in req.allocation_set.select_for_update().filter(status="reserved").order_by("pk"):
        _release(actor, item, reason)
    _set(req, "cancelled")
    _log(actor, "cancel", req, reason, req.pk)
    return req

@transaction.atomic
def close(actor, rid, reason):
    """Explicit closure of a partially delivered request."""
    req = _review(actor, rid)
    if req.status != "approved" or _total(req, OPEN) or not _total(req, ("delivered",)):
        raise ValidationError("invalid transition")
    _set(req, "closed")
    _log(actor, "close", req, reason, req.pk)
    return req

@transaction.atomic
def dispatch(actor, aid):
    _need(actor, "org")
    org = _locked(Organization, actor.organization_id)
    found = Allocation.objects.filter(pk=aid, stock__organization=org).first()
    if found is None or not org.verified:
        raise PermissionDenied()
    _locked(AssistanceRequest, found.request_id)
    item = _locked(Allocation, aid)
    expired = item.stock.expires and item.stock.expires < timezone.localdate()
    if item.status != "reserved" or expired:
        raise ValidationError("cannot dispatch")
    _set(item, "dispatched")
    _log(actor, "dispatch", item, request=item.request_id, org=org.pk)
    return item

def _transit(actor, aid, old, new, reason):
    _need(actor, "reviewer")
    found = Allocation.objects.filter(pk=aid).first()
    if found is None:
        raise ValidationError("not found")
    req = _review(actor, found.request_id)
    item = _locked(Allocation, aid)
    if item.status != old:
        raise ValidationError("invalid transition")
    _set(item, new)
    _log(actor, new, item, reason, req.pk, item.stock.organization_id)
    return item, req

@transaction.atomic
def confirm(actor, aid, reason):
    item, req = _transit(actor, aid, "dispatched", "delivered", reason)
    if _total(req, ("delivered",)) >= req.quantity:
        _set(req, "closed")
        _log(actor, "close", req, reason, req.pk)
    return item

@transaction.atomic
def fail(actor, aid, reason):
    return _transit(actor, aid, "dispatched", "failed", reason)[0]

@transaction.atomic
def confirm_return(actor, aid, reason):
    item, req = _transit(actor, aid, "failed", "returned", reason)
    _restock(item)
    _reopen_if_empty(actor, req, reason)
    return item

@transaction.atomic
def set_verified(actor, org_id, verified, reason):
    _need(actor, "admin")
    org = _locked(Organization, org_id)
    org.verified = verified
    org.save(update_fields=["verified"])
    if not verified:
        reserved = Allocation.objects.filter(stock__organization=org, status="reserved")
        for rid in sorted(set(reserved.values_list("request_id", flat=True))):
            req = _locked(AssistanceRequest, rid)
            for item in reserved.filter(request=req).select_for_update(of=("self",)).order_by("pk"):
                _release(actor, item, reason)
            _reopen_if_empty(actor, req, reason)
    _log(actor, "set_verified", org, f"{verified}: {reason}"[:300], org=org.pk)
    return org

@transaction.atomic
def appeal(actor, rid, reason):
    """One appeal per rejected request, filed by its owner."""
    _need(actor, "beneficiary")
    req = _locked(AssistanceRequest, rid)
    if req.person_id != actor.pk or req.region != actor.region.casefold():
        raise PermissionDenied()
    if req.status != "rejected" or AuditEvent.objects.filter(request_id_ref=rid, action="appeal").exists():
        raise ValidationError("invalid transition")
    try:
        with transaction.atomic():
            _set(req, "submitted")
    except IntegrityError:
        raise ValidationError("an active request already exists") from None
    _log(actor, "appeal", req, reason, req.pk)
    return req

@transaction.atomic
def release(actor, aid, reason):
    """Free a reservation that will not be dispatched (expired or unavailable goods)."""
    _need(actor, "reviewer")
    found = Allocation.objects.filter(pk=aid).first()
    if found is None:
        raise ValidationError("not found")
    req = _review(actor, found.request_id)
    item = _locked(Allocation, aid)
    if item.status != "reserved":
        raise ValidationError("invalid transition")
    _release(actor, item, reason)
    _reopen_if_empty(actor, req, reason)
    return item

@transaction.atomic
def write_off(actor, stock_id, quantity, reason):
    """Record lost, damaged or expired goods. Reserved goods must be released first."""
    _need(actor, "org")
    stock = _locked(Stock, stock_id)
    if stock.organization_id != actor.organization_id:
        raise PermissionDenied()
    if not 0 < quantity <= stock.available:
        raise ValidationError("quantity exceeds available stock")
    stock.available -= quantity
    stock.written_off += quantity
    stock.save(update_fields=["available", "written_off"])
    _log(actor, "write_off", stock, reason, org=stock.organization_id)
    return stock

def reconcile(actor):
    """Stock rows where received != available + written off + allocated. Empty means balanced."""
    _need(actor, "admin", "org")
    rows = Stock.objects.all()
    if actor.role == "org":
        rows = rows.filter(organization=actor.organization_id)
    rows = rows.annotate(allocated=Coalesce(Sum("allocation__quantity",
        filter=Q(allocation__status__in=HELD + ("failed",))), 0))
    ledger = dict(StockMovement.objects.filter(stock__in=[r.pk for r in rows])
                  .values_list("stock").annotate(Sum("available_delta")))
    report = []
    for r in rows.order_by("pk"):
        row = {"stock": r.pk, "difference": r.received - r.available - r.written_off - r.allocated}
        if ledger.get(r.pk, 0) != r.available:
            row["ledger_difference"] = r.available - ledger.get(r.pk, 0)
        if row["difference"] or "ledger_difference" in row:
            report.append(row)
    return report

# --- accounts and organizations (admin-provisioned) ---
@transaction.atomic
def register_organization(actor, name, region):
    _need(actor, "admin")
    try:
        with transaction.atomic():
            org = Organization.objects.create(name=name, region=_region(region))
    except IntegrityError:
        raise ValidationError("organization exists") from None
    _log(actor, "register_org", org, org=org.pk)
    return org

def _check_password(password, user):
    try:
        validate_password(password, user)
    except DjangoValidationError as exc:
        raise ValidationError(exc.messages) from exc

@transaction.atomic
def create_user(actor, username, password, role, region="", org_id=None):
    _need(actor, "admin")
    if role not in ("admin", "reviewer", "org", "beneficiary"):
        raise ValidationError("unknown role")
    if (role == "org") != (org_id is not None):
        raise ValidationError("org_id is required for, and only for, the org role")
    if role in ("reviewer", "beneficiary") and not region:
        raise ValidationError("region is required")
    org = _locked(Organization, org_id) if org_id is not None else None
    _check_password(password, User(username=username))
    try:
        with transaction.atomic():
            user = User.objects.create_user(username, password=password, role=role,
                                            region=_region(region), organization=org)
    except IntegrityError:
        raise ValidationError("username exists") from None
    _log(actor, "create_user", user, org=org_id)
    return user

@transaction.atomic
def set_membership(actor, user_id, org_id):
    """Move an org user to another organization; their sessions are revoked."""
    _need(actor, "admin")
    org = _locked(Organization, org_id)
    user = _locked(User, user_id)
    if user.role != "org":
        raise ValidationError("not an org user")
    user.organization = org
    user.save(update_fields=["organization"])
    AccessToken.objects.filter(user=user).delete()
    _log(actor, "set_membership", user, org=org.pk)
    return user

@transaction.atomic
def set_active(actor, user_id, active, reason):
    _need(actor, "admin")
    if user_id == actor.pk:
        raise ValidationError("cannot change your own account")
    user = _locked(User, user_id)
    user.is_active = active
    user.save(update_fields=["is_active"])
    if not active:
        AccessToken.objects.filter(user=user).delete()
    _log(actor, "set_active", user, f"{active}: {reason}"[:300])
    return user

@transaction.atomic
def change_password(actor, old_password, new_password):
    user = _locked(User, actor.pk)
    if not user.check_password(old_password):
        raise PermissionDenied("wrong password")
    _check_password(new_password, user)
    user.set_password(new_password)
    user.save(update_fields=["password"])
    AccessToken.objects.filter(user=user).delete()
    _log(user, "change_password", user)
    return user

@transaction.atomic
def set_region(actor, name, latitude, longitude, reason):
    _need(actor, "admin")
    region, _ = Region.objects.get_or_create(name=_region(name))
    region = _locked(Region, region.pk)
    old = f"{region.latitude},{region.longitude}"
    region.latitude, region.longitude = latitude, longitude
    region.save(update_fields=["latitude", "longitude"])
    _log(actor, "set_region", region, f"{old} > {latitude},{longitude}: {reason}"[:300])
    return region
