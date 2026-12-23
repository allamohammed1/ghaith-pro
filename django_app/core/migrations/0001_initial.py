# Written by hand (Django unavailable when authored). Not yet checked against models with `makemigrations --check`.
import django.contrib.auth.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
from django.db.models import F, Q
import core.models

def pk():
    return ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID"))

def fk(to, **kw):
    kw.setdefault("on_delete", django.db.models.deletion.PROTECT)
    return models.ForeignKey(to=to, **kw)

def check(name, q):
    return models.CheckConstraint(condition=q, name=name)

class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]
    operations = [
        migrations.CreateModel("Organization", [pk(),
            ("name", models.CharField(max_length=120, unique=True)),
            ("region", models.CharField(max_length=80)),
            ("verified", models.BooleanField(default=False))]),
        migrations.CreateModel("User", [pk(),
            ("password", models.CharField(max_length=128, verbose_name="password")),
            ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
            ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
            ("username", models.CharField(error_messages={"unique": "A user with that username already exists."}, help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.", max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name="username")),
            ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
            ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
            ("email", models.EmailField(blank=True, max_length=254, verbose_name="email address")),
            ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
            ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
            ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
            ("role", models.CharField(choices=[(r, r) for r in ("admin", "reviewer", "org", "beneficiary")], default="beneficiary", max_length=20)),
            ("region", models.CharField(blank=True, max_length=80)),
            ("organization", fk("core.organization", blank=True, null=True)),
            ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
            ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
        ], options={"verbose_name": "user", "verbose_name_plural": "users", "abstract": False},
           managers=[("objects", core.models.AppUserManager())]),
        migrations.AddConstraint("user", check("org_role_has_organization",
            Q(role="org", organization__isnull=False) | (~Q(role="org") & Q(organization__isnull=True)))),
        migrations.CreateModel("Stock", [pk(),
            ("category", models.CharField(max_length=80)),
            ("received", models.PositiveIntegerField()),
            ("available", models.PositiveIntegerField()),
            ("expires", models.DateField(blank=True, null=True)),
            ("organization", fk("core.organization"))]),
        migrations.AddConstraint("stock", check("stock_bound", Q(available__lte=F("received")))),
        migrations.AddConstraint("stock", check("stock_received_positive", Q(received__gt=0))),
        migrations.CreateModel("AssistanceRequest", [pk(),
            ("category", models.CharField(max_length=80)),
            ("region", models.CharField(max_length=80)),
            ("quantity", models.PositiveIntegerField()),
            ("status", models.CharField(default="submitted", max_length=20)),
            ("created", models.DateTimeField(auto_now_add=True)),
            ("person", fk(settings.AUTH_USER_MODEL))]),
        migrations.AddConstraint("assistancerequest", check("quantity_positive", Q(quantity__gt=0))),
        migrations.AddConstraint("assistancerequest", check("request_status_valid",
            Q(status__in=("submitted", "approved", "rejected", "cancelled", "closed")))),
        migrations.AddConstraint("assistancerequest", models.UniqueConstraint(fields=["person", "category"],
            condition=Q(status__in=("submitted", "approved")), name="one_active_request")),
        migrations.CreateModel("Allocation", [pk(),
            ("quantity", models.PositiveIntegerField()),
            ("status", models.CharField(default="reserved", max_length=20)),
            ("request", fk("core.assistancerequest")),
            ("stock", fk("core.stock"))]),
        migrations.AddConstraint("allocation", check("allocation_positive", Q(quantity__gt=0))),
        migrations.AddConstraint("allocation", check("allocation_status_valid",
            Q(status__in=("reserved", "dispatched", "delivered", "failed", "returned", "released")))),
        migrations.CreateModel("AuditEvent", [pk(),
            ("action", models.CharField(max_length=40)),
            ("request_id_ref", models.BigIntegerField(blank=True, db_index=True, null=True)),
            ("organization_id_ref", models.BigIntegerField(blank=True, db_index=True, null=True)),
            ("entity", models.BigIntegerField()),
            ("reason", models.CharField(blank=True, max_length=300)),
            ("at", models.DateTimeField(auto_now_add=True)),
            ("actor", fk(settings.AUTH_USER_MODEL))]),
        migrations.CreateModel("AccessToken", [pk(),
            ("digest", models.CharField(max_length=64, unique=True)),
            ("created", models.DateTimeField(auto_now_add=True)),
            ("expires", models.DateTimeField()),
            ("user", fk(settings.AUTH_USER_MODEL, on_delete=django.db.models.deletion.CASCADE))]),
    ]
