# Development guide

## Architecture
Caddy (TLS) → Django + DRF → PostgreSQL. All under `django_app/`.

- `config/`: settings, pages and security headers.
- `core/urls.py`: API. `core/services.py`: business rules in transactions.
- `core/agents.py`, `core/agents_engine.py`: rule-based agents (no language model).
- `core/web/`: web client, no build step. Arabic is the source language; add the English text of any new string to `core/web/i18n.js`.

## Setup
Docker: see the README. Without Docker you need Python 3.12+ and PostgreSQL:

    python -m venv .venv && . .venv/bin/activate
    pip install -r django_app/requirements.txt
    export DB_PASSWORD=... DJANGO_SECRET_KEY=...   # key: 50 characters or more
    cd django_app && python manage.py migrate && python manage.py createcachetable
    python manage.py createsuperuser && python manage.py runserver

## Environment variables
See `.env.example`: `DB_PASSWORD`, `APP_DB_PASSWORD`, `DJANGO_SECRET_KEY`, `SITE_ADDRESS`, `BIND`, `REGIONS`, `GEOCODER_URL`, `ESRI_API_KEY`, `GEOCODER_LOW_VOLUME`, `STRICT_CATEGORIES`.
Outside Docker also: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `ALLOWED_HOSTS`, `TRUSTED_PROXIES`.

## Database
PostgreSQL only. Models in `core/models.py`: `Organization`, `AppUserManager`, `User`, `Stock`, `AssistanceRequest`, `Allocation`, `AppendOnly`, `AuditEvent`, `AccessToken`, `StockMovement`, `Region`, `Agent`, `AgentRun`, `AgentProposal`, `HelpOffer`.
Schema, constraints and triggers are in `core/migrations/`; never edit an applied migration.

## API
Base path `/api/v1/`. Token from `login`, sent as `Authorization: Token <token>`.
Methods, fields and permissions are defined in `core/urls.py`, `core/public.py` and `core/services.py`.

- `agents`
- `agents/run`
- `agents/run_all`
- `agents/create`
- `agents/state`
- `agents/decide`
- `login`
- `public/needs`
- `public/offer`
- `offers`
- `logout`
- `me`
- `summary`
- `map_data`
- `activity`
- `notifications`
- `set_region`
- `categories`
- `stocks`
- `organizations`
- `logout_all`
- `reconciliation`
- `appeal`
- `release`
- `write_off`
- `requests/<int:rid>/trace`
- `reallocate`
- `cancel`
- `close`
- `register_organization`
- `create_user`
- `set_membership`
- `set_active`
- `change_password`
- `requests`
- `allocations`
- `submit`
- `receive_stock`
- `approve`
- `reject`
- `dispatch`
- `confirm`
- `fail`
- `confirm_return`
- `set_verified`

## Tests
    cd django_app && ALLOWED_HOSTS=testserver python manage.py test core

Browser and upgrade checks in `tests/` run from `.github/workflows/build.yml`.
