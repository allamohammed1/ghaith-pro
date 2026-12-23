from django.db import migrations

FORWARD = """
CREATE FUNCTION ghaith_audit_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'audit events are append-only' USING ERRCODE = 'restrict_violation'; END $$;
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON core_auditevent
  FOR EACH ROW EXECUTE FUNCTION ghaith_audit_immutable();

CREATE FUNCTION ghaith_state_machine() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.status <> OLD.status AND NOT (OLD.status || '>' || NEW.status) = ANY (TG_ARGV) THEN
    RAISE EXCEPTION 'illegal transition % to %', OLD.status, NEW.status USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER request_states BEFORE UPDATE ON core_assistancerequest FOR EACH ROW
  EXECUTE FUNCTION ghaith_state_machine('submitted>approved','submitted>rejected','submitted>cancelled',
    'approved>submitted','approved>cancelled','approved>closed');
CREATE TRIGGER allocation_states BEFORE UPDATE ON core_allocation FOR EACH ROW
  EXECUTE FUNCTION ghaith_state_machine('reserved>dispatched','reserved>released',
    'dispatched>delivered','dispatched>failed','failed>returned');
"""
REVERSE = """
DROP TRIGGER audit_immutable ON core_auditevent;
DROP TRIGGER request_states ON core_assistancerequest;
DROP TRIGGER allocation_states ON core_allocation;
DROP FUNCTION ghaith_audit_immutable(); DROP FUNCTION ghaith_state_machine();
"""

class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
