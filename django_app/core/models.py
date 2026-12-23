from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.db.models import Q

class Organization(models.Model):
    name = models.CharField(max_length=120, unique=True)
    region = models.CharField(max_length=80)
    verified = models.BooleanField(default=False)

class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra["role"] = "admin"
        return super().create_superuser(username, email, password, **extra)

class User(AbstractUser):
    objects = AppUserManager()
    role = models.CharField(max_length=20, default="beneficiary",
        choices=[(r, r) for r in ("admin", "reviewer", "org", "beneficiary")])
    region = models.CharField(max_length=80, blank=True)
    organization = models.ForeignKey(Organization, null=True, blank=True, on_delete=models.PROTECT)
    class Meta(AbstractUser.Meta):
        constraints = [models.CheckConstraint(name="org_role_has_organization",
            condition=(Q(role="org", organization__isnull=False) | (~Q(role="org") & Q(organization__isnull=True))))]

# One fixed vocabulary, so a request always matches the stock that can fill it.
CATEGORIES = ("food", "clothing", "medical", "shelter", "hygiene", "education", "other")

class Stock(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    category = models.CharField(max_length=80)
    received = models.PositiveIntegerField()
    available = models.PositiveIntegerField()
    written_off = models.PositiveIntegerField(default=0)
    expires = models.DateField(null=True, blank=True)
    receipt_key = models.CharField(max_length=64, null=True, blank=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(received__gte=models.F("available") + models.F("written_off")), name="stock_bound"),
            models.CheckConstraint(condition=Q(received__gt=0), name="stock_received_positive"),
            models.UniqueConstraint(fields=["organization", "receipt_key"], name="one_receipt_per_key")]

class AssistanceRequest(models.Model):
    description = models.CharField(max_length=500, blank=True)
    contact = models.CharField(max_length=120, blank=True)
    ACTIVE = ("submitted", "approved")
    person = models.ForeignKey(User, on_delete=models.PROTECT)
    category = models.CharField(max_length=80)
    region = models.CharField(max_length=80)
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default="submitted")
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="quantity_positive"),
            models.CheckConstraint(condition=Q(status__in=("submitted", "approved", "rejected", "cancelled", "closed")),
                                   name="request_status_valid"),
            models.UniqueConstraint(fields=["person", "category"], condition=Q(status__in=("submitted", "approved")),
                                    name="one_active_request")]

class Allocation(models.Model):
    request = models.ForeignKey(AssistanceRequest, on_delete=models.PROTECT)
    stock = models.ForeignKey(Stock, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default="reserved")
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0), name="allocation_positive"),
            models.CheckConstraint(condition=Q(status__in=("reserved", "dispatched", "delivered", "failed", "returned", "released")),
                                   name="allocation_status_valid")]

class AppendOnly(models.QuerySet):
    def update(self, **kwargs):
        raise ValueError("audit events are append-only")
    def delete(self):
        raise ValueError("audit events are append-only")

class AuditEvent(models.Model):
    objects = AppendOnly.as_manager()
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    action = models.CharField(max_length=40)
    request_id_ref = models.BigIntegerField(null=True, blank=True, db_index=True)
    organization_id_ref = models.BigIntegerField(null=True, blank=True, db_index=True)
    entity = models.BigIntegerField()
    reason = models.CharField(max_length=300, blank=True)
    at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("audit events are append-only")
        super().save(*args, **kwargs)
    def delete(self, *args, **kwargs):
        raise ValueError("audit events are append-only")

class AccessToken(models.Model):
    """One row per login session. Only the SHA-256 digest of the key is stored."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    created = models.DateTimeField(auto_now_add=True)
    expires = models.DateTimeField()

class StockMovement(models.Model):
    """Balance history. Rows are written only by a database trigger and cannot be edited."""
    stock = models.ForeignKey(Stock, on_delete=models.PROTECT)
    available_delta = models.IntegerField()
    written_off_delta = models.IntegerField()
    at = models.DateTimeField()

class Region(models.Model):
    """Central point of a city or area, set by an admin. Never a person's home."""
    name = models.CharField(max_length=80, unique=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    class Meta:
        constraints = [models.CheckConstraint(name="region_point_valid",
            condition=Q(latitude__isnull=True, longitude__isnull=True) | Q(latitude__gte=-90, latitude__lte=90,
                longitude__gte=-180, longitude__lte=180))]

class Agent(models.Model):
    """A rule-based agent. Never deleted: stop or isolate it instead."""
    name = models.CharField(max_length=80, unique=True)
    purpose = models.CharField(max_length=300)
    tools = models.JSONField(default=list)
    state = models.CharField(max_length=10, default="enabled")
    class Meta:
        constraints = [models.CheckConstraint(name="agent_state_valid",
            condition=Q(state__in=("enabled", "disabled", "isolated")))]

class AgentRun(models.Model):
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT)
    actor = models.ForeignKey(User, on_delete=models.PROTECT)
    ok = models.BooleanField()
    findings = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=200, blank=True)
    at = models.DateTimeField(auto_now_add=True)

class AgentProposal(models.Model):
    """A sensitive action waiting for a human reviewer."""
    agent = models.ForeignKey(Agent, on_delete=models.PROTECT)
    action = models.CharField(max_length=20)
    target = models.BigIntegerField()
    region = models.CharField(max_length=80)
    reason = models.CharField(max_length=300)
    status = models.CharField(max_length=10, default="pending")
    decided_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["action", "target"], condition=Q(status="pending"),
            name="one_pending_proposal")]

class HelpOffer(models.Model):
    """A visitor's offer to help. Seen only by the region's reviewers, who make the introduction."""
    region = models.CharField(max_length=80)
    category = models.CharField(max_length=80)
    name = models.CharField(max_length=80)
    contact = models.CharField(max_length=120)
    message = models.CharField(max_length=300, blank=True)
    created = models.DateTimeField(auto_now_add=True)
