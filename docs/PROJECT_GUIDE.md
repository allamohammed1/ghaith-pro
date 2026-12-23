# GHAITH PRO — Project Guide

<div align="center">

<p dir="rtl">بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ</p>

<p dir="rtl">﴿وَمَا بِكُم مِّن نِّعْمَةٍ فَمِنَ اللَّهِ﴾</p>

<p dir="rtl">صَدَقَ اللَّهُ الْعَظِيمُ<br>القرآن الكريم، سورة النحل، الآية ٥٣</p>

<p>In the name of Allah, the Most Gracious, the Most Merciful</p>

<p><em>“And whatever of comfort ye enjoy, it is from Allah.”</em></p>

<p>The Holy Qur’an, Surah An-Nahl (16), verse 53<br>Translation of the meaning: M. M. Pickthall</p>

</div>

---

[English](#english) · [العربية](#arabic)

<a id="english"></a>

## English

**Contents:** [Identity](#en-1) · [Architecture](#en-2) · [Roles](#en-3) · [Request lifecycle](#en-4) · [Organisations](#en-5) · [Stock](#en-6) · [Allocation](#en-7) · [Delivery](#en-8) · [Appeals](#en-9) · [Audit](#en-10) · [Authentication](#en-11) · [Data models](#en-12) · [Migrations](#en-13) · [Business logic](#en-14) · [API](#en-15) · [Agents](#en-16) · [Approval](#en-17) · [Interface](#en-18) · [Public help](#en-19) · [Maps](#en-20) · [Services](#en-21) · [Testing](#en-22) · [Termux](#en-23) · [Installation](#en-24) · [Security](#en-25) · [Unfinished](#en-26) · [Contributing](#en-27) · [Production readiness](#en-28)

### How to read the status labels

| Label | Meaning |
|---|---|
| Implemented | Present in the source code |
| Unit tested | Covered by a Django test in the repository |
| CI checked | Exercised by the GitHub Actions workflow |
| Tried locally | Tried on an Android phone |
| Partial | Only part of the capability exists |
| Planned | Not implemented |

Test results quoted here are those recorded by the project. This guide was written by reading the source code; it is not an independent audit.

<a id="en-1"></a>

### 1. Identity, mission and objectives

GHAITH PRO is open-source software under the MIT licence for coordinating humanitarian aid. It takes a request from the person in need to a confirmed delivery.

Its objectives are to:

- serve people with dignity and protect their details;
- prevent the same stock being promised twice;
- keep a record of who decided what, and why;
- leave sensitive decisions to people.

The wider vision in the README, including warehouses and AI assistance, is **planned**, not present.

<a id="en-2"></a>

### 2. System architecture

```mermaid
flowchart LR
  B[Browser] -->|HTTPS| C[Caddy]
  C --> G[Gunicorn]
  G --> A[Django and DRF]
  A --> S[services.py]
  S --> D[(PostgreSQL)]
```

`core/urls.py` validates input and calls a service. `core/services.py` checks permissions and applies the rules inside a transaction. PostgreSQL constraints and triggers form a second line of defence.

| Path | Purpose |
|---|---|
| `django_app/config/` | Settings, page routes and security headers |
| `django_app/core/` | Models, rules, API, agents and tests |
| `django_app/core/web/` | Web client, with no build step |
| `django_app/core/migrations/` | Database history |
| `tests/` | Browser and upgrade checks |
| `docs/` | Project documentation |
| `.github/` | Workflow and bug report template |

<a id="en-3"></a>

### 3. Roles and permissions

| Role | May do | Limit |
|---|---|---|
| `admin` | Register and verify organisations, manage accounts and regions, view organisations, build and control agents | Cannot approve a request |
| `reviewer` | Approve, reject, reallocate, release, cancel, confirm, record failure and return, close, decide agent suggestions | Own region only |
| `org` | Receive, dispatch and write off stock | Own organisation only |
| `beneficiary` | Submit, appeal and cancel requests | Own requests only |

Every signed-in user may change their password and sign out. Accounts are created by an administrator. Status: **implemented, unit tested**.

<a id="en-4"></a>

### 4. The assistance request lifecycle

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> approved
  submitted --> rejected
  submitted --> cancelled
  rejected --> submitted: appeal
  approved --> submitted: nothing held or delivered
  approved --> cancelled
  approved --> closed
```

A request carries a category, quantity, description, contact and region. The region must match the beneficiary's account. Each person may hold one active request per category. Description and contact are required by the web form but optional in the API.

A request may be cancelled only while nothing is dispatched, failed or delivered. Status: **implemented, unit tested, tried locally** (one request from submission to closure).

<a id="en-5"></a>

### 5. Organisations and verification

An organisation has a unique name, a region and a verification flag. Only the administrator changes the flag. Stock from an unverified organisation is never reserved, and it cannot dispatch. Removing verification releases its reserved allocations; a request left with nothing held returns to review.

<a id="en-6"></a>

### 6. Stock and stock movements

- An `org` user records a receipt with category, quantity and optional expiry date.
- The API requires a receipt `key`, so a repeated submission does not add the stock twice.
- Lost, damaged or expired goods are written off with a reason. Reserved goods must be released first.
- A database trigger writes every change of balance to `StockMovement`.
- `reconciliation` compares receipts, balances, allocations and movements. An empty list means they agree.

Categories: `food`, `clothing`, `medical`, `shelter`, `hygiene`, `education`, `other`. Free category names are accepted through the API unless `STRICT_CATEGORIES=1`.

<a id="en-7"></a>

### 7. Allocation and reservation

Approval reserves stock of the same category from verified organisations in the same region, taking the earliest expiry first and skipping expired stock. One request may draw on several stock records.

If stock covers only part of the quantity, that part is reserved. `reallocate` reserves the remainder later. If nothing can be reserved, approval fails.

Rows are locked in a fixed order (organisation, request, allocation, stock) to prevent overselling and deadlocks. Concurrent approval is **unit tested**.

<a id="en-8"></a>

### 8. Dispatch, delivery and failure

```mermaid
stateDiagram-v2
  [*] --> reserved
  reserved --> dispatched
  reserved --> released
  dispatched --> delivered
  dispatched --> failed
  failed --> returned
```

The organisation dispatches. The reviewer confirms delivery or records a failure. Failed goods return to stock only after `confirm_return`. A request closes automatically when the full quantity is delivered; a partly delivered one can be closed with `close` once nothing is still open.

<a id="en-9"></a>

### 9. Rejection and appeal

A rejection needs a reason. The owner may appeal once, which returns the request to `submitted`. The reviewer who rejected it may not decide it again, so the region needs a second reviewer.

<a id="en-10"></a>

### 10. Audit events and accountability

`AuditEvent` records the actor, action, record, reason and time, in the same transaction as the change. The model and a database trigger forbid editing or deletion. Reviewers and administrators can read the trace of a request. Notifications are built from this log and carry no names, reasons or contact details.

<a id="en-11"></a>

### 11. Authentication, sessions and tokens

- `login` returns a random token, sent as `Authorization: Token <token>`.
- Only its SHA-256 digest is stored. It expires after 8 hours.
- `logout` ends one session; `logout_all` ends every session.
- Changing a password, deactivating an account or moving an `org` user ends that user's sessions.
- The web client keeps the token in `sessionStorage`.

<a id="en-12"></a>

### 12. Database models, relationships and constraints

```mermaid
erDiagram
  Organization ||--o{ User : employs
  Organization ||--o{ Stock : holds
  User ||--o{ AssistanceRequest : submits
  AssistanceRequest ||--o{ Allocation : receives
  Stock ||--o{ Allocation : supplies
  Stock ||--o{ StockMovement : records
  User ||--o{ AuditEvent : performs
  Agent ||--o{ AgentRun : has
  Agent ||--o{ AgentProposal : suggests
```

Other models: `AccessToken` (sessions), `Region` (map centre) and `HelpOffer` (visitor offers).

Main constraints: quantities are positive; available plus written-off stock cannot exceed receipts; only an `org` user belongs to an organisation; one active request per person and category; one pending suggestion per action and target; coordinates lie within valid ranges.

<a id="en-13"></a>

### 13. Migrations and triggers

| Migration | Adds |
|---|---|
| `0001_initial` | Core tables |
| `0002_database_guards` | Append-only audit and legal status transitions |
| `0003_appeals_writeoffs` | Appeals and write-offs |
| `0004_stock_ledger` | Stock movements and receipt keys |
| `0005_request_details` | Description and contact |
| `0006_region` | Regions |
| `0007_agents` | Agents, runs, suggestions and seven agents |
| `0008_region_agent` | Region analysis agent |
| `0009_help_offer` | Help offers |

Never edit an applied migration; add a new one. Back up before rolling back, because removing columns or tables deletes their data.

<a id="en-14"></a>

### 14. Business logic: `services.py`

| Area | Functions |
|---|---|
| Requests | `submit`, `approve`, `reallocate`, `reject`, `appeal`, `cancel`, `close` |
| Allocations | `release`, `dispatch`, `confirm`, `fail`, `confirm_return` |
| Stock | `receive_stock`, `write_off`, `reconcile` |
| Administration | `register_organization`, `set_verified`, `create_user`, `set_membership`, `set_active`, `set_region` |
| Account | `change_password` |

To add an operation: check the role and scope, use a transaction, lock rows in the established order, record an audit event, expose it in `core/urls.py` and add a test.

<a id="en-15"></a>

### 15. API and request handling

Base path: `/api/v1/`.

| Access | `POST` routes |
|---|---|
| Public | `login`, `public/offer` |
| Signed in | `logout`, `logout_all`, `change_password` |
| Beneficiary | `submit`, `appeal`, `cancel` |
| Reviewer | `approve`, `reject`, `reallocate`, `release`, `confirm`, `fail`, `confirm_return`, `close`, `cancel`, `agents/decide` |
| Organisation | `receive_stock`, `dispatch`, `write_off` |
| Administrator | `register_organization`, `set_verified`, `create_user`, `set_membership`, `set_active`, `set_region`, `agents/create`, `agents/state` |
| According to agent tools | `agents/run`, `agents/run_all` |

`GET` routes: `public/needs` (public); `me`, `categories`, `requests`, `allocations`, `stocks`, `organizations`, `summary`, `activity`, `notifications`, `map_data`, `agents`, `requests/<id>/trace`, `reconciliation`, `offers`.

Results are limited by role. The `requests`, `allocations`, `stocks` and `organizations` lists return 100 rows; use `?after=<last id>` for more. API responses are not cached.

```bash
curl -X POST http://127.0.0.1:8000/api/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"YOUR_USER","password":"YOUR_PASSWORD"}'
```

<a id="en-16"></a>

### 16. Rule-based agents

Agents follow fixed rules. **No language model is connected.** The page is `/agents`.

| Tool | What it does |
|---|---|
| `guide` | Explains steps for each role |
| `my_requests` | Explains the status of a beneficiary's requests |
| `review_queue` | Flags missing details and compares demand with stock |
| `stock_check` | Warns of expired stock and stock expiring within 14 days |
| `delivery_watch` | Follows dispatched, failed and expired reservations |
| `report` | Counts requests and allocations by status |
| `data_quality` | Finds missing contacts, unmapped regions and unverified stock holders |
| `region_balance` | Shows surplus and shortage by region |

Each tool reads at most 200 rows where it lists records. Status: **implemented, unit tested, CI checked**. **Known failure:** in a local phone trial, agent runs were recorded as "failed". The cause has not been confirmed.

<a id="en-17"></a>

### 17. Human approval and permission boundaries

An agent sees only what its caller may see. It may suggest `approve` or `release`, and nothing changes until a reviewer of that region accepts. The normal service rules then apply. An administrator can enable, disable or isolate an agent; isolation dismisses its pending suggestions. New agents start disabled. Agents are not deleted through the application.

<a id="en-18"></a>

### 18. Arabic and English interfaces

Arabic is the source language and is displayed right to left; `i18n.js` supplies English. The client also offers larger text, read-aloud help where the phone supports speech, in-app notifications refreshed every 15 seconds, and CSV download of lists. Pages: `/`, `/agents`, `/map`, `/help`.

To add text, write the Arabic string and add its English equivalent. A full accessibility review has not been carried out.

<a id="en-19"></a>

### 19. Public assistance information and privacy

`/help` shows submitted needs as totals by region and category, without names or contacts. A visitor may offer help for an open need, giving a name and contact. Only the administrator and that region's reviewers see offers.

Note that offers hold personal data. No retention or deletion procedure exists, and small totals could identify someone in a small community. Operators should assess both.

<a id="en-20"></a>

### 20. Maps and external dependencies

`/map` offers a 3D globe and a 2D map with satellite, street and topographic layers, terrain, search and distance. It loads CesiumJS from jsDelivr and uses EOX, OpenStreetMap, OpenTopoMap, AWS Terrain Tiles and, optionally, Esri and Nominatim. These providers see viewed areas and search text, and impose their own limits.

Place search is off until `GEOCODER_URL` is set. `ESRI_API_KEY` is visible to the browser, so restrict it. See [MAP.md](MAP.md).

<a id="en-21"></a>

### 21. Docker, PostgreSQL, Caddy and Gunicorn

| Component | Configuration |
|---|---|
| `db` | PostgreSQL 17 with a persistent volume |
| `migrate` | Runs migrations, creates the cache table and the limited role |
| `app` | Python 3.12, three Gunicorn workers, user `nobody`, read-only file system |
| `proxy` | Caddy 2.10, TLS 1.3, 64 KB request limit, HSTS |

The application connects as `ghaith_app`. Re-run the `migrate` service after schema changes so that permissions are applied.

<a id="en-22"></a>

### 22. GitHub Actions and testing

There are 36 Django tests: 12 core, 7 agent, 7 rule-engine, 4 security, 3 event and 3 public-page. The project records 36 of 36 passing on PostgreSQL 18 and Python 3.14 in Termux.

The workflow in `.github/workflows/build.yml` runs on every push and pull request with PostgreSQL 17 and Python 3.12. It:

- checks for missing migrations and runs the tests;
- upgrades sample data, rolls back and upgrades again;
- starts Docker Compose and checks key pages;
- tests the agents page and notifications in a real browser.

A passing check does not prove every function, nor readiness for production.

```bash
cd django_app && ALLOWED_HOSTS=testserver python manage.py test core
```

This command needs PostgreSQL, `DB_PASSWORD` and a `DJANGO_SECRET_KEY` of at least 50 characters.

<a id="en-23"></a>

### 23. Android development with Termux

Termux is a separate environment from Docker and CI. It uses Django's development server, without Caddy or Gunicorn, and does not create the limited database role. Use it for local trials only.

```bash
bash run-termux.sh
bash run-termux.sh test
```

The first command installs what is missing, prepares PostgreSQL, applies migrations and serves `http://127.0.0.1:8000`.

<a id="en-24"></a>

### 24. Installation and deployment

From the project folder:

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec app python manage.py createsuperuser
```

Before the second command, fill in `DB_PASSWORD`, `APP_DB_PASSWORD` and `DJANGO_SECRET_KEY`; `openssl rand -hex 32` generates each. Open `https://localhost`; the browser warns about the local certificate. For a public server, set `SITE_ADDRESS` and `BIND=0.0.0.0`.

> **Warning:** the Docker start is CI checked but has not been tried on a production server. Never commit `.env`.

First use: create the administrator; register and verify an organisation; create its user, two reviewers and a beneficiary in the same region; receive stock; submit a request.

Setup without Docker is described in [DEVELOPMENT.md](DEVELOPMENT.md).

<a id="en-25"></a>

### 25. Security architecture and limitations

**In place:** scrypt password hashing; a minimum of 10 characters with common and numeric passwords refused; hashed tokens; a limited database role in Docker; server-side scope checks; security headers; TLS 1.3 through Caddy.

**Rate limits:** anonymous calls 20 per minute; login 5 per minute per address and account; password change 5 per minute; help offers 5 per hour.

**Limitations:**

- No multi-factor authentication and no independent audit.
- The application adds no field-level encryption to contact details.
- A database owner can bypass audit protections.
- Dependencies are not pinned by hash.
- Backups are the operator's responsibility.

Report vulnerabilities privately, as in [SECURITY.md](../SECURITY.md).

<a id="en-26"></a>

### 26. Unfinished features

| Item | Status |
|---|---|
| Password recovery, self-registration, two-factor login | Planned or absent |
| Email and push notifications | Absent; in-app only |
| Advanced reporting | Partial: summaries and CSV |
| Warehouses, offline mode, delivery code, messaging | Absent or planned |
| AI assistant, MCP server, automatic expiry alerts | Planned |
| Routing and humanitarian, climate or hazard map layers | Absent |
| Agent scheduling and cost limits | Absent |

The README also notes that the page header may stay fixed while scrolling on some phones.

<a id="en-27"></a>

### 27. Contribution and governance

1. Fork the repository and create a branch.
2. Make one focused change and add tests.
3. Run the tests.
4. Open a pull request stating how you verified it.

Use the [bug report template](../.github/ISSUE_TEMPLATE/bug.md) for ordinary faults. Follow [CONTRIBUTING.md](../CONTRIBUTING.md) and the [Code of Conduct](../CODE_OF_CONDUCT.md). Never use real beneficiary data. The [licence](../LICENSE) is MIT. The README names alla mohammed as author; no formal governance body is documented.

<a id="en-28"></a>

### 28. Production readiness

**GHAITH PRO has not been shown to be ready for production.** Before real use:

- [ ] resolve the agent run failure;
- [ ] trial deployment on a staging server;
- [ ] test backup and restore;
- [ ] obtain an independent security review;
- [ ] run load tests;
- [ ] define privacy, consent, retention and deletion rules;
- [ ] test every role on real devices in both languages;
- [ ] set up monitoring and incident response;
- [ ] check map providers' terms.

---

<div dir="rtl">

<a id="arabic"></a>

## العربية

**المحتويات:** [الهُويّة](#ar-1) · [البنية](#ar-2) · [الأدوار](#ar-3) · [دورة الطلب](#ar-4) · [المنظمات](#ar-5) · [المخزون](#ar-6) · [الحجز](#ar-7) · [التسليم](#ar-8) · [الاعتراض](#ar-9) · [التدقيق](#ar-10) · [المصادقة](#ar-11) · [النماذج](#ar-12) · [الترحيلات](#ar-13) · [قواعد العمل](#ar-14) · [واجهة البرمجة](#ar-15) · [الوكلاء](#ar-16) · [الموافقة البشرية](#ar-17) · [الواجهة](#ar-18) · [صفحة العون](#ar-19) · [الخرائط](#ar-20) · [الخدمات](#ar-21) · [الاختبار](#ar-22) · [Termux](#ar-23) · [التثبيت](#ar-24) · [الأمن](#ar-25) · [ما لم يكتمل](#ar-26) · [المساهمة](#ar-27) · [جاهزية الإنتاج](#ar-28)

### دلالةُ أوصاف الحالة

| الوصف | معناه |
|---|---|
| مُنفَّذ | موجودٌ في الشيفرة المصدرية |
| مُختبَرٌ بالوحدات | يشمله اختبارٌ من اختبارات Django في المستودع |
| مفحوصٌ آليّاً | يمرّ به مسارُ GitHub Actions |
| مُجرَّبٌ محلّيّاً | جُرِّب على هاتفٍ يعمل بنظام أندرويد |
| جزئيّ | بعضُ القدرة موجودٌ لا كلُّها |
| مُزمَع | لم يُنفَّذ بعد |

ونتائجُ الاختبارات المذكورةُ هنا هي ما أثبته المشروع. وقد كُتب هذا الدليلُ من قراءة الشيفرة، وليس هو بمراجعةٍ مستقلّة.

<a id="ar-1"></a>

### ١. الهُويّةُ والرسالةُ والمقاصد

«غيث» برمجيّةٌ مفتوحةُ المصدر برخصة MIT، لتنسيق العون الإنساني، تصحب الطلبَ من صاحب الحاجة إلى أن يثبت وصولُ العون إليه.

ومقاصدُها:

- أن يُعانَ الناسُ مع حفظ كرامتهم وصَوْن بياناتهم.
- ألّا يُوعَدَ بالمخزون الواحد مرّتين.
- أن يُحفظَ مَن قضى بالأمر، وبمَ قضى، ولِمَ.
- أن يبقى الفصلُ في الأمور الحسّاسة بيد الإنسان.

وأمّا الرؤيةُ الواسعةُ في ملفّ التعريف، ومنها المستودعاتُ ومعونةُ الذكاء الاصطناعي، فهي **مُزمَعةٌ** لا قائمة.

<a id="ar-2"></a>

### ٢. بنيةُ النظام

يمضي الطلبُ من المتصفّح إلى Caddy، ثم Gunicorn، ثم تطبيقِ Django، ثم ملفِّ `services.py`، ثم قاعدةِ PostgreSQL.

فملفُّ `core/urls.py` يتحقّق من المدخلات ويستدعي الخدمة، وملفُّ `core/services.py` يفحص الصلاحيّةَ ويُجري القواعدَ داخل معاملةٍ واحدة، ثم تقوم قيودُ قاعدة البيانات ومُشغِّلاتُها حارساً ثانياً.

| الموضع | غايته |
|---|---|
| `django_app/config/` | الإعدادات ومسارات الصفحات وترويسات الأمن |
| `django_app/core/` | النماذج والقواعد وواجهة البرمجة والوكلاء والاختبارات |
| `django_app/core/web/` | واجهة المتصفّح، بلا خطوة بناء |
| `django_app/core/migrations/` | تاريخ قاعدة البيانات |
| `tests/` | فحوص المتصفّح والترقية |
| `docs/` | وثائق المشروع |
| `.github/` | مسار الفحص وقالب البلاغ عن الأخطاء |

<a id="ar-3"></a>

### ٣. الأدوارُ والصلاحيّات

| الدور | ما له أن يفعل | حدُّه |
|---|---|---|
| المدير `admin` | تسجيلُ المنظمات وتوثيقُها، وإدارةُ الحسابات والمناطق، والاطّلاعُ على المنظمات، وإنشاءُ الوكلاء وضبطُهم | لا يقبل طلبَ عون |
| المراجع `reviewer` | القبولُ والردُّ واستكمالُ الحجز وإطلاقُه والإلغاءُ وتأكيدُ التسليم وإثباتُ التعذّر والرجوع والإغلاقُ والبتُّ في اقتراحات الوكلاء | في منطقته وحدَها |
| المنظمة `org` | استلامُ المخزون وإرسالُه وشطبُه | مخزونُ منظمتها وحدَه |
| المستفيد `beneficiary` | تقديمُ الطلب والاعتراضُ عليه وإلغاؤه | طلباتُه وحدَها |

ولكلِّ من دخل أن يبدّل كلمةَ مروره وأن يخرج. والمديرُ هو الذي ينشئ الحسابات. الحالة: **مُنفَّذ، مُختبَرٌ بالوحدات**.

<a id="ar-4"></a>

### ٤. دورةُ طلب العون

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> approved
  submitted --> rejected
  submitted --> cancelled
  rejected --> submitted: appeal
  approved --> submitted: nothing held or delivered
  approved --> cancelled
  approved --> closed
```

الأحوال: `submitted` مُقدَّم، و`approved` مقبول، و`rejected` مردود، و`cancelled` مُلغى، و`closed` مُغلق.

ويشتمل الطلبُ على الصنف والمقدار والوصف ووسيلة التواصل والمنطقة، ولا بدّ أن توافق المنطقةُ ما في حساب المستفيد. وليس للمرء في الصنف الواحد إلا طلبٌ قائمٌ واحد. والوصفُ ووسيلةُ التواصل لازمان في نموذج الموقع، اختياريّان في واجهة البرمجة.

ولا يصحّ الإلغاءُ إلا إن لم يكن ثَمّ ما أُرسل أو تعذّر أو سُلِّم. الحالة: **مُنفَّذ، مُختبَرٌ بالوحدات، مُجرَّبٌ محلّيّاً** (طلبٌ واحدٌ من تقديمه إلى إغلاقه).

<a id="ar-5"></a>

### ٥. المنظماتُ وتوثيقُها

للمنظمة اسمٌ لا يتكرّر، ومنطقةٌ، وعلامةُ توثيقٍ لا يبدّلها إلا المدير. فلا يُحجز من مخزون منظمةٍ غيرِ موثّقة، وليس لها أن تُرسل. وإذا رُفع التوثيقُ أُطلقت حجوزاتُها التي لم تُرسل، ورجع إلى المراجعة كلُّ طلبٍ لم يبقَ له شيء.

<a id="ar-6"></a>

### ٦. المخزونُ وحركتُه

- يُثبت مستخدمُ المنظمة الواردَ بصنفه ومقداره وتاريخ انتهائه إن وُجد.
- تشترط واجهةُ البرمجة مفتاحاً للوارد `key`، حتى لا يُحسب مرّتين إن أُعيد إرسالُه.
- يُشطب المفقودُ والتالفُ والمنتهي مع ذكر السبب، ويُطلَق المحجوزُ قبل شطبه.
- يكتب مُشغِّلٌ في قاعدة البيانات كلَّ تغيّرٍ في الرصيد في `StockMovement`.
- تقابل خدمةُ المطابقة `reconciliation` بين الوارد والأرصدة والحجوزات والحركات، وخلوُّ القائمة دليلُ الاتّفاق.

والأصناف: `food` الطعام، و`clothing` الكساء، و`medical` الدواء، و`shelter` المأوى، و`hygiene` النظافة، و`education` التعليم، و`other` غيرها. وتقبل واجهةُ البرمجة أسماءَ أصنافٍ أخرى ما لم يُضبط `STRICT_CATEGORIES=1`.

<a id="ar-7"></a>

### ٧. التخصيصُ والحجز

إذا قُبل الطلبُ حُجز له من صنفه في مخزون المنظمات الموثّقة في منطقته، الأقربِ انتهاءً فالأقرب، ويُترك ما انتهت صلاحيتُه. وقد يُجمع له من أكثرَ من مخزون.

فإن لم يفِ المخزونُ إلا ببعض المقدار حُجز ذلك البعض، ويُستكمل بعدُ بخدمة `reallocate`. وإن لم يوجد ما يُحجز لم يتمّ القبول.

وتُقفل الصفوفُ على ترتيبٍ ثابت: المنظمة، فالطلب، فالحجز، فالمخزون؛ دفعاً لتجاوز الرصيد ولتعارض الأقفال. وتزامنُ الموافقات **مُختبَرٌ بالوحدات**.

<a id="ar-8"></a>

### ٨. الإرسالُ والتسليمُ والتعذّر

```mermaid
stateDiagram-v2
  [*] --> reserved
  reserved --> dispatched
  reserved --> released
  dispatched --> delivered
  dispatched --> failed
  failed --> returned
```

الأحوال: `reserved` محجوز، و`released` مُطلَق، و`dispatched` مُرسل، و`delivered` مُسلَّم، و`failed` متعذّر، و`returned` راجعٌ إلى المخزن.

ترسل المنظمةُ العون، ثم يؤكّد المراجعُ وصولَه أو يُثبت تعذّرَه. ولا يعود المتعذّرُ إلى المخزون حتى يُؤكَّد رجوعُه بخدمة `confirm_return`. ويُغلق الطلبُ من تلقاء نفسه إذا سُلِّم المقدارُ كلُّه، ولِمَا سُلِّم بعضُه خدمةُ `close` متى لم يبقَ فيه شيءٌ معلَّق.

<a id="ar-9"></a>

### ٩. الردُّ والاعتراض

لا يُردّ طلبٌ إلا بسبب. ولصاحبه اعتراضٌ واحدٌ يُرجعه إلى حال التقديم، ولا يفصل فيه مَن ردّه أوّلَ مرّة؛ فتحتاج المنطقةُ إلى مراجعٍ ثانٍ.

<a id="ar-10"></a>

### ١٠. أحداثُ التدقيق والمساءلة

يُثبت `AuditEvent` الفاعلَ والفعلَ والسجلَّ والسببَ والوقت، في المعاملة نفسها التي يقع فيها التغيير. ويمنع النموذجُ ومُشغِّلُ قاعدة البيانات تعديلَه وحذفَه. وللمراجع والمدير أن يتتبّعا تاريخَ الطلب. والتنبيهاتُ مستمدّةٌ من هذا السجلّ، وليس فيها أسماءٌ ولا أسبابٌ ولا وسائلُ تواصل.

<a id="ar-11"></a>

### ١١. المصادقةُ والجلساتُ ورموزُ الدخول

- تُعيد خدمةُ `login` رمزاً عشوائيّاً يُرسل في الترويسة `Authorization: Token <token>`.
- لا يُحفظ من الرمز إلا بصمتُه بخوارزمية SHA-256، وصلاحيتُه ثماني ساعات.
- تُنهي `logout` جلسةً واحدة، وتُنهي `logout_all` الجلساتِ كلَّها.
- تنقطع جلساتُ المستخدم إذا بدّل كلمةَ مروره، أو عُطِّل حسابُه، أو نُقل مستخدمُ المنظمة إلى أخرى.
- تحفظ واجهةُ المتصفّح الرمزَ في `sessionStorage`.

<a id="ar-12"></a>

### ١٢. النماذجُ وعلاقاتُها وقيودُها

| العلاقة | بيانها |
|---|---|
| `Organization` ← `User` و`Stock` | للمنظمة مستخدموها ومخزونُها |
| `User` ← `AssistanceRequest` | للمستفيد طلباتُه |
| `AssistanceRequest` و`Stock` ← `Allocation` | الحجزُ يصل الطلبَ بالمخزون |
| `Stock` ← `StockMovement` | لكلِّ مخزونٍ تاريخُ رصيده |
| `User` ← `AuditEvent` | لكلِّ حدثٍ فاعل |
| `Agent` ← `AgentRun` و`AgentProposal` | للوكيل تشغيلُه واقتراحاتُه |

ومعها `AccessToken` للجلسات، و`Region` لمراكز المناطق، و`HelpOffer` لعروض الزائرين.

وأهمُّ القيود: المقاديرُ موجبة؛ ولا يزيد المتاحُ والمشطوبُ على الوارد؛ ولا ينتسب إلى منظمةٍ إلا مستخدمُها؛ وطلبٌ قائمٌ واحدٌ للشخص في الصنف؛ واقتراحٌ معلَّقٌ واحدٌ للفعل على السجلّ الواحد؛ والإحداثيّاتُ في حدودها الصحيحة.

<a id="ar-13"></a>

### ١٣. الترحيلاتُ والمُشغِّلات

| الترحيل | ما يضيفه |
|---|---|
| `0001_initial` | الجداول الأساسية |
| `0002_database_guards` | منع تعديل التدقيق، وضبط انتقال الأحوال |
| `0003_appeals_writeoffs` | الاعتراض والشطب |
| `0004_stock_ledger` | حركة المخزون ومفتاح الوارد |
| `0005_request_details` | الوصف ووسيلة التواصل |
| `0006_region` | المناطق |
| `0007_agents` | الوكلاء وتشغيلهم واقتراحاتهم، وسبعة وكلاء |
| `0008_region_agent` | وكيل تحليل المناطق |
| `0009_help_offer` | عروض العون |

لا تعدّل ترحيلاً سبق تطبيقُه، بل أنشئ غيرَه. وخذ نسخةً احتياطيّةً قبل الرجوع، فإنّ حذفَ الحقول والجداول يُذهب بياناتِها.

<a id="ar-14"></a>

### ١٤. قواعدُ العمل في `services.py`

| الباب | الدوالّ |
|---|---|
| الطلبات | `submit`, `approve`, `reallocate`, `reject`, `appeal`, `cancel`, `close` |
| الحجوزات | `release`, `dispatch`, `confirm`, `fail`, `confirm_return` |
| المخزون | `receive_stock`, `write_off`, `reconcile` |
| الإدارة | `register_organization`, `set_verified`, `create_user`, `set_membership`, `set_active`, `set_region` |
| الحساب | `change_password` |

ولإضافة عمليّة: تحقّق من الدور والنطاق، واجعلها في معاملة، واقفل الصفوفَ على الترتيب المقرَّر، وأثبت حدثَ التدقيق، ثم أظهرها في `core/urls.py` واختبرها.

<a id="ar-15"></a>

### ١٥. واجهةُ البرمجة ومعالجةُ الطلبات

المسارُ الأساس: `/api/v1/`.

| من له الحقّ | مسارات `POST` |
|---|---|
| العموم | `login`, `public/offer` |
| كلُّ من دخل | `logout`, `logout_all`, `change_password` |
| المستفيد | `submit`, `appeal`, `cancel` |
| المراجع | `approve`, `reject`, `reallocate`, `release`, `confirm`, `fail`, `confirm_return`, `close`, `cancel`, `agents/decide` |
| المنظمة | `receive_stock`, `dispatch`, `write_off` |
| المدير | `register_organization`, `set_verified`, `create_user`, `set_membership`, `set_active`, `set_region`, `agents/create`, `agents/state` |
| بحسب أدوات الوكيل | `agents/run`, `agents/run_all` |

ومسارات `GET`: `public/needs` للعموم، ثم `me`, `categories`, `requests`, `allocations`, `stocks`, `organizations`, `summary`, `activity`, `notifications`, `map_data`, `agents`, `requests/<id>/trace`, `reconciliation`, `offers`.

والنتائجُ مقيَّدةٌ بالدور. وتُعيد قوائمُ `requests` و`allocations` و`stocks` و`organizations` مئةَ صفٍّ، ويُطلب ما بعدها بـ `?after=<last id>`. ولا تُخزَّن ردودُ واجهة البرمجة مؤقّتاً.

```bash
curl -X POST http://127.0.0.1:8000/api/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"YOUR_USER","password":"YOUR_PASSWORD"}'
```

<a id="ar-16"></a>

### ١٦. الوكلاءُ العاملون بالقواعد

يعملون بقواعدَ ثابتة، **ولم يُوصَل بهم نموذجٌ لغوي**. وصفحتُهم `/agents`.

| الأداة | عملها |
|---|---|
| `guide` | تبيّن خطواتِ الاستعمال لكلِّ دور |
| `my_requests` | تشرح للمستفيد حالَ طلباته |
| `review_queue` | تنبّه على النقص، وتقابل الحاجةَ بالمخزون |
| `stock_check` | تنبّه على المنتهي، وما ينتهي خلال أربعةَ عشرَ يوماً |
| `delivery_watch` | تتابع المُرسلَ والمتعذّرَ والمحجوزَ من منتهٍ |
| `report` | تُحصي الطلباتِ والحجوزاتِ بحسب أحوالها |
| `data_quality` | تكشف نقصَ وسائل التواصل، والمناطقَ الغائبةَ عن الخريطة، والمنظماتِ غيرَ الموثّقة ذاتَ المخزون |
| `region_balance` | تُظهر الفائضَ والعجزَ في كلِّ منطقة |

ولا تقرأ الأداةُ في قوائم السجلّات أكثرَ من مئتي صفّ. الحالة: **مُنفَّذ، مُختبَرٌ بالوحدات، مفحوصٌ آليّاً**. **إخفاقٌ معلوم:** في تجربةٍ محلّيّةٍ على الهاتف سُجِّل تشغيلُ الوكلاء «مخفقاً»، ولم يُتحقَّق من سببه بعد.

<a id="ar-17"></a>

### ١٧. الموافقةُ البشريّةُ وحدودُ الصلاحيّة

لا يرى الوكيلُ إلا ما يراه مَن شغّله. وله أن يقترح قبولَ طلبٍ `approve` أو إطلاقَ حجزٍ `release`، ولا يتغيّر شيءٌ حتى يُمضيَه مراجعُ المنطقة، ثم تجري عليه قواعدُ العمل المعتادة. وللمدير أن يُفعِّل الوكيلَ أو يوقفَه أو يعزلَه، وبالعزل تسقط اقتراحاتُه المعلَّقة. ويبدأ كلُّ وكيلٍ جديدٍ موقوفاً، ولا يُحذف الوكلاءُ من خلال التطبيق.

<a id="ar-18"></a>

### ١٨. الواجهةُ بالعربيّة والإنجليزيّة

العربيّةُ هي الأصل، وتُعرض من اليمين إلى اليسار، ويمدّ ملفُّ `i18n.js` بالنصّ الإنجليزي. وفي الواجهة تكبيرُ الخطّ، وقراءةُ الإرشاد بصوتٍ مسموعٍ إن أتاح الهاتفُ ذلك، وتنبيهاتٌ داخليّةٌ تتجدّد كلَّ خمسَ عشرةَ ثانية، وتنزيلُ القوائم بصيغة CSV. والصفحات: `/` و`/agents` و`/map` و`/help`.

وإذا أضفتَ نصّاً فاكتبه بالعربيّة، وأتبعه بمقابله الإنجليزي. ولم تُجرَ بعدُ مراجعةٌ شاملةٌ لسهولة الوصول.

<a id="ar-19"></a>

### ١٩. صفحةُ العون العامّةُ وصَوْنُ الخصوصيّة

تعرض `/help` الحاجاتِ المُقدَّمةَ أعداداً بحسب المنطقة والصنف، دون اسمٍ ولا وسيلة تواصل. وللزائر أن يعرض عونَه على حاجةٍ قائمة، ذاكراً اسمَه ووسيلةَ التواصل معه، ولا يطّلع على العروض إلا المديرُ ومراجعو المنطقة.

وليُعلم أنّ العروضَ تحوي بياناتٍ شخصيّة، وليس لحفظها وحذفها إجراءٌ مقرَّر، وأنّ الأعدادَ القليلةَ في الجماعة الصغيرة قد تدلّ على أصحابها؛ فعلى مشغّل المنصّة أن ينظر في الأمرين.

<a id="ar-20"></a>

### ٢٠. الخرائطُ وما تعتمد عليه

تعرض `/map` كرةً أرضيّةً وخريطةً مسطّحة، بطبقات الأقمار الصناعيّة والطرق والتضاريس، مع البحث وقياس المسافة. وتُحمَّل مكتبةُ CesiumJS من jsDelivr، وتُستمدّ البياناتُ من EOX وOpenStreetMap وOpenTopoMap وAWS Terrain Tiles، ومن Esri وNominatim إن فُعِّلا. ويطّلع هؤلاء على ما يُستعرض من البقاع وما يُبحث عنه، ولهم حدودُهم في الاستعمال.

والبحثُ عن الأماكن مغلقٌ حتى يُضبط `GEOCODER_URL`. والمفتاح `ESRI_API_KEY` ظاهرٌ للمتصفّح، فقيِّده. وانظر [دليل الخريطة](MAP.md).

<a id="ar-21"></a>

### ٢١. Docker وPostgreSQL وCaddy وGunicorn

| المكوّن | إعداده |
|---|---|
| `db` | قاعدة PostgreSQL 17 بوحدة تخزينٍ دائمة |
| `migrate` | ينفّذ الترحيلات، وينشئ جدولَ التخزين المؤقّت والدورَ المحدود |
| `app` | Python 3.12، وثلاثةُ عمّال Gunicorn، بالمستخدم `nobody`، ونظامِ ملفّاتٍ للقراءة فقط |
| `proxy` | Caddy 2.10، وTLS 1.3، وحدُّ الطلب 64 كيلوبايت، وHSTS |

ويتّصل التطبيقُ بقاعدة البيانات بالمستخدم `ghaith_app`. فأعد تشغيلَ خدمة `migrate` بعد تغيير البنية لتُطبَّق الصلاحيّات.

<a id="ar-22"></a>

### ٢٢. GitHub Actions والاختبارُ الآلي

اختباراتُ Django ستّةٌ وثلاثون: اثنا عشرَ للأساس، وسبعةٌ للوكلاء، وسبعةٌ لمحرّك القواعد، وأربعةٌ للأمن، وثلاثةٌ للأحداث، وثلاثةٌ للصفحات العامّة. وقد أثبت المشروعُ نجاحَها كلِّها على PostgreSQL 18 وPython 3.14 في Termux.

ويعمل المسارُ `.github/workflows/build.yml` عند كلِّ رفعٍ وطلب دمج، على PostgreSQL 17 وPython 3.12، فيقوم بما يأتي:

- يتحقّق من اكتمال الترحيلات، ويشغّل الاختبارات.
- يرقّي بياناتٍ تجريبيّة، ثم يرجع بها، ثم يرقّيها.
- يُقلع خدماتِ Docker Compose ويفحص الصفحاتِ الأساسيّة.
- يمتحن صفحةَ الوكلاء والتنبيهاتِ في متصفّحٍ حقيقي.

ونجاحُ الفحص لا يُثبت سلامةَ كلِّ وظيفة، ولا الجاهزيّةَ للإنتاج.

```bash
cd django_app && ALLOWED_HOSTS=testserver python manage.py test core
```

ويلزم لهذا الأمر PostgreSQL، والمتغيّرُ `DB_PASSWORD`، و`DJANGO_SECRET_KEY` لا يقلّ عن خمسين حرفاً.

<a id="ar-23"></a>

### ٢٣. التطويرُ على أندرويد بتطبيق Termux

بيئةُ Termux غيرُ بيئة Docker والفحص الآلي؛ فهي تستعمل خادمَ Django التطويري، دون Caddy ولا Gunicorn، ولا تنشئ الدورَ المحدودَ في قاعدة البيانات. فاقصرها على التجربة المحلّيّة.

```bash
bash run-termux.sh
bash run-termux.sh test
```

يثبّت الأمرُ الأوّلُ ما ينقص، ويهيّئ PostgreSQL، وينفّذ الترحيلات، ثم يشغّل الخادمَ على `http://127.0.0.1:8000`.

<a id="ar-24"></a>

### ٢٤. التثبيتُ والنشر

من مجلّد المشروع:

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec app python manage.py createsuperuser
```

واملأ قبل الأمر الثاني المتغيّراتِ `DB_PASSWORD` و`APP_DB_PASSWORD` و`DJANGO_SECRET_KEY`، وولِّد كلَّ قيمةٍ بالأمر `openssl rand -hex 32`. ثم افتح `https://localhost`، وسينبّهك المتصفّحُ إلى الشهادة المحلّيّة. وللخادم العامّ اضبط `SITE_ADDRESS` و`BIND=0.0.0.0`.

> **تحذير:** الإقلاعُ بحاويات Docker مفحوصٌ آليّاً، ولم يُجرَّب على خادم إنتاج. ولا ترفع ملفَّ `.env` إلى المستودع أبداً.

وأوّلُ الاستعمال: أنشئ المدير؛ ثم سجّل منظمةً ووثّقها؛ ثم أنشئ مستخدمَها ومراجعَين ومستفيداً في المنطقة نفسها؛ ثم أثبت المخزون؛ ثم قدّم طلباً.

وأمّا التثبيتُ دون Docker ففي [دليل التطوير](DEVELOPMENT.md).

<a id="ar-25"></a>

### ٢٥. بنيةُ الأمن وحدودُها

**القائم:** تجزئةُ كلمات المرور بخوارزمية scrypt؛ وألّا تقلّ عن عشرة أحرف، ورفضُ الشائعة والمؤلَّفة من الأرقام وحدَها؛ وحفظُ بصمات الرموز دونها؛ ودورٌ محدودٌ في قاعدة البيانات عند استعمال Docker؛ وفحصُ النطاق في الخادم؛ وترويساتُ الأمن؛ وTLS 1.3 عبر Caddy.

**حدودُ المحاولات:** عشرون في الدقيقة للمجهول؛ وخمسٌ للدخول في الدقيقة لكلِّ عنوانٍ وحساب؛ وخمسٌ لتبديل كلمة المرور في الدقيقة؛ وخمسةُ عروض عونٍ في الساعة.

**وجوهُ القصور:**

- لا مصادقةَ متعدّدةَ العوامل، ولا مراجعةَ مستقلّة.
- لا يُضيف التطبيقُ تعميةً خاصّةً بحقول وسائل التواصل.
- مالكُ قاعدة البيانات قادرٌ على تجاوز حماية التدقيق.
- الاعتماديّاتُ غيرُ مثبَّتةٍ ببصماتها.
- النسخُ الاحتياطي على مشغّل المنصّة.

وأبلغ عن الثغرات سرّاً كما في [سياسة الأمن](../SECURITY.md).

<a id="ar-26"></a>

### ٢٦. ما لم يكتمل

| الأمر | حاله |
|---|---|
| استعادة كلمة المرور، والتسجيل الذاتي، والتحقّق بخطوتين | مُزمَع أو غير موجود |
| تنبيهات البريد والهاتف | غير موجودة، والتنبيه داخل التطبيق وحده |
| التقارير المتقدّمة | جزئيّ: خلاصاتٌ وملفّاتُ CSV |
| المستودعات، والعمل دون اتّصال، ورمز التسليم، والمراسلة | غير موجود أو مُزمَع |
| مساعد الذكاء الاصطناعي، وخادم MCP، وتنبيه انتهاء الصلاحية التلقائي | مُزمَع |
| رسم المسارات، وطبقات العون والمناخ والأخطار | غير موجودة |
| جدولة الوكلاء وحدود الكلفة | غير موجودة |

وذكر ملفُّ التعريف أنّ رأسَ الصفحة قد يبقى ثابتاً عند التمرير في بعض الهواتف.

<a id="ar-27"></a>

### ٢٧. المساهمةُ وتدبيرُ المشروع

1. انسخ المستودعَ إلى حسابك وأنشئ فرعاً.
2. أجرِ تغييراً واحداً محدَّدَ الغاية، وأضف اختباراتِه.
3. شغّل الاختبارات.
4. افتح طلبَ دمجٍ تبيّن فيه كيف تحقّقت من عملك.

واستعمل [قالبَ البلاغ](../.github/ISSUE_TEMPLATE/bug.md) للأخطاء غير الأمنيّة، والتزم [دليلَ المساهمة](../CONTRIBUTING.md) و[ميثاقَ السلوك](../CODE_OF_CONDUCT.md). ولا تستعمل بياناتِ مستفيدين حقيقيّين قطّ. و[الرخصة](../LICENSE) هي MIT. ويذكر ملفُّ التعريف أنّ المؤلّف alla mohammed، وليس للمشروع هيئةُ إشرافٍ موثَّقة.

<a id="ar-28"></a>

### ٢٨. شروطُ الجاهزيّة للإنتاج

**لم يثبت بعدُ أنّ «غيث» جاهزٌ للإنتاج.** وقبل استعماله في الواقع:

- [ ] معالجةُ إخفاق تشغيل الوكلاء.
- [ ] تجربةُ النشر على خادمٍ تجريبي.
- [ ] اختبارُ النسخ الاحتياطي والاستعادة.
- [ ] مراجعةٌ أمنيّةٌ مستقلّة.
- [ ] اختبارُ التحمّل تحت الضغط.
- [ ] تقريرُ قواعد الخصوصيّة والموافقة ومدّة الحفظ والحذف.
- [ ] اختبارُ الأدوار كلِّها على أجهزةٍ حقيقيّةٍ باللغتين.
- [ ] إعدادُ المراقبة وخطّةِ مواجهة الحوادث.
- [ ] مراجعةُ شروط مزوّدي الخرائط.

</div>
