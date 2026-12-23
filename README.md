<p align="center"><img src="django_app/core/web/icon-192.png" alt="GHAITH PRO logo" width="160"></p>

# GHAITH PRO

## An Open-Source Humanitarian Operations and Resource Coordination Platform.

**ONE PLATFORM. ONE CORE. REAL HUMANITARIAN OPERATIONS.**

GHAITH PRO is an open-source initiative focused on building a connected, intelligent, accessible, and scalable digital platform for humanitarian operations.

Our vision is to bring humanitarian services, beneficiaries, applications, inventory, warehouses, distribution, deliveries, geospatial intelligence, reporting, security, and AI-powered assistance together within one unified ecosystem.

We believe technology should not only organize information. It should help people understand, coordinate, make better-informed decisions, and deliver assistance with dignity.
## Project guide · دليل المشروع

[Read the full guide · اقرأ الدليل الكامل](docs/PROJECT_GUIDE.md)
## Screenshots

<p align="center"><img src="docs/screenshots/h.jpg" width="260" alt="GHAITH PRO screenshot"> <img src="docs/screenshots/f.jpg" width="260" alt="GHAITH PRO screenshot"> <img src="docs/screenshots/nc.jpg" width="260" alt="GHAITH PRO screenshot"> <img src="docs/screenshots/bs.jpg" width="260" alt="GHAITH PRO screenshot"> <img src="docs/screenshots/bn.jpg" width="260" alt="GHAITH PRO screenshot"> <img src="docs/screenshots/ff.jpg" width="260" alt="GHAITH PRO screenshot"></p>

## Our Vision

We are building a platform where every operational component is connected through a unified architecture and a consistent source of truth.

The long-term vision includes:

- Unified Operations: Connected humanitarian workflows and shared operational data.
- AI Agent Ecosystem: Extensible intelligent agents with controlled tools, permissions, evaluation, and human oversight.
- Geospatial Intelligence: Geographic visibility into authorized warehouses, distribution centers, services, and regional resources.
- Humanitarian Assistance: Accessible guidance that helps people navigate services and applications.
- Security and Trust: Privacy, accountability, controlled access, and auditable operations.
- Global Accessibility: A user experience designed for different languages, devices, abilities, and levels of digital literacy.
- Future-ready Architecture: Modular engineering designed to evolve as technology advances.

## Built for Collaboration

GHAITH PRO is intended to be developed through global collaboration.

We welcome contributions from:

- Software engineers.
- Backend and frontend developers.
- AI and machine-learning researchers.
- UI/UX and product designers.
- Geospatial engineers.
- Accessibility specialists.
- Cybersecurity professionals.
- Database and infrastructure engineers.
- Translators and documentation contributors.
- Humanitarian technology researchers.

Whether you contribute code, architecture, design, research, testing, accessibility improvements, or documentation, your work can help move this initiative forward.

## AI With Responsibility

Our approach to AI is based on transparency, permission boundaries, verifiable information, and human oversight.

AI agents must not be presented as operational unless their actual capabilities are implemented and tested.

Sensitive humanitarian decisions must remain subject to authorized human review.

External AI providers must never receive private beneficiary information without explicit authorization and appropriate safeguards.

## Open Development

This repository is intended to support transparent development, review, and community contributions.

Please read the project documentation, contribution guidelines, and security policy before making changes.

Do not submit secrets, private beneficiary information, real credentials, or production database content.

## Project Status

This project is under active development.

Features, integrations, and operational capabilities must be evaluated according to their implementation and test status. The roadmap describes the intended direction, not a claim that every planned capability is already complete.

## Join the Mission

We invite developers and technology communities around the world to explore the architecture, review the implementation, identify problems, propose improvements, and help build a more accessible humanitarian technology ecosystem.

Technology should serve humanity.

**GHAITH PRO — Built for Humanity. Open to the World.**

---

## Documentation
[Development guide](docs/DEVELOPMENT.md) · [Agents](docs/AGENTS.md) · [Map](docs/MAP.md)

## Test status and known issues
- 36 of 36 Django tests passed on PostgreSQL 18, Python 3.14 (Termux, Android).
- GitHub Actions runs the Django tests, data upgrade and rollback, Docker Compose start and browser tests on every push: [![build](https://github.com/allamohammed1/ghaith-pro/actions/workflows/build.yml/badge.svg)](https://github.com/allamohammed1/ghaith-pro/actions/workflows/build.yml)
- On some phones the page header may stay fixed while scrolling.
- No two-factor login, password recovery or self-registration. No independent security audit or load test.

## Contributing and security
See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md). License: [MIT](LICENSE).

---

# Technical guide

## Architecture
Caddy (TLS) → Django + DRF → PostgreSQL. HTTP layer in `core/urls.py`, business rules in transactions in `core/services.py`, constraints and triggers in migrations.

## Project structure
    django_app/config/   settings, static pages and security headers
    django_app/core/     models, business rules, API, agents, migrations and unit tests
    django_app/core/web/ web client (no build step); i18n.js holds the English texts
    tests/               browser and data-upgrade checks used by CI
    docs/                development, agents and map guides

The interface is available in Arabic and English. Without Docker, see the [development guide](docs/DEVELOPMENT.md).

## Run (Docker Compose)
The Docker Compose start is checked in CI; it has not been tried on a production server.

```bash
cp .env.example .env    # fill the three secrets; generate each with: openssl rand -hex 32
docker compose up --build -d
docker compose exec app python manage.py createsuperuser
```

Open https://localhost (locally issued certificate, so the browser warns).
For a public server set `SITE_ADDRESS` to your domain and `BIND=0.0.0.0`.
Use a fresh database volume.

## World map (`/map`)
3D globe and 2D map, satellite / OSM / topographic layers, terrain, place and coordinate search, point details and distance.
No API keys. It uses public community servers with fair-use limits and no uptime guarantee (EOX, OpenStreetMap, OpenTopoMap,
Nominatim, AWS Terrain Tiles); for heavy traffic, host tiles and search yourself. Search text and viewed areas are sent to them.
Not included yet: humanitarian coverage layer, routing, forest, climate and hazard layers.

## Public help page (`/help`)
Open needs as totals per region and category, without names, addresses or contacts. Visitors can send a help offer;
only that region's reviewers and the admin see it, and they verify it before introducing anyone.

## Behind your own proxy
`X-Forwarded-For` is ignored unless `TRUSTED_PROXIES` is set (docker-compose sets 1 for Caddy).

## Tests
    cd django_app && python manage.py test core
Needs PostgreSQL and the `DB_*`, `DJANGO_SECRET_KEY` and `ALLOWED_HOSTS=testserver` variables.

## Categories and regions
Categories are fixed (`core/models.py`). Set `REGIONS` in `.env` to a comma-separated list to reject misspelled regions.

## Roadmap (not implemented yet)
AI assistant for reviewers (suggests only), MCP server with human approval, expiry alerts, beneficiary delivery code and messaging.
AI must never approve or reject a request, and no personal data may be sent to external models.

## Security design
- TLS 1.3 only. Caddy 2.10 offers hybrid post-quantum key exchange (X25519MLKEM768) to clients that support it. Certificates still use classical signatures.
- The web app uses a restricted database role: it cannot change audit or stock-ledger rows or alter tables.
- scrypt password hashing, hashed 8-hour session tokens, rate limits per address and per account.
- Organization and region checks are enforced on the server.

No system is unbreakable. There has been no independent security audit. See SECURITY.md to report issues.

## Current limits
No password reset, self-registration, MFA, push or email notifications (in-app list only), reporting, warehouses or offline mode. Database backups are your responsibility. Dependencies are not pinned by hash. A database owner can bypass the audit protections.

## Local trial on Android (Termux)
    bash run-termux.sh        # run
    bash run-termux.sh test   # tests

## المؤلف
alla mohammed. Contributors are listed on the [contributors page](https://github.com/allamohammed1/ghaith-pro/graphs/contributors).

## GHAITH Agent Center

Rule-based agents at `/agents`, with human approval for sensitive actions. No language model is connected. See [docs/AGENTS.md](docs/AGENTS.md).

Status: covered by the Django tests above; not reviewed for production use.



my site
🌐 https://www.yomavia.com/ar
