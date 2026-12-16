Solavis

Implementation plan · business and technical

# Solavis solar AI gate camera

How we build, launch and run Solavis: a compact solar-powered camera that recognises who is at a gate, alerts the owner, and is managed as a subscription service from our own cloud.

- Document · Implementation plan
- Version · 1.0 draft
- Date · 23 Nov 2026
- Status · For review
- Audience · Founders, partners, contractors
- Confidentiality · Internal

## 1. Executive summary

Solavis is a small camera that needs no mains power and no cable. A solar panel and one battery keep it running at a gate. When someone approaches, it takes a photo, finds the face and sends a small crop to our cloud. Our server recognises the person, records the event, and alerts the owner on a phone. If Wi-Fi fails, the camera switches to a 4G SIM.

The first product is built entirely from ready-made parts, with no custom circuit board, so we can reach paying pilot users in about 10 weeks. Customers buy the camera and pay a monthly subscription. Everything that matters stays in our cloud: faces, photos, plans and device keys. That gives us control over each customer's data and service, and lets us change plan limits without touching the hardware.

- **≈ 1.9 M ₫** · build cost, 4G camera (estimate)
- **10 weeks** · to the first paying pilot users
- **≈ 20 M ₫** · to a 5-camera pilot, excluding our time
- **125×90×79 mm** · enclosure with panel

### What we ask the reader to decide

Approve the MVP scope (section 2), the pilot budget (section 15), and the open decisions in section 18. Figures in this document are estimates unless marked as measured. Section 13 lists the tests that turn estimates into facts.

## 2. Product definition

### Name and promise

**Solavis**, from *sol* (sun) and *vis* (vision). Promise: an AI camera for your gate that runs on sunlight.

### What we sell

The camera, plus the Solavis service: app, alerts, history and account management.

### What we keep

All data, accounts, plans, keys and the recognition engine. Customers never receive these.

### MVP scope

| In the MVP | Not in the MVP |
|---|---|
| Wake on motion, capture, detect face, upload crop | Live video streaming |
| Recognition of registered people, "unknown" and "possible banned match" | Door locks or access control actions |
| Wi-Fi first, 4G backup (4G version) | Several users per account with roles (Pro, later) |
| Solar and battery operation | Custom circuit board |
| Customer web app, Telegram alerts | Native phone app, Zalo alerts |
| Plans, limits, suspend and reactivate | Automatic card payment |
| Signed over-the-air updates | Secure boot and flash encryption (before volume) |

### Two product lines

| Product | What the customer buys | When |
|---|---|---|
| Solavis Camera | Our solar camera plus a subscription | MVP, first |
| Solavis Platform (working name) | Our software alone. They connect cameras they already own through an on-site agent and use our recognition, alerts, plans and apps. | After the pilot |

Both products share one cloud. The MVP is built so that a Solavis camera is one kind of "source", which keeps the Platform product from needing a rewrite. See the SRS and the software design.

### Security activation and tamper protection

A new camera is unarmed. The owner claims it, mounts it, and presses Arm. From then on, if the camera is moved, turned, covered, opened or removed, it takes a photo, alerts the owner, and locks itself until the owner unlocks it with a second check. The owner can also open a timed service window, mark a camera stolen, or release it to a new owner. This adds about 0.1 M ₫ of sensors to each camera.

### Versions

| Version | Network | Main board | ≈ build cost |
|---|---|---|---|
| Solavis Lite | Wi-Fi only | ESP32-S3 camera board | 1.15 M ₫ |
| Solavis 4G | Wi-Fi first, 4G backup | ESP32-S3 + LTE Cat-1 board with camera connector (LilyGO T-SIM7670G-S3 class, model to be confirmed) | 1.9 M ₫ |

## 3. Customers and use cases

| Customer | Need | Why Solavis fits |
|---|---|---|
| Homeowners with a gate or alley entrance | Know who comes and goes, get alerts for strangers | No wiring, no electrician, works on a gate post |
| Small shops, workshops, warehouses | Record visitors and flag unwanted people | Low price, no server to run, remote control |
| Rental houses and small apartment blocks | Entrance record for residents and guests | Several cameras under one account (Plus and Pro) |
| Farms, construction sites, remote plots | Watch a place with no power or internet | Solar and 4G |

These segments are our hypotheses. The pilot in section 14 is designed to find out which one pays and stays.

## 4. Business model

Revenue comes from two sources: the camera sale and the monthly subscription. The camera is sold close to cost plus a margin. The subscription pays for the service and funds growth.

| Limit | Basic | Plus | Pro |
|---|---|---|---|
| Cameras | 1 | 2 | 5 |
| Registered people | 20 | 100 | 500 |
| History kept | 7 days | 30 days | 90 days |
| Banned list with instant alert | No | Yes | Yes |
| 4G backup | No | Yes | Yes |
| Alert channels | App, Telegram | App, Telegram | App, Telegram, webhook |
| Example monthly price | 79 k ₫ | 149 k ₫ | 299 k ₫ |

Tiers and prices are examples to test with pilot users. They are stored as plan data and can change at any time.

## 5. System architecture

```mermaid
flowchart LR
  CAM[Solavis camera] -->|HTTPS, device key| API[API: auth + plan check]
  API --> Q[Queue]
  Q --> REC[Recognition worker]
  REC --> DB[(Postgres + pgvector)]
  REC --> OBJ[(Object storage: photos)]
  REC --> NOTE[Alerts: app push, Telegram]
  APP[Customer web app] <--> API
  ADM[Admin console] <--> API
  API -->|config + plan status| CAM
```

### Design principles

- **The camera is untrusted.** It holds an ID and a key, nothing else of value. The server checks every request.
- **The server decides.** Plans, thresholds and features come from the server on each wake-up.
- **Sleep first.** Every design choice protects battery life.
- **Reuse what exists.** The recognition code in this repository (`faces.py`, `recognize.py`, `db.py`) becomes the worker, changed to search one customer's people only.

## 6. Hardware specification

### 6.1 Bill of materials, 4G version

| Part | Specification | ≈ VND |
|---|---|---|
| Main board | ESP32-S3 with LTE Cat-1 modem, camera connector, SIM slot | 1,100,000 |
| Camera | OV2640, about 66° lens (OV5640 optional for autofocus) | 80,000 |
| Motion sensor | AM312 mini PIR | 15,000 |
| Night light | 1 W white LED, resistor, small transistor | 15,000 |
| Solar charger | CN3791 module for 6 V panel (omit if the board charges from solar) | 40,000 |
| Battery | 1 × protected 18650, 3000 mAh, holder | 70,000 |
| Solar panel | 6 V 1.5 W, about 110 × 80 mm | 70,000 |
| Small parts | Window disc, silicone, screws, inserts, foam tape | 60,000 |
| Wiring | Wires, connectors | 20,000 |
| Enclosure | 3D printed ASA, about 140 g | 420,000 |
| Total | ≈ 1,890,000 |  |

Prices are estimates for about 10 units. Verify each part and supplier before ordering.

### 6.2 Power budget (estimate, to be measured)

| Item | Value | Basis |
|---|---|---|
| Average use | ≈ 1 Wh/day | Deep sleep, about 50 events a day, 4G used in bursts |
| Panel yield, good light | ≈ 3 Wh/day | 1.5 W × 3 h × 0.7 |
| Panel yield, Hà Nội winter | ≈ 1.7 Wh/day | About 2 sun hours |
| Battery capacity | ≈ 11 Wh | About 10 days with no sun |

### 6.3 Enclosure (Rev B)

A wedge-shaped box, **125 wide × 90 deep × 79 high** mm (55 mm at the front). The solar panel sits in a pocket on the 15° sloped top. The camera, motion sensor and light are on the front, with a glued sun hood over the lens. The back plate screws to the post or wall, and the cover is held by 3 screws from underneath. The wall screws sit under the cover.

| Part | File | Print as |
|---|---|---|
| Cover | `cover.stl` | Front face down, 125 × 79 × 90 mm |
| Back plate | `backplate.stl` | Back face down, 125 × 79 × 21 mm |
| Lens hood | `lens_hood.stl` | Upright, 28 × 28 × 12 mm, print 2 |

- Material: ASA, light grey or black. PETG as a fallback. Not PLA.
- Source: `hardware/enclosure/build_enclosure.py` rebuilds all three files.
- Status: not yet printed. The panel pocket, battery cradle and board posts use placeholder sizes until the real parts arrive. Print the cover alone in PETG first to test the fit.
- Weather rating: no rating is claimed. Test with the water and heat checks in section 13.

## 7. Firmware specification

Language: C++ with the Arduino or ESP-IDF framework, built with PlatformIO. Updates over the air, signed, with rollback.

### 7.1 Behaviour of one wake-up

1. **Wake** from deep sleep on the PIR signal or the 6-hour timer.
2. **Capture** 3 to 5 frames and keep the sharpest. Turn on the white light if it is dark.
3. **Detect** a face on the device. If none, return to sleep after a cooldown.
4. **Connect** to Wi-Fi for up to 5 seconds. If it fails and the plan allows 4G, power the modem and connect.
5. **Config:** ask the API for the plan state and settings. Use the cached copy if less than 6 hours old.
6. **Upload:** request a short-lived upload link, send the crop (10 to 20 KB) and the event details.
7. **Sleep.** Power off the modem first.

### 7.2 Rules

| Situation | Behaviour |
|---|---|
| Plan suspended | Upload nothing. Sleep 6 hours, then ask again. |
| No network | Keep up to 20 crops in flash. Send when a link returns. Drop the oldest first. |
| Battery under 3.4 V | Reduce events, no night light. |
| Battery under 3.2 V | Sleep only, one heartbeat a day. |
| Heartbeat, every 6 hours | Send battery voltage, board temperature, signal strength, firmware version. |
| New firmware fails to start | Roll back to the previous version automatically. |

### 7.3 Set-up

A new camera opens a hotspot named `Solavis-XXXX`. The customer joins it on a phone, picks their Wi-Fi, and scans the QR sticker to claim the camera.

## 8. Backend and API

| Piece | Choice | Notes |
|---|---|---|
| API | FastAPI (Python) | Same stack as the repository |
| Recognition worker | Existing `faces.py` and `recognize.py` | Per-customer gallery, queue driven |
| Database | Postgres with pgvector | Row-level security on `tenant_id` |
| Photos | Cloudflare R2 or Backblaze B2 | S3 compatible, no direct device access |
| Customer app | Web app, installable on a phone | See section 9 |
| Hosting | One VPS, 2 vCPU, 4 GB | About 300 k ₫ a month. Caddy for HTTPS. |

Each event costs about 50 to 100 ms of server time, so 1,000 cameras at 100 events a day is about one event per second. This has not been load-tested.

The endpoint list and data model are in Appendix A and B.

## 9. Customer app and alerts

### Solavis app (web, MVP)

Installs on a phone from the browser. Claim a camera, register people with consent, set the banned list, view events, review "possible match" alerts, see plan and usage. Push notifications.

### Telegram

A bot that sends the photo and verdict. The customer links it once with a code from the app. Free and instant.

### Later

Zalo notifications (per-message cost), a native phone app if iPhone push proves unreliable, webhooks for Pro.

### Verdicts shown to the customer

- Known Logged. Optional quiet notice.
- Unknown Photo and a normal alert.
- Possible banned match Immediate alert with the photo, the stored photo and the score. It needs two matches above a high threshold, and the owner reviews it. The wording is always "possible match".

## 10. Data governance and security

| Control | How |
|---|---|
| Nothing sensitive on the camera | Only its ID, key and Wi-Fi password. No faces, no storage keys. |
| Customer separation | `tenant_id` on every row with Postgres row-level security. Photo paths start with `t/{tenant}/d/{device}/`. |
| Encryption | TLS in transit. Disk encryption at rest. Face vectors encrypted with a per-customer key. |
| Access to photos | Our staff must give a reason. Every view is written to an audit log. |
| Retention | A nightly job removes photos older than the plan allows. |
| Customer rights | Export and delete on request, from the app and the admin console. |
| Backups | Daily, encrypted, to a second bucket. Deleted data leaves backups after 35 days. |
| Camera identity | A unique key per camera. A stolen or resold camera is blocked by revoking the key. Uploads go through short-lived links. |
| Firmware | Signed updates. Secure boot and flash encryption are enabled before volume, after testing on spare boards because they cannot be undone. |

## 11. Subscriptions and entitlements

Limits are rows in a `plans` table. The camera never contains them.

| State | Camera behaviour | Customer sees |
|---|---|---|
| Trial 14 days | Works with Basic limits | Days left, upgrade prompt |
| Active | Works with plan limits | Usage against limits |
| Past due 7 days | Works, no new people | Payment reminder |
| Suspended | Uploads nothing, sleeps 6 h between checks | History read-only, reactivate button |
| Closed after 30 days | Key revoked | Data deleted, with a final export offered first |

1. We register each camera in inventory with its ID, key, version and a claim code printed as a QR.
2. The customer scans the QR, creates an account and claims the camera. The trial starts.
3. On every wake-up the camera receives the plan state. The server also checks every upload against the limits, so modified firmware gains nothing.

**Payment, MVP:** prepaid periods (1, 6, 12 months) by bank transfer with a VietQR code. We activate the account by hand. **Next:** PayOS, VNPay or MoMo for automatic renewal, and Stripe for overseas customers.

## 12. Operations

| Area | Plan |
|---|---|
| Build and provisioning | A script flashes the firmware, creates the ID and key, stores them on the board, adds the camera to inventory and prints the QR label. Target: 3 minutes of machine time, under 30 minutes per assembled unit. |
| Quality check | Each unit passes the end-of-line test in section 13 and gets a pass sticker before it ships. |
| Installation | Customer installs with a printed one-page guide. For the pilot we visit each site. |
| Support | A shared inbox and a Telegram group for pilot users. Heartbeat data tells us when a camera is offline, low on battery or too hot, so we can call before they do. |
| Warranty and returns | 12 months on the camera. Defined return steps. Remote disable on a returned or stolen unit. |
| Shipping | Ground transport only for lithium cells. Protected cells with proper packaging. |
| Monitoring | Server health, queue length, failed uploads, cameras silent for more than 12 hours. |
| Releases | Firmware and backend are rolled out to 10% of cameras first, then all, with rollback. |

## 13. Test and acceptance plan

| Test | Method | Pass |
|---|---|---|
| Recognition | 20 registered people and 5 test "banned" faces, at 2 m, day, dusk, backlight | At least 90% correct, no missed banned match in day tests |
| Latency | Motion to alert on Wi-Fi and on 4G, 50 runs | Median under 8 s on 4G |
| Power | USB power meter on the bench, then 7 days outdoors | Under 1.5 Wh/day, battery never under 30% |
| Failover | Switch off Wi-Fi during a run | Event delivered over 4G, returns to Wi-Fi on its own |
| Heat | Temperature log in the sun in a closed box | Board under 60 °C at midday, or the design is changed |
| Water | Hose test from above and the side for 10 minutes | No water inside |
| Tenant isolation | Two accounts try to read each other's people, events and photos | All attempts refused |
| Plan enforcement | Suspend a customer, send uploads with a modified client | Uploads refused, camera idle within one wake-up |
| Update safety | Push a deliberately broken firmware | Camera rolls back and still reports |
| End-of-line | Per unit: wake, capture, upload, claim, battery reading | All steps pass in under 5 minutes |

## 14. Roadmap and milestones

1. Week 1 bench
   
   ### M1. Hardware proof
   
   Buy two kits. Test wake, crop quality, 4G upload and real power draw.
   
   **Exit:** wake to upload under 8 s on 4G, under 1.5 Wh/day, 9 of 10 test people recognised.
2. Weeks 2–5 software
   
   ### M2. Firmware and backend
   
   Firmware for the wake-up flow, hotspot set-up and updates. Multi-tenant API, recognition worker, admin console.
   
   **Exit:** tenant isolation and plan enforcement tests pass.
3. Weeks 5–7 app
   
   ### M3. Customer app and alerts
   
   Claim by QR, people with consent, banned list, events, Telegram, plan page.
4. Weeks 7–8 build
   
   ### M4. Five units
   
   Provisioning script, labels, final enclosure print, assembly and end-of-line test.
   
   **Exit:** under 30 minutes per unit, all five pass.
5. Weeks 9–10 pilot
   
   ### M5. Pilot with five users
   
   Install at their gates, bill by bank transfer, review every alert.
   
   **Exit:** no dead battery, at most 1 false banned alert per camera per week, 3 of 5 users agree to keep paying.
6. After growth
   
   ### M6. Scale preparation
   
   Automatic payments, plan editor, legal filings and radio type approval, secure boot, then a first custom circuit board to cut cost and size.

## 15. Budget and unit economics

### Pilot budget

| Item | Detail | ≈ VND |
|---|---|---|
| Cameras | 7 units (2 bench, 5 pilot) at 1.9 M ₫ | 13,300,000 |
| Test tools | USB power meter, USB-serial adapter, sticker paper | 500,000 |
| Server | VPS for 3 months | 900,000 |
| Domain and email | One year | 400,000 |
| 4G SIMs | 5 data SIMs for 3 months | 1,500,000 |
| Contingency | 20% | 3,300,000 |
| Total | ≈ 19,900,000 |  |

Not included: our own time, legal review, brand and trademark registration, radio type approval.

### Unit economics, illustrative

| Line | Per camera | Assumption |
|---|---|---|
| Camera sale price | 2.9 M ₫ | Example price |
| Build cost | 1.9 M ₫ | Section 6 |
| Warranty reserve | 0.1 M ₫ | About 5% returns |
| **Hardware margin** | **≈ 0.9 M ₫** |  |
| Plus plan per month | 149 k ₫ | Example price |
| SIM, server share, payment and support costs | ≈ 85 k ₫ | SIM at about 60 k ₫, to be confirmed |
| **Service margin per month** | **≈ 64 k ₫** |  |

At these numbers about 22 paid cameras repay the pilot spend from hardware margin alone. The SIM cost is the biggest lever: if the SIM is not included, service margin rises sharply. All of this is a model, not a forecast.

## 16. Risks and compliance

| Risk | Level | Response |
|---|---|---|
| Personal data law. Face data is sensitive. We process the faces of our customers' visitors. | High | Lawyer reviews terms and privacy policy. Check Decree 13/2023 and the newer personal data law for consent, notice and impact assessment filing, before public sale. |
| Banned lists and false matches | High | Customers own their lists. Terms forbid police or third-party criminal data. Alerts say "possible match" and need review. Gate notice sign provided. |
| Radio type approval for 4G and Wi-Fi | High | Pilot with known users only. Begin approval before public sale. |
| Recognition accuracy of a cheap camera in backlight and night | Medium | Tune with pilot data, white light on trigger, never used to open a door. |
| Heat and water in a small sealed box | Medium | ASA, light colour, sun hood, vent plug, heat and hose tests. |
| Name conflict. "Solavis" is not yet checked. | Medium | Search NOIP and WIPO, check domains, before printing the name on products. |
| Battery transport and safety | Medium | Protected cells, temperature cut-off on charging, ground shipping. |
| One server is a single point of failure | Medium | Cameras queue events locally. Daily backups. Add a standby when paying customers exceed 100. |

## 17. Success measures

| Measure | Pilot target |
|---|---|
| Median time from motion to alert | Under 8 s |
| Missed arrivals (person seen by the owner but no event) | Under 5% |
| False "possible banned match" alerts | At most 1 per camera per week |
| Cameras reporting a heartbeat in the last 12 hours | At least 98% |
| Battery below 30% at any time | Never |
| Pilot users who agree to pay | At least 3 of 5 |
| Support contacts per camera per month | Under 1 |

## 18. Open decisions

1. **SIM policy:** included in the plan, paid by the customer, or Wi-Fi only at launch.
2. **Market:** Vietnam only at first, or overseas as well.
3. **App name:** "Solavis" for everything, or keep "SolarEye" as the app name.
4. **Board:** confirm the exact 4G board, its price and stock in Vietnam.
5. **Legal and name:** choose the lawyer, and run the name and trademark search.
6. **Print:** choose the print service or buy a printer if more than about 30 units.

Prepared by

Reviewed by

Approved by

## Appendices

### Appendix A. API sketch (version 1)

| Caller | Endpoint | Purpose |
|---|---|---|
| Camera | `GET /v1/device/config` | Plan state, thresholds, cooldown, upload size, firmware target |
| Camera | `POST /v1/device/upload-url` | Short-lived upload link, refused if plan is off or over limit |
| Camera | `POST /v1/device/events` | Event details with the uploaded crop key |
| Camera | `POST /v1/device/heartbeat` | Battery, temperature, signal, firmware version |
| Camera | `GET /v1/device/firmware` | Signed update, when one is due |
| Customer | `POST /v1/devices/claim` | Bind a camera to the account using its claim code |
| Customer | `GET, POST /v1/people` | List and register people, with consent record |
| Customer | `GET /v1/events` | Event history with filters |
| Customer | `PATCH /v1/events/{id}` | Review a possible match: confirm or dismiss |
| Customer | `GET /v1/plan` | Plan, state and usage |
| Admin | `POST /admin/tenants/{id}/suspend` | Suspend or reactivate |
| Admin | `POST /admin/tenants/{id}/export`, `DELETE /admin/tenants/{id}` | Export all data, delete all data |

### Appendix B. Data model

| Table | Main fields |
|---|---|
| `tenants` | id, name, plan_id, state, trial_ends, period_ends, created_at |
| `users` | id, tenant_id, contact, role, telegram_chat_id |
| `plans` | id, name, max_cameras, max_people, retention_days, banned_list, lte_allowed, channels |
| `devices` | id, tenant_id, serial, key_hash, claim_code, firmware, last_seen, battery_v, state |
| `people` | id, tenant_id, name, kind (allowed or banned), consent_at, note |
| `face_vectors` | id, person_id, tenant_id, vector (encrypted), created_at |
| `events` | id, tenant_id, device_id, at, verdict, person_id, score, photo_key, reviewed_by, review |
| `usage_counters` | tenant_id, month, events, uploads_bytes |
| `audit_log` | id, actor, action, tenant_id, target, reason, at |

### Appendix C. Supplier checklist

- Main board and camera: Shopee, Lazada or an importer. Confirm the camera connector and 4G band support for Viettel, VinaPhone and MobiFone.
- Parts and wire: Hshop, Thế Giới IC, Nshop, Linh kiện 3M, or the electronics streets in Hà Nội and TP.HCM.
- Print service: get two or three quotes for 3 parts in ASA, with the sizes and print orientation from section 6.
- IoT data SIM: ask Viettel, VinaPhone and MobiFone for bulk IoT data plans.
