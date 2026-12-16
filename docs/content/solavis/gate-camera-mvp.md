MVP plan · no custom PCB · built on entry-guard-compact

# Gate Camera MVP

You sell a compact solar 4G camera made from off-the-shelf parts. Customers pay a subscription. All faces, photos and settings live in your cloud, so you decide what each customer can do, and you can switch a camera off remotely.

### The idea in one paragraph

The camera is deliberately simple: it wakes when someone walks past, takes a photo, finds the face, and sends the small face crop to your server. Your server recognises the person, stores the event, and alerts the customer. The camera holds no face data and no storage keys. Because everything important sits on your server, one camera design serves many customers, and plans, limits and cut-offs are database settings that you can change at any time without touching the hardware.

- **≈ 1.9 M ₫** · cost of one camera with 4G (estimate)
- **125×90×79 mm** · enclosure size, with panel on top
- **≈ 20 M ₫** · to reach a 5-camera pilot, excluding your time
- **10 weeks** · to the first paying pilot users

## How the system fits together

```mermaid
flowchart LR
  CAM[Solar camera] -->|HTTPS, device key| API[Your API: auth + plan check]
  API --> Q[Queue]
  Q --> REC[Recognition worker]
  REC --> DB[(Postgres: tenants, people, events)]
  REC --> OBJ[(Object storage: snapshots)]
  REC --> NOTE[Alerts: Telegram, push]
  APP[Customer web app] <--> API
  ADM[Your admin console] <--> API
  API -->|config + plan status| CAM
```

The camera talks to one address only: your API. It has no cloud storage password. To upload a photo it asks your API for a short-lived upload link, and your API refuses the request if the customer's plan is off or over its limit.

## What you sell

### The camera

One sealed unit with a small solar panel, one battery, a motion sensor, a white light, a camera and (in the 4G version) a SIM slot. Same hardware for every customer.

### The service

Customer web app (works on a phone, no app store needed): register people, mark banned people, see events, manage cameras, see plan and usage.

### The control

You hold the accounts, data, plans and device keys. A customer who stops paying loses service, and the camera becomes a paperweight until reactivated.

| Version | Network | Board | ≈ unit cost |
|---|---|---|---|
| Lite | Wi-Fi only | ESP32-S3 camera board (about 350 k ₫) | 1.15 M ₫ |
| 4G | Wi-Fi first, 4G backup | ESP32-S3 + LTE board with a camera connector (LilyGO T-SIM7670G-S3 class) | 1.9 M ₫ |

I am not certain of the exact LilyGO model name, features and local price. Check it before buying. If it has no camera connector, use a plain ESP32-S3 camera board plus an A7670C breakout board wired over serial.

## Camera parts, all bought ready-made

| Part | Pick | ≈ VND |
|---|---|---|
| Main board | ESP32-S3 + 4G Cat-1 board with camera connector | 1,100,000 |
| Camera | OV2640 module, about 66° lens (OV5640 if you want autofocus) | 80,000 |
| Motion sensor | AM312 mini PIR | 15,000 |
| Night light | 1 W white LED, resistor and small transistor | 15,000 |
| Solar charger | CN3791 module for a 6 V panel (skip if the board already charges from solar) | 40,000 |
| Battery | 1 × protected 18650, 3000 mAh, with holder | 70,000 |
| Solar panel | 6 V 1.5 W, about 110 × 80 mm | 70,000 |
| Small parts | Window disc, silicone, screws, inserts, foam tape | 60,000 |
| Wiring | Wires and connectors | 20,000 |
| Enclosure | 3D print, about 140 g in ASA (see below) | 420,000 |
| Total, 4G version | ≈ 1,890,000 |  |

All prices are my guesses for about 10 units, bought on Shopee, Lazada, Hshop or from importers. The enclosure price depends heavily on the print service. If you sell more than about 30 cameras, buying your own printer is cheaper.

### Power check

The camera sleeps most of the day. I estimate about 1 Wh/day including 4G bursts. A 1.5 W panel gives about 3 Wh/day in good light and about 1.7 Wh/day in a Hà Nội winter. One 18650 holds about 11 Wh, so roughly 10 days with no sun. Measure this on the bench in week 1 before you trust it.

## Compact enclosure (Rev B)

The same wedge design as before, shrunk to **125 wide × 90 deep × 79 high** mm (55 mm at the front). Panel on the sloped top, camera, motion sensor and light on the front, one 18650 inside. The back plate screws to the post or wall, then the cover slides on and is held by 3 screws from underneath. The wall screws are hidden under the cover.

| Part | File | Print as |
|---|---|---|
| Cover | `cover.stl` | Front face down, 125 × 79 × 90 mm, 143 cm³ solid |
| Back plate | `backplate.stl` | Back face down, 125 × 79 × 21 mm, 62 cm³ solid |
| Lens hood | `lens_hood.stl` | Upright, 28 × 28 × 12 mm. Print 2. |

- **Material:** ASA, black or light grey. PETG as a fallback. Not PLA.
- **Files:** `hardware/enclosure/` in the repo. `build_enclosure.py` rebuilds them after you change a size.
- **Not checked yet:** the 3D model has not been printed or viewed, and three sizes are guesses. Buy the board, panel and battery holder first, send me their sizes, and I will set the board posts, the panel pocket and the battery cradle to match before you order a print. Print the cover alone in cheap PETG first to test the fit.

## Keeping control of customer data

| Rule | How |
|---|---|
| Nothing sensitive on the camera | The camera stores only its own ID, its key and the Wi-Fi password. No faces, no photos after upload, no cloud keys. |
| One customer cannot see another | Every database row carries a `tenant_id`, enforced with Postgres row-level security. Photos are stored under `t/{tenant}/d/{device}/...`. |
| Encrypted | TLS in transit. Disk encryption at rest. Face vectors encrypted with a per-customer key. |
| Retention by plan | A nightly job deletes photos older than the plan allows. |
| Your admin powers | Suspend a customer, export all their data, delete all their data, and read an audit log. Opening a customer's photos asks for a reason and is logged. |
| Backups | Daily encrypted backup to a second bucket. Deleted data also leaves backups after 35 days. |

## Subscriptions and limits

Limits are values in a `plans` table, not firmware. You can change a plan tomorrow and every camera follows on its next wake-up.

| Limit | Basic | Plus | Pro |
|---|---|---|---|
| Cameras | 1 | 2 | 5 |
| Registered people | 20 | 100 | 500 |
| History kept | 7 days | 30 days | 90 days |
| Banned list and instant alert | No | Yes | Yes |
| 4G backup | No | Yes | Yes |
| Alert channels | Telegram | Telegram + push | + webhook, several users |
| Example price per month | 79 k ₫ | 149 k ₫ | 299 k ₫ |

The tiers and prices are only examples to show the design. Test them with your first pilot customers.

### How a customer's status is enforced

1. You register each camera in an inventory table when you build it, with its ID, secret and a printed QR claim code.
2. The customer scans the QR in the web app, creates an account and claims the camera. A 14-day trial starts.
3. On every wake-up the camera asks the API for its config. The answer includes the plan state: active trial past due suspended . If suspended, it uploads nothing and sleeps for 6 hours.
4. The API also checks the limits on every upload, so modified firmware cannot get around them.
5. Past due gives 7 days of grace, then suspended. Data is kept 30 days, then deleted.

**Payments for the MVP:** prepaid periods (1, 6, 12 months) paid by bank transfer with a VietQR code, and you switch the account on by hand. Automatic payment (PayOS, VNPay or MoMo, or Stripe for overseas) comes after you have paying users.

## Camera security and set-up

- **Unique key per camera.** Never one shared password. A stolen or sold-on camera is blocked by revoking its key.
- **Factory step, about 3 minutes per camera:** a script flashes the firmware, creates the ID and key, writes them to the board, adds the camera to your inventory, and prints the QR sticker.
- **Customer Wi-Fi set-up:** the camera opens a temporary hotspot, `GateCam-XXXX`. The customer joins it on their phone and picks their Wi-Fi.
- **Updates over the air:** signed firmware, rolled out to a few cameras first, with automatic rollback if the new version fails to start.
- **Later, before volume:** turn on ESP32 secure boot and flash encryption. Both are one-way, so test them on spare boards first.

## Backend, built on this repo

| Piece | Choice | Notes |
|---|---|---|
| API | FastAPI (Python) | Same stack as the repo. Endpoints for device config, upload link, event, and the customer app. |
| Recognition | Reuse `faces.py` and `recognize.py` | Change them to search one customer's people only, and run as a queue worker. |
| Database | Postgres with pgvector | One small server is enough for the first hundreds of cameras. |
| Photos | Cloudflare R2 or Backblaze B2 | Free tier covers the pilot. |
| Customer app | Web app that installs on a phone | No app store review, one codebase. |
| Hosting | One VPS, 2 vCPU, 4 GB (about 300 k ₫/month) | Caddy for HTTPS, daily backups. |

Each event costs about 50–100 ms of server time. 1,000 cameras at 100 events a day is about one event per second, which one small server handles. I have not load-tested this.

## Cost estimate

### To a 5-camera pilot

| Item | Detail | ≈ VND |
|---|---|---|
| Cameras | 7 units: 2 for the bench, 5 for the pilot, at 1.9 M ₫ | 13,300,000 |
| Test tools | USB power meter, USB-serial adapter, sticker paper | 500,000 |
| Server | VPS for 3 months | 900,000 |
| Domain and email | One year | 400,000 |
| 4G SIMs | 5 data SIMs for 3 months | 1,500,000 |
| Contingency | 20% | 3,300,000 |
| Total | ≈ 19,900,000 |  |

Not included: your own time, a lawyer's review, and radio type approval for public sale.

### Per customer, per month

### Wi-Fi customer

Storage and compute are close to nothing: 100 events a day at 40 KB for 30 days is about 120 MB. Expect under 10 k ₫ per month including a share of the server.

### 4G customer

Add the SIM. A backup-only SIM uses little data, but plan for 50–100 k ₫ a month and decide whether the plan price covers it or the customer buys their own SIM.

Example margin, using my sample numbers: sell the 4G camera at about 2.9 M ₫ against a 1.9 M ₫ cost, then 149 k ₫ a month on Plus against roughly 100 k ₫ of SIM and server. That is thin if you include the SIM, so the SIM policy is the biggest pricing choice. Set real prices after the pilot.

## Roadmap to 10 weeks

1. Week 1 bench
   
   ### Buy 2 kits and prove the camera
   
   Test wake from PIR, face crop quality with the OV2640 at 2 m, 4G upload time, and real power draw.
   
   **Pass if:** wake to upload under 8 s on 4G, under 1.5 Wh/day, and recognition correct on at least 9 of 10 test people.
2. Weeks 2–5 software
   
   ### Firmware and multi-tenant backend
   
   Firmware for wake, capture, upload, config, hotspot set-up and over-the-air updates. Backend with tenants, devices, plans, recognition worker and admin console.
   
   **Pass if:** two test customers cannot see each other's data, and suspending one stops its camera within one wake-up.
3. Weeks 5–7 customer app
   
   ### Customer web app and alerts
   
   Claim a camera by QR, register people with consent, banned list, events feed, Telegram alerts, plan and usage page.
4. Weeks 7–8 build
   
   ### Factory script and 5 units
   
   Provisioning script with QR labels, final enclosure print, assemble 5 cameras.
   
   **Pass if:** one camera takes under 30 minutes from parts to labelled unit.
5. Weeks 9–10 pilot
   
   ### 5 friendly users, manual billing
   
   Install at their gates, charge by bank transfer, watch every alert, log resets and battery voltage.
   
   **Pass if:** no dead battery, at most 1 false banned alert per week per camera, and at least 3 of 5 users agree to keep paying.

After the pilot: automatic payments, a proper plan editor, a first custom PCB to cut cost and size, radio type approval, and secure boot.

## Risks you carry as the seller

| Risk | What to do |
|---|---|
| Personal data law | Face data is sensitive personal data. You process the faces of your customers' visitors. Vietnam's Decree 13/2023 and the newer personal data law set rules on consent, notice, and an impact assessment filing. Get a lawyer to check your terms and filings before public sale. |
| Banned lists | Customers add the names. Your terms must say they own the list, must not use police or third-party criminal data, must show a notice at the gate, and must review a match before acting. Alerts say "possible match". |
| Radio approval | Selling 4G and Wi-Fi devices needs Vietnamese type approval for the finished product. Certified boards help, but do not replace it. Pilot with friendly users first. |
| Battery shipping | Lithium cells have shipping limits, especially by air. Use protected cells and ground transport. |
| Accuracy | A cheap camera struggles with backlight and night. Tune thresholds on pilot data, and never use the camera to unlock a door. |
| Heat and rain | Light-coloured ASA, a sun hood, silicone seals and a vent plug. Log battery voltage and board temperature from the first day. |

## Decisions I need from you

- Who pays for the 4G SIM: you, the customer, or only Wi-Fi at launch?
- Sell only in Vietnam at first, or abroad too? That changes payments and data law.
- Should I start building the multi-tenant API and device endpoints in this repo now, while you order the two bench kits?
