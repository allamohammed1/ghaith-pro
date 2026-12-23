import django.db.models.deletion
from django.db import migrations, models

FORWARD = """
CREATE FUNCTION ghaith_stock_ledger() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'INSERT' THEN
    INSERT INTO core_stockmovement (stock_id, available_delta, written_off_delta, at)
    VALUES (NEW.id, NEW.available, NEW.written_off, now());
  ELSIF NEW.available <> OLD.available OR NEW.written_off <> OLD.written_off THEN
    INSERT INTO core_stockmovement (stock_id, available_delta, written_off_delta, at)
    VALUES (NEW.id, NEW.available - OLD.available, NEW.written_off - OLD.written_off, now());
  END IF;
  RETURN NULL;
END $$;
INSERT INTO core_stockmovement (stock_id, available_delta, written_off_delta, at)
  SELECT id, available, written_off, now() FROM core_stock;
CREATE TRIGGER stock_ledger AFTER INSERT OR UPDATE ON core_stock
  FOR EACH ROW EXECUTE FUNCTION ghaith_stock_ledger();
CREATE TRIGGER movement_immutable BEFORE UPDATE OR DELETE ON core_stockmovement
  FOR EACH ROW EXECUTE FUNCTION ghaith_audit_immutable();
"""
REVERSE = """
DROP TRIGGER movement_immutable ON core_stockmovement;
DROP TRIGGER stock_ledger ON core_stock;
DROP FUNCTION ghaith_stock_ledger();
"""

class Migration(migrations.Migration):
    dependencies = [("core", "0003_appeals_writeoffs")]
    operations = [
        migrations.AddField("stock", "receipt_key", models.CharField(blank=True, max_length=64, null=True)),
        migrations.AddConstraint("stock", models.UniqueConstraint(
            fields=["organization", "receipt_key"], name="one_receipt_per_key")),
        migrations.CreateModel("StockMovement", [
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("available_delta", models.IntegerField()),
            ("written_off_delta", models.IntegerField()),
            ("at", models.DateTimeField()),
            ("stock", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.stock"))]),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
