from django.db import migrations

def seed(apps, schema_editor):
    apps.get_model("core", "Agent").objects.get_or_create(name="تحليل المناطق", defaults={
        "purpose": "يقارن الطلب بالمخزون في كل منطقة ويقترح التنسيق دون نقل أي شيء.", "tools": ["region_balance"]})

class Migration(migrations.Migration):
    dependencies = [("core", "0007_agents")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
