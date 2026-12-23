from django.db import migrations, models
from django.db.models import F, Q

TRIGGER = """
DROP TRIGGER request_states ON core_assistancerequest;
CREATE TRIGGER request_states BEFORE UPDATE ON core_assistancerequest FOR EACH ROW
  EXECUTE FUNCTION ghaith_state_machine(%s);
"""
OLD = ("'submitted>approved','submitted>rejected','submitted>cancelled',"
       "'approved>submitted','approved>cancelled','approved>closed'")

class Migration(migrations.Migration):
    dependencies = [("core", "0002_database_guards")]
    operations = [
        migrations.AddField("stock", "written_off", models.PositiveIntegerField(default=0)),
        migrations.RemoveConstraint("stock", "stock_bound"),
        migrations.AddConstraint("stock", models.CheckConstraint(
            condition=Q(received__gte=F("available") + F("written_off")), name="stock_bound")),
        migrations.RunSQL(TRIGGER % (OLD + ",'rejected>submitted'"), TRIGGER % OLD),
    ]
