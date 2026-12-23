#!/usr/bin/env bash
# Local trial on Android (Termux) only. Not for public deployment.
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
PGDATA="$PREFIX/var/lib/postgresql"
command -v pg_ctl >/dev/null && command -v python >/dev/null || pkg install -y python postgresql
[ -d "$HOME/venv" ] || python -m venv "$HOME/venv"
. "$HOME/venv/bin/activate"
python -c "import django, rest_framework, psycopg, tzdata" 2>/dev/null || \
  pip install "Django>=5.2.20,<5.3" "djangorestframework>=3.18.2,<3.19" "psycopg>=3.2,<3.3" tzdata
[ -f "$PGDATA/PG_VERSION" ] || initdb -D "$PGDATA"
pg_ctl -D "$PGDATA" status >/dev/null || pg_ctl -D "$PGDATA" -w -l "$HOME/pg.log" start
if [ ! -f "$HOME/ghaith.env" ]; then
  (umask 077; printf 'export DB_HOST=127.0.0.1 DB_PASSWORD=%s DJANGO_SECRET_KEY=%s\n' "$(python -c "import secrets;print(secrets.token_hex(16))")" "$(python -c "import secrets;print(secrets.token_hex(32))")" > "$HOME/ghaith.env")
fi
. "$HOME/ghaith.env"
if [ "$(psql -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='ghaith'")" = 1 ]; then VERB=ALTER; else VERB=CREATE; fi
psql -q -d postgres -c "$VERB ROLE ghaith LOGIN CREATEDB PASSWORD '$DB_PASSWORD'"
[ "$(psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='ghaith'")" = 1 ] || createdb -O ghaith ghaith
cd "$ROOT/django_app"
if [ "$1" = test ]; then ALLOWED_HOSTS=testserver exec python manage.py test core; fi
python manage.py migrate --noinput
python manage.py createcachetable
if [ "$(psql -d ghaith -tAc "SELECT count(*) FROM core_user WHERE is_superuser")" = 0 ]; then
  echo "Create the admin account (password: 10 characters or more)"
  python manage.py createsuperuser
fi
echo "Open http://127.0.0.1:8000  (Ctrl+C to stop)"
exec python manage.py runserver 127.0.0.1:8000 --noreload
