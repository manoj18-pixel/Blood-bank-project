# BloodLink — Complete Project Documentation

> **Version:** 2026-12-22 · **Repository:** `manoj18-pixel/Blood-bank-project` · **Test status:** 168 passed

---

## 1. Project Overview

**BloodLink** is a community blood-donor matching platform. People who need blood post a request; compatible, available donors nearby can offer help or receive a direct request. The platform matches people and arrangements — **it never sells, stores, transports, or tests blood**, and there are **no payments or middlemen**.

| Principle | Implementation |
|---|---|
| Privacy first | Phone numbers are masked until a donor accepts an offer or replies **"I Will Help"** to a direct request. |
| Medical safety | Final eligibility screening and cross-matching are always done by the hospital or licensed blood bank. |
| Free community service | No payment flow, no blood marketplace, no transaction fees. |
| Safe donation cadence | 90-day cooldown is enforced after every recorded donation. |
| Server-rendered & lightweight | Jinja + vanilla CSS/JS; no frontend build step or heavy framework. |

**Primary user roles**

1. **Requester** — creates and manages blood requests, accepts offers, sends direct donor requests.
2. **Donor** — maintains availability, searches compatible requests, sends offers, replies "I Will Help".
3. **Admin** — moderates users/requests, verifies emails, suspends accounts, sends AI SMS/WhatsApp reminders, views audit logs.

---

## 2. Programming Languages, Technologies & Tools

### 2.1 Languages

| Language | Where it is used |
|---|---|
| **Python 3.12** | Backend application, business rules, services, CLI commands, seeding, pytest suite |
| **HTML5** | Semantic page markup inside Jinja templates |
| **Jinja2** | Server-side template rendering, layout inheritance, macros, filters, context globals |
| **CSS3** | Complete design system: custom properties, grid/flexbox, responsive breakpoints, animations, reduced-motion support |
| **JavaScript (ES6+, vanilla)** | Guide video-style player, AI chat widget, Tamil voice I/O, progressive form enhancements |
| **SQL** | Relational schema and queries via SQLAlchemy ORM; SQLite in dev/tests, PostgreSQL in production |
| **PowerShell** | `setup-ai.ps1` (secret entry into `.env`), `share.ps1` (Cloudflare Tunnel) |
| **YAML / Markdown / Dockerfile** | `render.yaml`, deployment docs, container image definition |

### 2.2 Frameworks, Libraries & Tools

| Layer | Technology | Purpose |
|---|---|---|
| Web framework | **Flask 3** (`Flask>=3.0,<4.0`) | App factory, blueprints, routing, Jinja, CLI |
| ORM / DB | **Flask-SQLAlchemy 3.1**, `psycopg[binary] 3.1` | Models, sessions, PostgreSQL driver, SQLite dev DB |
| Auth & sessions | **Flask-Login 0.6**, **Werkzeug** | `UserMixin`, `login_required`, password hashing |
| Forms & CSRF | **Flask-WTF 1.2**, **WTForms**, **email-validator** | Validation, CSRF tokens, file uploads |
| Migrations | **Flask-Migrate 4.0** (Alembic) | Schema migrations |
| Rate limiting | **Flask-Limiter 3.7** | Login/register/forgot/AI chat throttling |
| Email | **Flask-Mail 0.10** | Optional SMTP verification/reset emails |
| Environment | **python-dotenv 1.0** | Loads `.env` locally; secrets stay out of Git |
| Testing | **pytest 8.4**, **pytest-cov**, **freezegun** | 168 automated tests, coverage, deterministic time tests |
| Production server | **Gunicorn** (`requirements-prod.txt`) | WSGI server for Render / Docker / Cloud Run |
| External messaging | **Twilio REST API** (optional) | SMS and WhatsApp; safe preview mode without keys |
| External AI | **Gemini / OpenAI** (optional) | Live chat answers and reminder phrasing; offline engine by default |
| Browser APIs | **Web Speech API** | Tamil speech output (`ta-IN`) and Tamil speech input |
| Hosting | **Vercel** (active), Render, Google Cloud Run, Cloudflare Tunnel | Serverless / PaaS / temporary public link |
| Version control | **Git + GitHub** | `main` branch synced from local workspace |

---

## 3. Features Implemented

### 3.1 Core platform

- Email + password registration/login with strong-password rules, hashed passwords, and "remember me".
- Email verification token flow (single-use SHA-256 tokens) and password reset via email.
- Account suspension/reactivation by admin; suspended users cannot log in and disappear from donor search.
- Blood-group compatibility engine using the standard ABO/Rh red-cell matrix.
- Donor directory with blood-group, city and availability filters, ranking by compatibility/distance/eligibility, and pagination.
- Blood requests with patient details, units, urgency (`normal`, `urgent`, `critical`), hospital, address, needed-by time and contact phone.
- Offer workflow: **offer → accept / decline / withdraw → fulfill**.
- Direct donor requests: choose a compatible donor, send a request, donor replies **"I Will Help"** or declines.
- Contact exchange only after consent: masked phones everywhere else; full numbers revealed only to the two accepted parties.
- 90-day donation cooldown with eligibility calculation, `eligible_from`, `cooldown_days_left`, and automatic `is_available=False` on fulfilment.
- My donations history and per-user dashboard (active requests, offers received/made, matching requests, eligibility, stats).
- In-app notification inbox with unread count badge, safe deep links, read/mark-all-read endpoints.
- Profile editing, availability toggle, password change, and hospital photo uploads (DB-stored bytes).

### 3.2 Communication & AI

- Transactional SMS when: a request is created (confirmation to requester), a direct request arrives (to donor), and a direct request is accepted (donor's phone to requester).
- Admin **AI reminders** to compatible available donors via SMS or WhatsApp; capped at 20 donors per request.
- **Preview mode** when Twilio keys are absent: messages are logged and counted, never sent or charged.
- **Ask BloodLink AI** floating chat widget on every page: 8-rule offline answer engine (including Tamil transliteration), optional Gemini/OpenAI live answers with automatic fallback; never receives or returns private data.
- Tamil voice output and Tamil speech input using browser Web Speech API.

### 3.3 Administrative & UX

- Admin console: stats, user search, verification, suspension (withdraws open offers), request moderation/removal, AI reminders, audit trail.
- Animated `/guide` walkthrough: 7 chapters covering the full post-login flow, video-style **▶ Play** overlay, `00:00 / 00:42` timer, progress bar, Pause/Play, ↺ Replay, dots, chapter list, arrow keys, Space, and reduced-motion support.
- Responsive design (980/760/520 px breakpoints), accessible landmarks/skip link, flash messages, confirmations, countdown labels.
- Security headers + restrictive CSP (`script-src 'self'`, no inline scripts/handlers anywhere).

### 3.4 Test coverage highlights

168 automated tests across 16 modules covering authentication, compatibility, eligibility, search privacy, request lifecycle, offers, direct requests, notifications, admin moderation, profile/photos, security headers/cookies, AI chat, messaging, bootstrap, config, and the guide page.

---

## 4. Project Working Process

### 4.1 End-to-end life cycle

1. **Sign up / Sign in**
   - User registers with name, email, phone, blood group, city, optional DOB/gender/area/pincode and a strong password.
   - If `REQUIRE_EMAIL_VERIFICATION=true`, a 24-hour verification token is emailed; otherwise email is auto-verified for local demo.
   - Flask-Login establishes an `HttpOnly`, `SameSite=Lax` session; `next` redirects are validated against open redirects.

2. **Post a blood request (Requester)**
   - `/requests/new` captures patient name/age, blood group, units (1–10), hospital, address, city, urgency, needed-by future datetime, contact phone, notes and disclaimer acceptance.
   - Request is saved with `status="open"`; an in-app `request_posted` notification is created.
   - `notify_request_created()` sends (or previews) a confirmation SMS to the requester's registered mobile.

3. **Discover and offer help (Donor)**
   - Donors browse `/requests/` filtered by status/group/city/urgency or use the dashboard's `matching_requests_for_donor()`.
   - Eligibility gate: active, `is_donor=True`, age 18–65, available, outside 90-day cooldown, compatible blood group, not the request owner, no prior offer.
   - Donor presses **I can help** → `DonorResponse(status="offered")` + `offer_received` notification to requester.

4. **Accept an offer (Requester)**
   - Requester reviews offers (city + **masked** phone first).
   - `accept_offer()` sets offer `"accepted"` and request `"matched"`, notifies donor, and reveals full contact numbers **to both accepted parties only**.

5. **Alternative path — Direct donor request**
   - Requester opens a compatible donor profile and submits `DirectDonorRequestForm` (blood group, hospital, city, message).
   - `send_direct_request()` blocks self-requests, ineligible/incompatible donors and duplicate pending requests; creates `DonorRequest(status="pending")`, an in-app alert, and a `notify_direct_request()` SMS.
   - Donor opens `/donor-requests/` and clicks **"I Will Help"** or **Decline**.
   - On accept, `respond()` sets `"accepted"`, notifies the requester with the donor's full phone in-app, and sends `notify_direct_request_accepted()` SMS. `can_view_donor_phone()` now permits the requester to see the number.

6. **Fulfil the donation**
   - After donation, requester marks `/requests/<id>/fulfill` with donated date, units and notes.
   - `fulfill_request()` creates a `Donation`, sets response `"donated"`, request `"fulfilled"` and `fulfilled_at`, sets donor `last_donation_date = donated_on`, turns `is_available` off, and notifies the donor. The 90-day cooldown starts automatically.

7. **Other outcomes**
   - `cancel_request()` (owner, open/matched) → `"cancelled"` and withdraws an accepted offer.
   - `refresh_status()` expires overdue open requests.
   - `decline_offer()` / `withdraw_offer()` update statuses and notify without revealing contacts.
   - Admin suspension withdraws all `"offered"` responses from that donor and notifies affected requesters.

8. **Supporting loops**
   - **Notifications**: `/notifications/` inbox + `/api/unread-count` badge; clicking a safe link marks it read and redirects.
   - **Admin reminders**: compatible donors get SMS/WhatsApp with only blood group, city, hospital, needed-by and link — never requester phone or patient name.
   - **AI assistant**: keyless local answers or live Gemini/OpenAI; Tamil voice; `/guide` demonstrates the entire journey.

### 4.2 Request state machine

```text
                 ┌──────────── offer / accept ────────────┐
                 ▼                                        ▼
[open] ───────────────► [matched] ───────────────► [fulfilled]
   │                       │                            (creates Donation,
   │ cancel / expire        │ cancel                      starts 90-day cooldown)
   ▼                       ▼
[cancelled / expired]   [cancelled]

Direct donor request: [pending] ── "I Will Help" ──► [accepted] (phone shared)
                              └── Decline ─────────► [declined] (no phone shared)
```

---

## 5. System Architecture

### 5.1 Layered architecture

```mermaid
flowchart TB
  subgraph Client["Browser / Client"]
    HTML["Jinja-rendered HTML<br/>Templates + macros"]
    CSS["app.css<br/>design system"]
    JS["app.js + guide.js<br/>AI chat, voice, player"]
  end

  subgraph Flask["Flask 3 Application (app/__init__.py)"]
    BP["10 Blueprints<br/>47 URL rules"]
    FORM["11 WTForms<br/>validation + CSRF"]
    SVC["Services<br/>matching, eligibility, requests,<br/>donor_requests, messaging, ai,<br/>notifications, tokens, mailer, audit"]
    CORE["Extensions<br/>SQLAlchemy, Login, CSRF,<br/>Limiter, Mail, Migrate"]
  end

  subgraph Data["Persistence"]
    DB[("SQLAlchemy Models<br/>SQLite dev / PostgreSQL prod")]
    BLOB["HospitalPhoto.data<br/>LargeBinary in DB"]
  end

  subgraph External["Optional External Services"]
    TW["Twilio REST<br/>SMS / WhatsApp"]
    AI["Gemini or OpenAI<br/>live AI chat"]
    SMTP["SMTP<br/>verification / reset mail"]
  end

  HTML --> BP
  JS -->|fetch /ai/chat| BP
  BP --> FORM --> SVC
  BP --> SVC
  SVC --> DB
  SVC --> BLOB
  SVC -.->|if configured| TW
  SVC -.->|if API key| AI
  SVC -.->|if MAIL_SERVER| SMTP
  CORE -.-> BP
```

### 5.2 Runtime request flow

1. Browser sends HTTP request → Flask `after_request` security headers are applied on every response.
2. `LoginManager` loads `User` by id (`int(user_id)`) from SQLAlchemy; suspended users fail `User.is_active`.
3. Blueprint route validates input with WTForms + CSRF and `@login_required` / `@admin_required` / `@limiter.limit`.
4. Business rules live in `app/services/*`, not in templates: compatibility, eligibility, workflow guards, privacy checks, token consumption, notifications, SMS/AI composition.
5. Services mutate SQLAlchemy models and commit; templates render with global context (`unread_notifications`, `BLOOD_GROUPS`, `current_year`, `now`) and custom filters (`dt`, `d`, `timeago`).
6. Errors 403/404/410/429/500 render branded templates; 500 rolls back the DB session.

### 5.3 Deployment topology

| Environment | Entry point | Database | Static assets | Server |
|---|---|---|---|---|
| Local development | `run.py` (`load_dotenv()`) | `instance/bloodlink.db` (SQLite) | `app/static/` | Flask dev server on `127.0.0.1:5000` |
| Vercel (active) | `index.py` (creates schema + admin on cold start) | `DATABASE_URL` / `POSTGRES_URL*` → PostgreSQL; falls back to `/tmp` SQLite | `public/static/` mirror served by Vercel CDN | Vercel Python serverless function |
| Render | `Procfile` / `render.yaml` | PostgreSQL (Neon recommended) | `app/static/` | `gunicorn "run:app"` |
| Google Cloud Run / Docker | `Dockerfile` (`python:3.12-slim`) | PostgreSQL | `app/static/` | `gunicorn` on `$PORT` |
| Quick public demo | `share.ps1` | Local SQLite | `app/static/` | Cloudflare Quick Tunnel → local Flask |

`app/config.py` normalises `postgres://` and `postgresql://` into `postgresql+psycopg://` automatically and resolves DB URL precedence: `DATABASE_URL` → `POSTGRES_URL` → `POSTGRES_PRISMA_URL` → `POSTGRES_URL_NON_POOLING` → local SQLite.

---

## 6. Database Details

All timestamps are **naive UTC** from `app/utils/time.py:utcnow()`. All relationships use `cascade="all, delete-orphan"` from the parent side unless noted.

### 6.1 Entity relationship diagram

```mermaid
erDiagram
  USERS ||--o{ BLOOD_REQUESTS : "requester_id"
  USERS ||--o{ DONOR_RESPONSES : "donor_id"
  USERS ||--o{ DONATIONS : "donor_id"
  USERS ||--o{ DONOR_REQUESTS : "sent (requester_id)"
  USERS ||--o{ DONOR_REQUESTS : "received (donor_id)"
  USERS ||--o{ HOSPITAL_PHOTOS : "user_id"
  USERS ||--o{ NOTIFICATIONS : "user_id"
  USERS ||--o{ AUTH_TOKENS : "user_id"
  USERS ||--o{ AUDIT_LOGS : "actor_id"
  BLOOD_REQUESTS ||--o{ DONOR_RESPONSES : "request_id"
  BLOOD_REQUESTS ||--o{ DONATIONS : "request_id"
  DONATIONS }o--|| USERS : "verified_by"

  USERS {
    int id PK
    string email UK
    string blood_group
    string city
    bool is_donor
    bool is_available
    date last_donation_date
    string role
    string status
  }
  BLOOD_REQUESTS {
    int id PK
    int requester_id FK
    string blood_group
    string urgency
    datetime needed_by
    string status
  }
  DONOR_RESPONSES {
    int id PK
    int request_id FK
    int donor_id FK
    string status
  }
  DONOR_REQUESTS {
    int id PK
    int requester_id FK
    int donor_id FK
    string status
  }
  DONATIONS {
    int id PK
    int donor_id FK
    int request_id FK
    date donated_on
    int units
  }
  HOSPITAL_PHOTOS {
    int id PK
    int user_id FK
    largebinary data
  }
  NOTIFICATIONS {
    int id PK
    int user_id FK
    bool is_read
  }
  AUTH_TOKENS {
    int id PK
    int user_id FK
    string token_hash UK
    string purpose
  }
  AUDIT_LOGS {
    int id PK
    int actor_id FK
    string action
  }
```

### 6.2 Tables in detail (9 models)

#### `users` — `User(UserMixin)`
| Group | Columns |
|---|---|
| Identity | `id` PK, `full_name` String(80) NOT NULL, `email` String(255) UNIQUE NOT NULL indexed, `password_hash` String(255) NOT NULL, `phone` String(20) NOT NULL |
| Blood & location | `blood_group` String(3) NOT NULL, `date_of_birth` Date, `gender` String(10), `city` String(80) NOT NULL, `area` String(120), `pincode` String(10), `latitude` Float, `longitude` Float |
| Donor state | `is_donor` Boolean default True, `is_available` Boolean default True, `last_donation_date` Date |
| Account state | `email_verified` Boolean default False, `role` String(10) default `"user"`, `status` String(12) default `"active"` |
| Timestamps | `created_at`, `updated_at` (`onupdate=utcnow`) |
| Indexes | `idx_users_match (blood_group, city, is_available, status)`, `idx_users_city (city)`, `email` index |
| Relationships | `requests`, `responses`, `donations`, `sent_donor_requests`, `received_donor_requests`, `hospital_photos`, `notifications` |
| Methods / properties | `set_password`, `check_password`, `is_active` (`status=="active"`), `is_admin`, `age`, `masked_phone` (first 2 + `*` + last 2), `initials`, `donation_count`, `eligibility`, `eligible_from`, `cooldown_days_left`, `to_public_dict()` (**no phone/email/address/hash**) |

#### `blood_requests` — `BloodRequest`
| Group | Columns |
|---|---|
| Owner & patient | `id` PK, `requester_id` FK→`users.id` NOT NULL, `patient_name` String(80), `patient_age` Integer |
| Requirement | `blood_group` String(3), `units_needed` Integer default 1, `urgency` String(10) default `"normal"`, `needed_by` DateTime |
| Location & contact | `hospital_name` String(160), `address` String(255), `city` String(80), `pincode` String(10), `latitude`, `longitude`, `contact_phone` String(20), `notes` Text |
| Lifecycle | `status` String(12) default `"open"`, `created_at`, `updated_at`, `fulfilled_at` |
| Indexes | `idx_requests_search (status, blood_group, city, needed_by)`, `idx_requests_owner (requester_id, created_at)` |
| Relationships | `requester`, `responses`, `donations` |
| Properties | `is_open`, `is_active_request` (`open`/`matched`), `accepted_response`, `units_remaining`, `compatible_donor_groups`, `to_public_dict()` |

#### `donor_responses` — `DonorResponse` (offers)
| Columns / constraints |
|---|
| `id` PK, `request_id` FK→`blood_requests.id` NOT NULL, `donor_id` FK→`users.id` NOT NULL, `status` String(12) default `"offered"`, `message` Text, `created_at`, `updated_at` |
| **UniqueConstraint** `uq_response_request_donor (request_id, donor_id)` — one offer per donor per request |
| Indexes: `idx_responses_request (request_id, status)`, `idx_responses_donor (donor_id, created_at)` |
| Statuses: `offered`, `accepted`, `declined`, `withdrawn`, `donated`; property `is_active_offer` |

#### `donor_requests` — `DonorRequest` (direct ask)
| Columns / constraints |
|---|
| `id` PK, `requester_id` FK→`users.id`, `donor_id` FK→`users.id`, `blood_group` String(3), `hospital_name` String(160), `city` String(80), `message` Text, `status` String(10) default `"pending"`, `created_at`, `updated_at`, `responded_at` |
| Indexes: `idx_donor_requests_donor (donor_id, status)`, `idx_donor_requests_requester (requester_id, created_at)` |
| Property `is_pending`; statuses: `pending`, `accepted`, `declined` |

#### `donations` — `Donation`
| Columns / constraints |
|---|
| `id` PK, `donor_id` FK→`users.id`, `request_id` FK→`blood_requests.id` (nullable), `hospital_name` String(160), `donated_on` Date, `units` Integer default 1, `notes` Text, `verified_by` FK→`users.id` (nullable), `created_at` |
| Index: `idx_donations_donor (donor_id, donated_on)` |
| Fulfilment writes `last_donation_date` and `is_available=False` on the donor; drives the 90-day cooldown. |

#### `hospital_photos` — `HospitalPhoto`
| Columns / constraints |
|---|
| `id` PK, `user_id` FK→`users.id`, `filename` String(64), `content_type` String(40), `data` **LargeBinary** NOT NULL, `caption` String(120), `created_at` |
| Why `LargeBinary`? Vercel serverless filesystems are ephemeral/read-only; storing image bytes in the DB makes uploads portable across invocations and deploys. |
| Upload rules: jpg/jpeg/png/webp/gif, ≤ 2 MiB total request and ≤ `MAX_PHOTO_BYTES`, magic-byte check, UUID filename, `Cache-Control: private, max-age=3600`, owner-only delete. |

#### `notifications` — `Notification`
`id` PK, `user_id` FK→`users.id`, `type` String(40), `title` String(120), `body` Text, `link` String(255), `is_read` Boolean default False, `created_at`. Index `idx_notifications_user (user_id, is_read, created_at)`.

#### `auth_tokens` — `AuthToken`
`id` PK, `user_id` FK→`users.id`, `token_hash` String(64) UNIQUE (SHA-256 of raw `secrets.token_urlsafe(32)`), `purpose` String(20) (`verify_email` / `reset_password`), `expires_at` DateTime, `used_at` DateTime, `created_at`. Property `is_valid` enforces single use and expiry (verify 24h, reset 60 min).

#### `audit_logs` — `AuditLog`
`id` PK, `actor_id` FK→`users.id` (nullable), `action` String(80), `target` String(120), `meta` Text, `created_at`. Written by admin suspend/reactivate/verify/remove/reminder actions.

### 6.3 Constants (`app/constants.py`)
- `BLOOD_GROUPS`: `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`
- `URGENCY_LEVELS`: `normal`, `urgent`, `critical`
- `REQUEST_STATUSES`: `open`, `matched`, `fulfilled`, `cancelled`, `expired`
- `RESPONSE_STATUSES`: `offered`, `accepted`, `declined`, `withdrawn`, `donated`
- `GENDERS`: `male`, `female`, `other` (+ empty "Prefer not to say")
- `PER_PAGE`: 20

---

## 7. Frontend

### 7.1 Template structure (33 Jinja files)

```text
app/templates/
├── base.html                    # HTML shell, nav, flashes, footer, AI widget, app.js
├── macros/
│   ├── forms.html               # field(), check(), empty_state(), urgency_badge(), status_badge()
│   └── donors.html              # donor_photo() deterministic SVG portrait
├── partials/
│   ├── ai_chat.html             # floating AI chat + voice controls
│   └── hero_art.html            # illustrated hero SVG
├── main/                        # index.html, dashboard.html, guide.html, my_donations.html
├── auth/                        # login.html, register.html, forgot.html, reset.html
├── donors/                      # index.html, show.html
├── donor_requests/index.html    # incoming/outgoing direct requests + "I Will Help"
├── requests/                    # index.html, form.html, detail.html
├── notifications/index.html
├── profile/index.html           # profile, availability, password, hospital photos
├── admin/                       # index.html, users.html, requests.html, reminders.html
└── errors/                      # 403.html, 404.html, 410.html, 429.html, 500.html
```

`base.html` provides a skip link, `<meta name="csrf-token">`, data-URI SVG favicon, role-aware navigation, unread notification badge, flash stack with close buttons, medical disclaimer footer, AI chat include, `app.js` defer, and a `{% block scripts %}` hook used by `guide.js`.

### 7.2 Styling (`app/static/css/app.css`, ~1,455 lines)
- CSS custom properties for brand red/coral/teal/plum/gold and slate palette, radii and shadows.
- Responsive grid/flex layouts with breakpoints at **980 px**, **760 px**, **520 px**.
- Components: hero, stats, buttons, badges, filters, donor cards/portraits, request cards/detail, tables, forms, pager, empty states, callouts, flash stack, AI chat widget, and the `/guide` player + mini UI mockups.
- `@media (prefers-reduced-motion: reduce)` disables decorative animations and transitions.
- Exact byte-for-byte mirror in `public/static/css/app.css` for Vercel CDN.

### 7.3 JavaScript

| File | Responsibilities |
|---|---|
| `app/static/js/app.js` (244 lines) | `initAiChat()` — panel toggle, suggestion chips, POST `/ai/chat` with `X-CSRFToken`, typing indicator, mode badge (`AI assistant online` / `Offline helper online`), Tamil `speechSynthesis` (`ta-IN`), Tamil `SpeechRecognition` auto-submit, hides mic when unsupported. Also mobile nav toggle, flash dismissal (manual + 7s auto for success/info), `data-confirm` dialogs, password show/hide, `data-auto-submit`, `data-needed-by` countdowns. |
| `app/static/js/guide.js` (154 lines) | Video-style `/guide` player: `STEP_MS=6000`, 7 scenes = 42 s; big ▶ Play overlay, `guideTime`, `guideCounter`, progress bar, Pause/Play, Prev/Next, ↺ Replay, dots + chapter jumps, `visibilitychange`, ArrowLeft/ArrowRight/Space. |
| `app/static/img/donors/donor-1..6.svg` | Six illustrated donor portraits selected by `id % 6 + 1`. |

**CSP compliance:** `Content-Security-Policy` sets `script-src 'self'`, so there are **no inline `<script>` blocks or `onclick=` handlers** anywhere. All JS is external and mirrored in `public/static/`.

---

## 8. Backend

### 8.1 App factory (`app/__init__.py`)
- `create_app(config_name=None)` chooses `FLASK_ENV` (`development` / `testing` / `production`).
- Creates `app.instance_path` safely (ignores read-only environment errors).
- Initialises `db`, `login_manager`, `csrf`, `limiter`, `mail`, `migrate`.
- Registers **10 blueprints**, template filters (`dt`, `d`, `timeago`), `inject_globals()` context processor, error handlers, `after_request` security headers, and CLI commands `init-db` and `create-admin`.

### 8.2 Configuration classes (`app/config.py`)
| Config | Notable settings |
|---|---|
| `Config` | `SECRET_KEY`, SQLAlchemy `pool_pre_ping`, `DONATION_COOLDOWN_DAYS=90`, `PER_PAGE=20`, `REQUIRE_EMAIL_VERIFICATION=False`, `MAX_CONTENT_LENGTH=2 MiB`, `MAX_PHOTO_BYTES=2 MiB`, `RATELIMIT_ENABLED=True` with `memory://`, `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE="Lax"`, `WTF_CSRF_ENABLED=True`, `WTF_CSRF_TIME_LIMIT=None`, `MAIL_SUPPRESS_SEND=True`, `AI_PROVIDER="gemini"`, `REMINDER_BATCH_LIMIT=20` |
| `DevelopmentConfig` | `DEBUG=True` |
| `TestingConfig` | `sqlite://` in-memory, CSRF and rate limiting disabled, no real mail, `REQUIRE_EMAIL_VERIFICATION=False` |
| `ProductionConfig` | `DEBUG=False`, `SESSION_COOKIE_SECURE=True`, `PREFERRED_URL_SCHEME="https"` |

### 8.3 Complete route inventory — 47 URL rules across 10 blueprints

Auth decorators: `@login_required`, `@admin_required` (403 for non-admin), `@limiter.limit(...)`.

| Blueprint | Method | Path | Description |
|---|---|---|---|
| `main` (`/`) | GET | `/` | Landing page with live stats + 3 urgent open requests |
| | GET | `/guide` | 7-chapter animated walkthrough (public) |
| | GET | `/dashboard` | Personal requests, offers, matches, eligibility, donations, stats |
| | GET | `/my-donations` | Donation history |
| | GET | `/api/stats` | JSON platform stats |
| `auth` (`/auth`) | GET/POST | `/register` | Sign up (20/hour POST limit) |
| | GET/POST | `/login` | Sign in (10/minute POST limit) |
| | POST | `/logout` | Sign out |
| | GET | `/verify/<token>` | Consume email-verification token |
| | GET/POST | `/forgot` | Request password reset (5/15 min POST limit) |
| | GET/POST | `/reset/<token>` | Set new password with single-use token |
| `donors` (`/donors`) | GET | `/` | Filtered, ranked donor directory |
| | GET | `/<int:donor_id>` | Donor profile + direct request form |
| | GET | `/api/search` | Safe JSON donor search (no phone/email) |
| `requests` (`/requests`) | GET | `/` | Browse/filter requests |
| | GET/POST | `/new` | Post a request + confirmation SMS |
| | GET | `/<int:request_id>` | Detail, offers, matching donors, fulfil form |
| | GET/POST | `/<int:request_id>/edit` | Edit open request (owner only) |
| | POST | `/<int:request_id>/cancel` | Cancel request (owner only) |
| | POST | `/<int:request_id>/fulfill` | Record donation + start cooldown (owner only) |
| `offers` (`/`) | POST | `/requests/<int:request_id>/offer` | Send offer ("I can help") |
| | POST | `/offers/<int:offer_id>/accept` | Accept offer → reveal contacts |
| | POST | `/offers/<int:offer_id>/decline` | Decline offer |
| | POST | `/offers/<int:offer_id>/withdraw` | Withdraw offer |
| `donor_requests` (`/donor-requests`) | GET | `/` | Incoming/outgoing direct requests |
| | POST | `/to/<int:donor_id>` | Send direct donor request + SMS |
| | POST | `/<int:request_id>/accept` | Donor replies "I Will Help" + share phone |
| | POST | `/<int:request_id>/decline` | Donor declines |
| `notifications` (`/notifications`) | GET | `/` | Inbox (paginated) |
| | POST | `/<int:notification_id>/read` | Mark read + safe redirect |
| | POST | `/read-all` | Mark all read |
| | GET | `/api/unread-count` | JSON unread count |
| `profile` (`/profile`) | GET/POST | `/` | Edit profile + photo upload form |
| | POST | `/availability` | Toggle `is_available` |
| | POST | `/photos` | Upload hospital photo to DB |
| | GET | `/photos/<int:photo_id>` | Serve photo bytes |
| | POST | `/photos/<int:photo_id>/delete` | Delete own photo |
| | POST | `/password` | Change password |
| `admin` (`/admin`, all `@admin_required`) | GET | `/` | Stats, recent activity, audit logs |
| | GET | `/users` | Search/paginate users |
| | POST | `/users/<int:user_id>/suspend` | Toggle suspend/active + withdraw offers |
| | POST | `/users/<int:user_id>/verify` | Mark email verified |
| | GET | `/requests` | Filter all requests |
| | POST | `/requests/<int:request_id>/remove` | Cancel open/matched request |
| | GET | `/reminders` | Active requests for AI reminders |
| | POST | `/reminders/<int:request_id>/send` | Broadcast SMS/WhatsApp reminders |
| `ai` (`/`) | POST | `/ai/chat` | Public AI chat (20/minute by IP, ≤500 chars) |

> Note: messaging is implemented as `app/services/messaging.py`, not as a separate blueprint.

### 8.4 Service layer (`app/services/`)

| Module | Key responsibilities |
|---|---|
| `matching.py` | ABO/Rh `COMPATIBILITY` matrix, `compatible_donor_groups`, `donor_can_donate_to`, `compatible_recipient_groups`, `haversine_km`, `_score`, `find_matching_donors`, `matching_requests_for_donor`. Scoring: exact group +40 / compatible +25, proximity up to +30 (or same-city +12), availability +20, verified +10, first-time donor +5, experience +min(10, 2×donations). Broadens city search if <3 local matches. |
| `eligibility.py` | Ordered reason codes: `unknown`, `suspended`, `not_donor`, `unverified`, `age` (18–65), `unavailable`, `cooldown` (90 days), `available`. |
| `requests.py` | `WorkflowError`, `refresh_status`, `can_edit`, `send_offer`, `accept_offer`, `decline_offer`, `withdraw_offer`, `fulfill_request`, `cancel_request`, `donor_contact_for`, `requester_contact_for`. |
| `donor_requests.py` | `can_view_donor_phone`, `send_direct_request`, `respond` ("I Will Help" workflow). |
| `notifications.py` | `notify()` creates in-app notifications with optional `link`. |
| `tokens.py` | SHA-256 hashed, single-use, purpose-scoped, expiring `AuthToken` helpers. |
| `mailer.py` | Optional SMTP; logs `[mail disabled]` when `MAIL_SERVER` is unset. |
| `ai.py` | 8-rule keyless local answer engine (incl. Tamil transliteration), optional Gemini (`gemini-2.0-flash`) / OpenAI (`gpt-4o-mini`) via stdlib `urllib` with 8 s timeout + fallback, `compose_reminder()`. |
| `messaging.py` | Twilio REST sender, phone normalisation (`+91` for 10-digit), `reminder_text`, `request_created_text`, `direct_request_text`, `direct_request_accepted_text`, `broadcast_reminder` (eligible+available compatible donors, capped at 20), **preview mode** when unconfigured. |
| `audit.py` | `log_action()` for admin audit trail. |

### 8.5 Forms (`app/forms.py` — 11 classes)
`RegisterForm`, `LoginForm`, `ForgotForm`, `ResetForm`, `ProfileForm`, `PasswordForm`, `RequestForm`, `OfferForm`, `FulfillForm`, `DirectDonorRequestForm`, `HospitalPhotoForm`.
Validation includes phone regex `^[0-9+\-\s()]{7,20}$`, pincode `^[0-9]{4,10}$`, strong password (≥8 chars, letter + digit), future `needed_by`, non-future DOB/last donation, disclaimer checkbox, and image extension allowlist.

### 8.6 Security controls
- **Passwords:** Werkzeug hashing; never stored in plain text.
- **CSRF:** `CSRFProtect` on all state-changing forms; JS sends `X-CSRFToken` from meta tag.
- **Rate limits:** register 20/hour, login 10/min, forgot 5/15 min, AI chat 20/min (per IP).
- **Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, restrictive CSP, `frame-ancestors 'none'`.
- **Cookies:** `HttpOnly`, `SameSite=Lax`, `SESSION_COOKIE_SECURE=True` in production; remember cookie `HttpOnly`.
- **XSS / redirects:** Jinja auto-escaping; `is_safe_url()` on `next` and notification links.
- **Privacy:** masked phones, `to_public_dict()` whitelists, `can_view_donor_phone()` / `donor_contact_for()` / `requester_contact_for()` guards, AI system prompt forbids private data, reminders contain only public facts.
- **Upload safety:** 2 MiB limit, extension allowlist, magic-byte check, UUID filename, DB bytes, private cache header, owner-only delete.
- **Admin:** `@admin_required`, no role field in profile form (role-injection resistant), `AuditLog`.

---

## 9. Modules & Project Structure

```text
.
├── app/
│   ├── __init__.py             # create_app, filters, context, errors, headers, CLI
│   ├── config.py               # Development / Testing / Production + DB URL normalisation
│   ├── constants.py            # Blood groups, urgencies, statuses
│   ├── extensions.py           # db, login_manager, csrf, limiter, mail, migrate
│   ├── bootstrap.py            # Admin creation/promotion from env or demo fallback
│   ├── forms.py                # 11 WTForms classes
│   ├── utils/                  # decorators.py, time.py, urls.py
│   ├── models/                 # 9 SQLAlchemy models
│   ├── services/               # 10 business-logic modules
│   ├── blueprints/             # 10 route modules (47 URL rules)
│   ├── templates/              # 33 Jinja templates + macros + partials
│   └── static/                 # app.css, app.js, guide.js, 6 donor SVGs
├── public/static/              # Byte-for-byte mirror for Vercel CDN
├── tests/                      # 16 test modules + conftest.py (168 tests)
├── instance/                   # Local SQLite DB (gitignored)
├── run.py                      # Local development entry point
├── index.py                    # Vercel serverless entry point
├── seed.py                     # Demo data seeder (--reset)
├── setup-ai.ps1                # Prompt for AI/Twilio keys into gitignored .env
├── share.ps1                   # Cloudflare Quick Tunnel helper
├── requirements.txt            # Core dependencies
├── requirements-prod.txt       # + gunicorn for Linux hosts
├── Dockerfile / .dockerignore  # Cloud Run / Docker deployment
├── render.yaml / Procfile      # Render / Heroku-style deployment
├── .env.example / .gitignore / .vercelignore
├── README.md                   # Quick start, features, routes, config
├── DEPLOYMENT.md               # Hosting walkthroughs
├── PROJECT_PLAN.md             # Detailed original architecture/plan
├── ADMIN_LOGIN.md              # Admin access notes
└── PROJECT_DOCUMENTATION.md    # This document
```

---

## 10. Testing & Quality Assurance

```powershell
# Full suite
.\.venv\Scripts\python.exe -m pytest -q

# With coverage
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
```

`tests/conftest.py` builds `create_app("testing")` with an in-memory `sqlite://` database, so the local `instance/bloodlink.db` is never touched. CSRF and rate limiting are disabled only in testing; `freezegun` freezes time for cooldown/expiry checks.

| Test module | Tests | Focus |
|---|---:|---|
| `test_admin.py` | 13 | Access control, suspension, verification, removal, audit logs |
| `test_ai_assistant.py` | 8 | Widget, local/Tamil/emergency answers, validation, privacy, fallback |
| `test_auth.py` | 18 | Register/login/logout, suspension, tokens, safe redirects, rate limits |
| `test_bootstrap.py` | 6 | Env admin creation/promotion, idempotency, default admin |
| `test_config.py` | 7 | DB URL precedence and psycopg rewriting |
| `test_donors_search.py` | 8 | Filters, pagination, privacy, SQL-injection safety |
| `test_donor_requests.py` | 13 | Direct requests, "I Will Help", contact sharing, SMS previews |
| `test_eligibility.py` | 7 | 90-day cooldown, age, availability, requester handling |
| `test_guide.py` | 6 | Public guide, 7 chapters, no inline handlers, player script, links, play overlay |
| `test_matching.py` | 8 | Compatibility matrix and donor ranking |
| `test_messaging.py` | 12 | SMS/WhatsApp preview, private-data-free bodies, donor batching, audit |
| `test_notifications.py` | 9 | Inbox isolation, read/unread, unread-count API |
| `test_offers_privacy.py` | 10 | Offer lifecycle and contact-reveal rules |
| `test_profile.py` | 15 | Profile updates, validation, password, hospital photo uploads |
| `test_requests.py` | 14 | Create/edit/cancel/expire/fulfil, XSS escaping |
| `test_security.py` | 14 | Headers, cookies, masking, role-escalation resistance |
| **Total** | **168** | **All passing locally** |

---

## 11. Configuration & Deployment

### 11.1 Environment variables

| Variable | Default / example | Purpose |
|---|---|---|
| `FLASK_ENV` | `development` | Selects config class (`production` on Vercel) |
| `SECRET_KEY` | long random string | Session signing — **must change in production** |
| `DATABASE_URL` | `sqlite:///instance/bloodlink.db` | SQLAlchemy connection; `postgres://` rewritten to `postgresql+psycopg://` |
| `POSTGRES_URL`, `POSTGRES_PRISMA_URL`, `POSTGRES_URL_NON_POOLING` | Vercel/Neon auto | Fallback DB URLs when `DATABASE_URL` is absent |
| `DONATION_COOLDOWN_DAYS` | `90` | Days before a donor can donate again |
| `PER_PAGE` | `20` | Pagination size |
| `REQUIRE_EMAIL_VERIFICATION` | `false` | Gate offers behind verified email |
| `SESSION_COOKIE_SECURE` | `false` (true in prod) | HTTPS-only cookies |
| `RATELIMIT_STORAGE_URI` | `memory://` | Use Redis for multi-instance deployments |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER`, `MAIL_SUPPRESS_SEND` | unset / 587 / true | Optional SMTP verification/reset emails |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | demo fallback on Vercel | Admin bootstrap on cold start |
| `AI_PROVIDER`, `AI_API_KEY`, `AI_MODEL` | `gemini`, None, None | Optional live AI chat |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, `TWILIO_WHATSAPP_NUMBER` | None | Optional real SMS/WhatsApp; preview mode otherwise |
| `REMINDER_BATCH_LIMIT` | `20` | Max donors per reminder broadcast |

> Never commit `.env` or share secret keys in chat. Use `.\setup-ai.ps1` locally and Vercel/Render environment variable dashboards in production.

### 11.2 Local quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python seed.py --reset
python run.py
```

Open `http://127.0.0.1:5000`. Without demo data: `flask --app run:app init-db` and `flask --app run:app create-admin`.

### 11.3 Deployment notes

- **Vercel:** import repo, install `requirements.txt`, set `SECRET_KEY`, `FLASK_ENV=production`, `DATABASE_URL` (PostgreSQL strongly recommended), `ADMIN_EMAIL`, `ADMIN_PASSWORD`, optional AI/Twilio keys. `index.py` creates tables idempotently and bootstraps the admin on cold start. Static files come from `public/static/`.
- **Render / Cloud Run / Docker:** `requirements-prod.txt` adds Gunicorn; start command runs `flask --app run:app init-db` before serving. PostgreSQL is required because containers have no persistent disk.
- **Cloudflare Tunnel:** `.\share.ps1` exposes the local Flask server at a temporary `trycloudflare.com` URL while the PC stays on.
- Do **not** run `seed.py` on a public deployment. Replace default admin credentials before sharing the site.

---

## 12. Future Enhancements

| Area | Suggested improvement |
|---|---|
| Real messaging | Upgrade Twilio account, complete India DLT entity/sender/template registration, and configure E.164 sender numbers for reliable custom SMS delivery. |
| Data persistence | Enforce managed PostgreSQL on all public deployments; add `Flask-Migrate` revision workflow instead of relying only on `db.create_all()`. |
| Scale & reliability | Replace `memory://` rate-limit storage with Redis; move Twilio/email sends into a background queue (Celery/RQ) so web requests never block on external APIs. |
| Verification | Enable `REQUIRE_EMAIL_VERIFICATION=true` with real SMTP; add phone OTP verification and optional government ID / hospital verification for donors. |
| Matching quality | Use geocoding + map-based radius search, blood-component requests (platelets, plasma, RBC), and inventory-aware hospital/blood-bank partnerships. |
| Language & accessibility | Full Tamil UI translation (currently Tamil is used in AI voice/answers), screen-reader audit, and offline/PWA support for low-connectivity areas. |
| Notifications | Push notifications (PWA/WebPush), WhatsApp opt-in management, and quiet-hours/digest preferences. |
| Admin & analytics | Donation trend dashboards, request fulfilment-time metrics, geo heatmaps of unmet demand, and exportable audit reports. |
| Trust & safety | Report/block workflow, rate-limited contact-reveal abuse detection, consent audit trail for every phone reveal, and GDPR-style data export/deletion. |
| Mobile | Native Android/iOS wrapper or responsive PWA with one-tap emergency request and offline cached donor info. |

---

## 13. Medical & Legal Disclaimer

BloodLink is a **matching service**, not a hospital, blood bank, or medical authority. It does not test, store, transport, or sell blood. Eligibility information is informational only; the hospital or licensed blood bank performs final screening and cross-matching. In an emergency, contact the nearest hospital or ambulance immediately. Never pay anyone for blood.

---

## 14. Related Documents

- [`README.md`](README.md) — quick start, highlights, routes, configuration
- [`DEPLOYMENT.md`](DEPLOYMENT.md) — Cloudflare Tunnel, Render, Cloud Run and Vercel guides
- [`PROJECT_PLAN.md`](PROJECT_PLAN.md) — detailed original architecture, schema and test plan
- [`ADMIN_LOGIN.md`](ADMIN_LOGIN.md) — administrator access notes
