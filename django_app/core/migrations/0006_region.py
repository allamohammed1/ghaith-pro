from django.db import migrations, models
from django.db.models import Q

def seed(apps, schema_editor):
    db, names = schema_editor.connection.alias, set()
    for model in ("User", "Organization", "AssistanceRequest"):
        rows = apps.get_model("core", model).objects.using(db).values_list("region", flat=True).distinct()
        names.update(n.casefold() for n in rows if n)
    Region = apps.get_model("core", "Region")
    Region.objects.using(db).bulk_create([Region(name=n) for n in sorted(names) if len(n) <= 80], ignore_conflicts=True)

class Migration(migrations.Migration):
    dependencies = [("core", "0005_request_details")]
    operations = [
        migrations.CreateModel(name="Region", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=80, unique=True)),
            ("latitude", models.FloatField(blank=True, null=True)),
            ("longitude", models.FloatField(blank=True, null=True)),
        ], options={"constraints": [models.CheckConstraint(name="region_point_valid",
            condition=Q(latitude__isnull=True, longitude__isnull=True) | Q(latitude__gte=-90, latitude__lte=90,
                longitude__gte=-180, longitude__lte=180))]}),
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
