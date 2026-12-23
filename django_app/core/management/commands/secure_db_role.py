"""Create the least-privilege database role the web app connects as. Run as the table owner."""
import os
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from psycopg import sql

class Command(BaseCommand):
    def handle(self, *args, **options):
        password = os.environ.get("APP_DB_PASSWORD", "")
        if len(password) < 16:
            raise CommandError("APP_DB_PASSWORD must be at least 16 characters")
        with transaction.atomic(), connection.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'ghaith_app'")
            verb = "ALTER" if cur.fetchone() else "CREATE"
            cur.execute(sql.SQL(verb + " ROLE ghaith_app LOGIN PASSWORD {}").format(
                sql.Literal(password)).as_string(cur.cursor))
            for statement in (
                "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM ghaith_app",
                "GRANT USAGE ON SCHEMA public TO ghaith_app",
                "GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO ghaith_app",
                "GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO ghaith_app",
                "GRANT DELETE ON core_accesstoken, ghaith_cache TO ghaith_app",
                "REVOKE UPDATE ON core_auditevent, core_stockmovement, core_agentrun FROM ghaith_app",
                "REVOKE INSERT, UPDATE ON django_migrations FROM ghaith_app",
            ):
                cur.execute(statement)
