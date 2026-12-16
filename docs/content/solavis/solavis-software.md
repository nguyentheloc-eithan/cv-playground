Solavis

Engineering · software and firmware

# Software design specification

Architecture, firmware, device API, data model, recognition, entitlement, tests, and the plan for the Platform product that sells the software without our camera.

- Document ID · SOL-SW-001
- Version · 0.1 draft
- Date · 23 Nov 2026
- Status · For review
- Audience · Software, firmware, QA
- Confidentiality · Internal

## 1. Scope and product lines

This document is the software design for Solavis. It turns the requirements in SOL-SRS-001 into components, interfaces, data and tests. It is written for the software and firmware team.

### Product 1: Solavis Camera (MVP)

Our camera plus subscription. Firmware, cloud, customer app and admin console. Built first.

### Product 2: Solavis Platform (later)

Our software sold alone. Customers connect cameras they already own through an on-site agent. Same cloud, same apps.

### The rule for the whole team

Build the MVP so that **a Solavis camera is just one kind of source**. Anything that sends face crops to the device API is a source. Do not put camera-specific assumptions into the cloud, the data model or the recognition code. Section 12 lists what to do now and what to build later.

## 2. Architecture

```mermaid
flowchart LR
  subgraph Sources
    CAM[Solavis camera firmware]
    AGT[Edge agent for third-party cameras, later]
  end
  CAM -->|device API v1| GW[API gateway]
  AGT -->|device API v1| GW
  GW --> ENT[Entitlement and auth]
  ENT --> Q[Job queue in Postgres]
  Q --> REC[Recognition worker]
  Q --> TMP[Tamper and health evaluator]
  REC --> DB[(Postgres + pgvector)]
  REC --> OBJ[(Object storage)]
  TMP --> DB
  REC --> NOT[Notifier]
  TMP --> NOT
  NOT --> TG[Telegram]
  NOT --> PUSH[Web push]
  APP[Customer web app] <--> GW
  ADM[Admin console] <--> GW
```

### 2.1 Technology

| Layer | Choice | Notes |
|---|---|---|
| Firmware | C++ on ESP32 (Arduino or ESP-IDF), PlatformIO | Choose ESP-IDF if low-power control needs it |
| API | Python, FastAPI | Same language as the existing repository |
| Recognition | Python library `solavis_core` | Taken from `faces.py` and `recognize.py`. No web code inside. |
| Database | Postgres with pgvector | Row-level security, queue with `SKIP LOCKED` |
| Storage | S3-compatible (R2, B2) | Presigned links only |
| Customer app | Installable web app (TypeScript, a small framework) | Vietnamese and English strings from day one |
| Admin console | Web app with the same API | Two-factor sign-in |
| Deployment | Docker Compose on one VPS, Caddy for HTTPS | Move to several servers when needed |
| CI | GitHub Actions: lint, tests, build, firmware build | Signed firmware built only on tagged releases |

### 2.2 Repository layout (proposed)

```
solavis/
  core/        solavis_core: face detect, embed, match, view-compare (no web code)
  api/         FastAPI: device, customer, admin routes; entitlement; jobs
  worker/      recognition, tamper evaluator, notifier, retention jobs
  firmware/    ESP32 camera firmware (PlatformIO)
  app/         customer web app
  admin/       admin console
  agent/       edge agent (Platform product, later)
  tools/       provisioning script, label printing, test jigs
  docs/        SRS, hardware spec, this document
  deploy/      docker-compose, Caddy, backup scripts
```

## 3. Source abstraction

This is the most important design decision for the two product lines. Every camera is a row in `sources`. The API and the recognition worker work with sources and never with camera models.

| Source type | Product | Produces crops by | Capabilities |
|---|---|---|---|
| `solavis_cam` | Camera | Firmware on the camera | pir, imu, compass, reed, night_light, ota, solar, lte |
| `agent_rtsp` | Platform | Agent reads an RTSP stream | stream_status, view_check |
| `agent_onvif` | Platform | Agent finds the camera by ONVIF and reads its stream and events | stream_status, view_check, onvif_motion |
| `upload` | Both | Manual image upload, for tests and tools | none |

- **One input contract.** A crop with `source_id`, time, optional quality hints and optional extra frames. The worker does not know where it came from.
- **Capabilities drive the UI and the rules.** The tamper screen appears only if the source has `imu` or `reed`. The heartbeat fields differ by type, but the table is the same.
- **Entitlements count sources.** A plan limits the number and the allowed types. Usage is metered per source, which later becomes per-channel billing.
- **Agents are devices too.** An agent holds a key and talks to the same device API. Each third-party camera it manages appears as a source under that agent.

## 4. Firmware design

### 4.1 Security states

```mermaid
stateDiagram-v2
  [*] --> Unclaimed
  Unclaimed --> Mounting: claimed
  Mounting --> Armed: arm command
  Armed --> Service: service window
  Service --> Armed: window ends
  Armed --> Locked: tamper
  Locked --> Mounting: unlock command
  Armed --> Revoked: stolen
  Locked --> Revoked: stolen
```

The state lives in flash and on the server. The server is the authority. If they differ at check-in, the server wins, except that a camera that locked itself reports it and stays locked until the server says otherwise.

### 4.2 One wake-up

```mermaid
flowchart TD
  W[Wake] --> R{Reason}
  R -->|PIR| CAP[Capture 3 to 5 frames]
  R -->|Accelerometer or reed| TAM[Tamper check]
  R -->|Timer| CHK[Check-in]
  CAP --> DET{Face found?}
  DET -->|No| SLP[Sleep]
  DET -->|Yes| NET[Connect: Wi-Fi, then 4G]
  NET --> UP[Upload crops and event]
  UP --> SLP
  TAM --> SNAP[Take photo and send tamper alert]
  SNAP --> LCK[Lock and sleep]
  CHK --> NET2[Connect]
  NET2 --> CFG[Send heartbeat, get config and commands]
  CFG --> SLP
```

### 4.3 Modules

| Module | Job |
|---|---|
| `power` | Deep sleep, wake reasons, battery reading, low-battery rules, modem power switch |
| `capture` | Camera set-up, take frames, pick sharpest, brightness check, light control |
| `detect` | Face detection on the board. Benchmark first. If too slow, send the best frame and let the server find the face. |
| `net` | Wi-Fi then 4G, timeouts, clock sync, TLS |
| `api` | Config, upload link, events, heartbeat, commands, firmware check |
| `queue` | Up to 20 events in flash with the oldest dropped first |
| `tamper` | Sensor reading, thresholds, debounce, lock and unlock, baseline storage |
| `ota` | Download, verify signature, switch slot, confirm or roll back |
| `setup` | Hotspot and local page for Wi-Fi, claim info |
| `store` | Settings, key and lock flag in protected storage |

### 4.4 Tamper engine

| Layer | Trigger | Default | Result |
|---|---|---|---|
| Moved | Accelerometer motion for 2 s or more, or tilt change from baseline | 2 s, 8° | Tamper: moved |
| Turned | Heading change from baseline | 15° | Tamper: turned |
| Removed | Reed switch opens while armed | Immediate | Tamper: removed |
| Reset or hotspot | Reset button or hotspot start while armed | Immediate | Tamper: reset |
| View changed | Server compares a small frame with the baseline | Score set from pilot data | Tamper: view changed or covered |
| Relocated | Baseline Wi-Fi not seen, or position moved over 50 m | 3 failed scans | Tamper: relocated |
| Gone quiet | Server misses two check-ins | 2 × interval | Alert: offline while armed |
| Knock | Short shock below the moved level | 3 in 10 minutes | Warning only |

- **On tamper:** take a photo, send the alert on the best link, retry until delivered or the battery is low, then set the lock flag, drop the customer's Wi-Fi and the data session, and sleep.
- **Lock flag** is written to protected storage before the alert is sent, so a power cut cannot lose it. A reboot reads it and goes straight back to sleep.
- **Unlock** comes only as a signed command from the server after the owner's step-up check. The camera never unlocks itself.
- **Arming** stores the baseline: gravity vector, heading, Wi-Fi fingerprint, and a reference frame sent to the server.
- **Service window** arrives as a command with an end time. The camera ignores tamper until then and returns to armed on its own.

### 4.5 Flash layout (16 MB, example)

| Partition | Size | Use |
|---|---|---|
| bootloader and partition table | 64 KB | Fixed |
| nvs | 32 KB | Settings, device ID, key, lock flag, baseline |
| otadata | 8 KB | Active slot |
| app0 and app1 | 2 × 4 MB | Two firmware slots for safe update |
| storage | ≈ 7 MB | Offline event queue (small file system) |

### 4.6 Rules

- Never log the device key. Never send it except as the bearer token.
- Time out every network step. A camera that hangs must reset itself with a watchdog and report the reset reason.
- Settings come from the server config. No threshold is hard-coded in a way that needs a new firmware to change.
- Firmware images are signed. The camera accepts a new image only if the signature is valid and the version is newer.

## 5. Device and customer API

### 5.1 Device authentication

- Header `Authorization: Bearer <device token>`. The server stores only a hash. All calls use TLS.
- Each request carries `X-Time` (UTC seconds) and `X-Nonce`. The server rejects stale times and repeated nonces.
- Writes carry an `Idempotency-Key` so a retry after a lost reply does not make a duplicate event.
- Rate limit per device. Return 429 with a `Retry-After`.

### 5.2 Device endpoints

| Endpoint | Purpose |
|---|---|
| `GET /v1/device/config` | Plan state, security state, thresholds, cooldown, check-in interval, pending commands |
| `POST /v1/device/heartbeat` | Battery, temperature, signal, firmware, reset reason, queue depth, tamper sensor summary |
| `POST /v1/device/upload-url` | Short-lived, single-use upload link for a crop, a view frame or a tamper photo |
| `POST /v1/device/events` | Report an event with the keys of uploaded crops |
| `POST /v1/device/tamper` | Report tamper (type, time, sensor data, photo key). Allowed while locked. |
| `POST /v1/device/arm` | Send the baseline when the owner presses Arm |
| `POST /v1/device/ack` | Confirm that a command was applied |
| `GET /v1/device/firmware` | Signed firmware, when one is due |

### 5.3 Examples

```
GET /v1/device/config  →  200
{
  "plan_state": "active",
  "security_state": "armed",
  "checkin_seconds": 900,
  "cooldown_seconds": 30,
  "wifi_timeout_seconds": 5,
  "lte_allowed": true,
  "tamper": {"tilt_deg": 8, "motion_seconds": 2, "heading_deg": 15, "knocks": 3},
  "commands": [{"id": "c_81", "type": "service_window", "until": "2026-12-01T09:30:00Z"}],
  "firmware": {"target": "1.2.0"}
}

POST /v1/device/events  (Idempotency-Key: e_4f21)
{
  "taken_at": "2026-12-01T09:12:44Z",
  "crops": ["t/…/d/…/2026/12/01/091244_a.jpg", "…_b.jpg"],
  "link": "wifi",
  "light_on": false
}
→ 202 {"event_id": "ev_9ac0"}

POST /v1/device/tamper
{
  "type": "moved",
  "at": "2026-12-01T09:14:02Z",
  "detail": {"tilt_deg": 22.4, "motion_seconds": 3.1},
  "photo": "t/…/tamper_091402.jpg",
  "battery_v": 3.92
}
→ 200 {"state": "locked"}
```

### 5.4 Errors

| Code | Meaning | Camera action |
|---|---|---|
| 401 | Unknown or revoked key | Stop uploads, sleep 24 h, keep the local queue |
| 402 | Plan suspended or over a limit | Upload nothing, sleep 6 h, keep sending heartbeats |
| 403 `tamper_locked` | Camera is locked | Stay locked, allow only tamper and unlock checks |
| 409 | Duplicate idempotency key | Treat as success |
| 422 | Bad request | Drop the item, report in heartbeat |
| 429 | Rate limited | Wait for `Retry-After` |
| 5xx | Server problem | Retry with back-off, keep the queue |

### 5.5 Customer and admin endpoints

| Endpoint | Purpose |
|---|---|
| `POST /v1/auth/otp`, `POST /v1/auth/verify` | One-time code sign-in. Step-up check for unlock. |
| `POST /v1/sources/claim` | Bind a source to the account with its claim code |
| `POST /v1/sources/{id}/arm`, `/unlock`, `/service-window`, `/recovery`, `/stolen`, `/release` | Security actions for the owner |
| `GET, POST /v1/people`, `DELETE /v1/people/{id}` | Register and remove people, with consent |
| `GET /v1/events`, `PATCH /v1/events/{id}` | History and review |
| `GET /v1/plan` | Plan, state and usage |
| `POST /v1/account/export`, `DELETE /v1/account` | Export and delete |
| `POST /admin/tenants/{id}/suspend`, `/export`, `DELETE /admin/tenants/{id}` | Staff actions, audited |
| `POST /admin/sources`, `PATCH /admin/plans/{id}` | Inventory and plan changes |

## 6. Recognition and evaluators

### 6.1 Pipeline for one event

```mermaid
sequenceDiagram
  participant S as Source
  participant A as API
  participant Q as Queue
  participant W as Worker
  participant D as Database
  participant N as Notifier
  S->>A: upload-url, then PUT crops
  S->>A: POST events
  A->>A: auth, plan state, limits
  A->>Q: add job
  A-->>S: 202
  Q->>W: take job
  W->>W: quality check, make vectors
  W->>D: search this tenant's vectors
  W->>W: apply thresholds and the two-crop rule
  W->>D: save event and verdict
  W->>N: alert if needed
```

### 6.2 Rules

- **Quality gate:** reject a crop if the face is under 80 px wide or the sharpness score is under the limit. Log it, do not alert.
- **Search:** only vectors with the event's `tenant_id`. Cosine distance with pgvector. Tenants have at most 500 people, so a plain scan is fast enough.
- **Verdict:** known if the best score passes the known threshold. Possible banned match only if at least 2 crops of the event match the same watch list person above the banned threshold, or one crop passes a higher threshold. Otherwise unknown.
- **Model version:** store `embedding_model` on every vector. A model change means re-computing vectors from the stored photos, so keep the registration photos.
- **Thresholds** are tenant settings with defaults. Defaults are TBD until pilot data exists.

### 6.3 Tamper and health evaluator

- **View compare:** convert both frames to grayscale at the same size, compare with edge features and a structure score against the baseline, and allow for brightness changes. Report a score, and flag blocked or dark views.
- **Gone quiet:** a scheduled job looks for armed sources with no check-in for two intervals, and raises the alert once, then reminds every 15 minutes until acknowledged.
- **Low battery and offline:** alert at under 25% battery, and for any source silent over 12 hours.

## 7. Data model

```
create table tenants (
  id uuid primary key, name text, plan_id uuid, state text not null default 'trial',
  trial_ends timestamptz, period_ends timestamptz, created_at timestamptz default now());

create table plans (
  id uuid primary key, name text, max_sources int, allowed_source_types text[],
  max_people int, retention_days int, watch_list bool, lte_allowed bool,
  channels text[], features jsonb);

create table sources (
  id uuid primary key, tenant_id uuid references tenants(id),
  type text not null,                 -- solavis_cam | agent_rtsp | agent_onvif | upload
  parent_id uuid references sources(id), -- agent that manages this camera
  name text, serial text unique, key_hash text, claim_code_hash text,
  capabilities text[] not null default '{}',
  security_state text not null default 'unclaimed',
  baseline jsonb, config jsonb,
  firmware text, last_seen timestamptz, battery_v real, created_at timestamptz default now());

create table people (
  id uuid primary key, tenant_id uuid not null, name text, kind text not null,  -- allowed | watch
  consent_at timestamptz not null, consent_by uuid, note text, disabled bool default false);

create table face_vectors (
  id uuid primary key, tenant_id uuid not null, person_id uuid references people(id) on delete cascade,
  embedding_model text not null, vector vector(128), photo_key text);

create table events (
  id uuid primary key, tenant_id uuid not null, source_id uuid references sources(id),
  at timestamptz not null, verdict text, person_id uuid, score real,
  crop_keys text[], reviewed_by uuid, review text, link text);

create table tamper_events (
  id uuid primary key, tenant_id uuid not null, source_id uuid references sources(id),
  at timestamptz not null, type text not null, detail jsonb, photo_key text,
  acknowledged_by uuid, acknowledged_at timestamptz);

create table usage_counters (tenant_id uuid, source_id uuid, month date,
  events int default 0, bytes bigint default 0, primary key (source_id, month));

create table audit_log (id bigserial primary key, actor text, action text,
  tenant_id uuid, target text, reason text, at timestamptz default now());

-- tenant separation, repeated for every tenant table
alter table people enable row level security;
create policy tenant_isolation on people
  using (tenant_id = current_setting('app.tenant_id')::uuid);
```

Each request sets `app.tenant_id` for its database session. Staff routes use a separate role that can read across tenants only through audited functions.

## 8. Subscription and entitlement engine

```
def check(tenant, source, action):
    if tenant.state in ("suspended", "closed"):      return deny(402)
    if source.security_state in ("locked", "revoked") \
       and action not in ("tamper", "unlock_check"): return deny(403)
    plan = tenant.plan
    if source.type not in plan.allowed_source_types:  return deny(402)
    if action == "event" and usage(source).events >= plan.monthly_event_cap: return deny(402)
    return allow()
```

- States: trial (14 days), active, past due (7 days), suspended, closed (after 30 days suspended, with an export offered first).
- Daily jobs: end trials, move past due to suspended, delete data of closed tenants, remove photos past the plan's retention.
- Payment, MVP: staff record a bank transfer and extend `period_ends`. Automatic payment is a later module behind the same fields.
- Every check runs on the server for every request, so changed firmware gains nothing.

## 9. Notifications

| Alert | Channels | Repeat |
|---|---|---|
| Tamper (moved, turned, removed, view changed, relocated) | Push and Telegram, high severity | Every 15 minutes until acknowledged |
| Offline while armed | Push and Telegram | Every 15 minutes, then hourly |
| Possible banned match | Push and Telegram with the photo | None |
| Unknown person | As the owner set | None |
| Low battery, service window start and end | Push | None |

- Telegram link: the app shows a one-time code, the owner sends it to the bot, the bot stores the chat ID.
- Web push uses VAPID keys. Test iPhone behaviour early, since it is the least reliable channel.
- Alert text for watch list matches always says "possible match".

## 10. Customer app and admin console

### Customer app screens

- Sign in with a one-time code
- Claim and arm a camera (guided: mount, check the view, press Arm)
- Cameras: status, security state, service window, recovery mode, unlock
- People: register with consent, watch list
- Events and tamper alerts, review
- Alerts: channels, quiet hours, Telegram link
- Plan and usage, export and delete
- Gate sign (printable)

### Admin console screens

- Tenants and sources, search and state
- Suspend, reactivate, export, delete
- Inventory: register cameras, claim codes
- Plans and limits editor
- Payments and periods
- Fleet health: offline, low battery, versions
- Firmware releases with percentage rollout
- Audit log

## 11. Test strategy

| Level | What | Covers |
|---|---|---|
| Unit | Thresholds, verdict rule, entitlement check, view compare, retention | REC, SUB |
| Integration | API with a real Postgres and storage in containers: upload, event, verdict, alert | DEV, REC, ALR |
| Tenant isolation | Automatic: two tenants try to read each other's people, events and photos by every route | SEC-004 |
| Plan enforcement | Suspended and over-limit tenants, modified client | SUB-004 |
| Firmware on the bench | Test rig with a camera, a tilt table and a switchable Wi-Fi: wake paths, failover, queue, OTA and rollback | DEV, TAM |
| Tamper matrix | Tilt, turn, lift, remove cover, cover lens, relocate, knock, wind, power loss, Wi-Fi and 4G jam | TAM-010 to TAM-043 |
| Recognition accuracy | 20 registered people and 5 watch list faces at 2 m: day, dusk, backlight | REC, pilot acceptance |
| Load | Simulated 1,000 sources at 100 events a day | PERF-004 |
| Security | Replay, forged tokens, upload link reuse, rate limits, dependency scan | SEC |
| End to end | Claim, arm, event, alert, tamper, lock, unlock, suspend, delete | All |

## 12. Platform product: what to build now and later

### 12.1 Do now, inside the MVP

- Use `sources` with type and capabilities from the first migration, not a `cameras` table (ARCH-002).
- Keep recognition in `solavis_core` with no web imports, so the agent can use it (ARCH-006).
- Count usage per source (ARCH-004) and limit by source type in plans (ARCH-003).
- Version the device API and make it the only way in (ARCH-007).
- Make the app and API show features by capability (ARCH-005).
- Keep the view-compare and gone-quiet evaluators source-independent, since third-party cameras need them.

### 12.2 Build later: the edge agent

```mermaid
flowchart LR
  C1[Customer camera 1] -->|RTSP| AG[Solavis agent]
  C2[Customer camera 2] -->|ONVIF| AG
  AG -->|face crops, device API v1| CLOUD[Solavis cloud]
  CLOUD -->|config, commands| AG
```

| Topic | Design |
|---|---|
| Where it runs | Docker, Linux service, Windows service, Raspberry Pi. A small PC or NVR box on the customer's network. |
| Streams | Reads RTSP (H.264 and H.265). Samples 2 to 5 frames a second, runs motion and face detection locally, and sends crops. No video leaves the site. |
| Discovery | ONVIF discovery and the camera's own events when available. Manual RTSP address otherwise. |
| Network | Outbound HTTPS only. No open ports, no cloud pull from customer networks. |
| Identity | Registers with a one-time code, then has its own revocable key. Each camera becomes a source under the agent. |
| Secrets | Camera passwords stay on the agent's machine and are never sent to the cloud. |
| Reuse | The face detector and quality gate from `solavis_core`. The existing repository already has IP camera support to learn from. |
| Checks | Stream up or down, frame rate, view changed, covered, gone quiet. No motion or removal sensors. |
| Updates | Signed, staged, with rollback. |
| Billing | Per channel (source) per month, on the same usage counters. |
| Self-hosted edition | Optional later: the same containers on the customer's server with a licence server. Not planned for the first release. |

### 12.3 Order of work

1. Now MVP
   
   ### Source model and clean core
   
   ARCH items done as part of the MVP backend.
2. P1 after pilot
   
   ### Agent alpha
   
   One agent, one RTSP stream, crops to the cloud, status in the app.
   
   **Exit:** one third-party camera produces events and alerts like a Solavis camera.
3. P2
   
   ### Many streams and ONVIF
   
   8 streams on a small PC. ONVIF discovery. A tested camera list.
4. P3
   
   ### Packaging, licences and billing
   
   Installers, signed updates, per-channel plans, automatic payment.
5. P4 optional
   
   ### Self-hosted edition
   
   Only if customers ask and will pay for it.

Compatibility is the main risk. Many consumer cloud cameras have no RTSP or ONVIF, or hide it behind a setting, so the tested list matters.

## 13. Mapping to the existing repository

The current repository (`entry-guard-compact`) is a single-site demo: SQLite, a laptop or RTSP camera, and one web page. Reuse the ideas and the recognition code. The service itself is new.

| Existing | Becomes |
|---|---|
| `app/faces.py` (detect, 128-number vector) | `core/` detector and embedding, with a model version field |
| `app/recognize.py` (register, check) | `core/` match functions that take a tenant's vectors as input, plus worker code |
| `app/db.py` (SQLite) | Postgres with the tables in section 7 |
| `app/server.py` (one web page) | `api/` routes, customer app and admin console |
| Camera list with RTSP test | Idea reused in the agent, later |
| `config/*.yaml` per customer | Tenant and plan settings in the database |

## 14. Delivery plan by epic

| Epic | Main SRS items | Weeks |
|---|---|---|
| E1 Core library and source model | ARCH, REC | 2–3 |
| E2 Multi-tenant API, auth and entitlement | SUB, SEC, PRV | 2–5 |
| E3 Firmware: wake, capture, upload, queue, config, OTA | DEV | 2–5 |
| E4 Tamper: arming, sensors, lock, unlock, evaluator | TAM | 4–7 |
| E5 Customer app and alerts | APP, ALR | 5–8 |
| E6 Admin console and provisioning tools | ADM | 5–8 |
| E7 Test rigs and pilot support | All | 7–10 |

## 15. Open decisions

- Face detector on the camera: benchmark options, or send the best frame and detect on the server.
- ESP-IDF or Arduino for the firmware, once the low-power needs of the real board are known.
- Default match thresholds and tamper thresholds, set from pilot data.
- Whether the Platform product is cloud only, or also self-hosted.
- Working product name for the Platform product.
