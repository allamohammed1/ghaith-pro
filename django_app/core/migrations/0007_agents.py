import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

SEED = [
    ("خدمة المستفيدين", "يشرح للمستفيد حالة طلباته والخطوة التالية.", ["my_requests"]),
    ("الإرشاد", "يشرح خطوات استخدام المنصة حسب الدور.", ["guide"]),
    ("تحليل الطلبات", "يكشف النواقص ويقارن الطلبات بالمخزون ويقترح دون أن يقرر.", ["review_queue"]),
    ("المخزون", "ينبه على المخزون المنتهي أو القريب من الانتهاء.", ["stock_check"]),
    ("التسليمات", "يتابع المُرسل والمتعذر والمحجوز من مخزون منتهي.", ["delivery_watch"]),
    ("التقارير", "يلخص أعداد الطلبات والتخصيصات حسب الحالة.", ["report"]),
    ("جودة البيانات", "يكشف البيانات الناقصة والمناطق غير الظاهرة على الخريطة.", ["data_quality"]),
]

def seed(apps, schema_editor):
    Agent = apps.get_model("core", "Agent")
    for name, purpose, tools in SEED:
        Agent.objects.get_or_create(name=name, defaults={"purpose": purpose, "tools": tools})

def pk():
    return ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID"))

def fk(to, **extra):
    return models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=to, **extra)

class Migration(migrations.Migration):
    dependencies = [("core", "0006_region")]
    operations = [
        migrations.CreateModel(name="Agent", fields=[pk(),
            ("name", models.CharField(max_length=80, unique=True)),
            ("purpose", models.CharField(max_length=300)),
            ("tools", models.JSONField(default=list)),
            ("state", models.CharField(default="enabled", max_length=10))],
            options={"constraints": [models.CheckConstraint(name="agent_state_valid",
                condition=models.Q(state__in=("enabled", "disabled", "isolated")))]}),
        migrations.CreateModel(name="AgentRun", fields=[pk(),
            ("agent", fk("core.agent")), ("actor", fk(settings.AUTH_USER_MODEL)),
            ("ok", models.BooleanField()), ("findings", models.PositiveIntegerField(default=0)),
            ("error", models.CharField(blank=True, max_length=200)),
            ("at", models.DateTimeField(auto_now_add=True))]),
        migrations.CreateModel(name="AgentProposal", fields=[pk(),
            ("agent", fk("core.agent")), ("action", models.CharField(max_length=20)),
            ("target", models.BigIntegerField()), ("region", models.CharField(max_length=80)),
            ("reason", models.CharField(max_length=300)),
            ("status", models.CharField(default="pending", max_length=10)),
            ("decided_by", fk(settings.AUTH_USER_MODEL, blank=True, null=True)),
            ("created", models.DateTimeField(auto_now_add=True))],
            options={"constraints": [models.UniqueConstraint(fields=["action", "target"],
                condition=models.Q(status="pending"), name="one_pending_proposal")]}),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
