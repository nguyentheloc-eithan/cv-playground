Hardware and build plan · built on entry-guard-compact

# Solar Gate Camera

A small solar-powered camera at your gate. It recognises people on the device, flags banned people, uploads event snapshots to your cloud, and switches from Wi-Fi to a 4G SIM when Wi-Fi drops. Every part can be bought in Vietnam.

### Recommended build

- **Brain:** Raspberry Pi Zero 2 W running your existing Python recognition code, headless, with no browser needed.
- **Eyes:** Pi Camera Module 3 (autofocus) plus a small white LED that switches on when someone approaches at night.
- **Network:** Wi-Fi first. A 4G LTE USB dongle or SIM7600 HAT is the backup. Only small snapshots go over 4G.
- **Power:** 40 W solar panel, MPPT charge controller, 12.8 V 12 Ah LiFePO4 battery (about 3 days without sun).
- **Cloud:** any S3-compatible bucket (Cloudflare R2, Backblaze B2, AWS S3), plus Telegram for instant alerts.
- **≈ 6.3 M ₫** · one unit, parts only (estimate ±30%)
- **≈ 55 Wh/day** · average load, to be measured in phase 0
- **6 weeks** · from bench test to a field pilot
- **≈ 100 k ₫/mo** · 4G data SIM, snapshots only

## How it works

Recognition runs on the device, so the camera still works and still alerts locally when the internet is down. The cloud only receives results: a small snapshot, a name or "unknown", a score, and a timestamp. Events are queued on the SD card and sent when a link comes back.

```mermaid
flowchart LR
  CAM[Camera + PIR] --> AG[Edge agent on Pi]
  AG -->|face vector| REC[recognize.py check]
  REC --> DB[(SQLite: people, vectors, outbox)]
  AG --> NET{Link monitor}
  NET -->|primary| WIFI[Wi-Fi]
  NET -->|fallback| LTE[4G LTE]
  WIFI --> CLOUD[(S3 bucket: snapshots + events)]
  LTE --> CLOUD
  WIFI --> TG[Telegram alert]
  LTE --> TG
  CLOUD -->|watchlist sync| AG
```

## Hardware and bill of materials

| Part | Pick | ≈ VND | Why |
|---|---|---|---|
| Computer | Raspberry Pi Zero 2 W (or Orange Pi Zero 2W) | 900,000 | About 1 W idle, runs Python and OpenCV, small enough for a compact box. |
| Camera | Pi Camera Module 3, standard lens | 1,000,000 | Autofocus and 1080p. The sharpest face at 1–2.5 m beats a wide lens. |
| Storage | 32 GB high-endurance microSD | 200,000 | Holds the outbox when offline. Use "endurance" cards, they survive constant writes. |
| 4G modem | Huawei E3372 USB dongle, or SIM7600 HAT | 1,200,000 | Choose LTE Cat-4. 2G is being phased out in Vietnam, so avoid 2G-only modules. |
| Motion wake | HC-SR501 PIR sensor | 50,000 | Runs the heavy model only when someone is there, which saves power and heat. |
| Night light | 3 W warm-white LED + MOSFET | 100,000 | Infrared often hurts recognition accuracy. White light on trigger gives better faces. |
| Solar panel | 40 W, 18 V monocrystalline | 600,000 | Sized for cloudy weeks, see the power section. |
| Charge controller | 12 V MPPT with a LiFePO4 profile | 300,000 | A plain PWM or lead-acid profile will under-charge or damage LiFePO4. |
| Battery | 12.8 V 12 Ah LiFePO4 (≈ 154 Wh) | 1,300,000 | Safe, 2000+ cycles, handles heat better than lead-acid or 18650 packs. |
| Power step-down | 12 V → 5.1 V 3 A buck converter | 100,000 | Clean 5 V for the Pi. Add a 3 A fuse on the battery lead. |
| Enclosure | IP65 box, cable glands, pole bracket | 400,000 | Light colour, with a hood over the lens. See the heat risk below. |
| Wire, fuse, connectors | MC4, 2.5 mm² cable, inline fuse | 150,000 |  |
| Total, one unit | ≈ 6,300,000 |  |  |

Prices are rough guesses from memory. Check live prices at Hshop.vn, Thế Giới IC, Nshop, Linh kiện 3M, or the electronics streets in Hà Nội (Nhật Tảo) and TP.HCM (Ba Tháng Hai). Buy one of everything first, then order for more units.

## Power budget

| Load | Avg W | Wh / day | Assumption |
|---|---|---|---|
| Pi Zero 2 W + camera | 1.4 | 34 | Idle plus a low-fps motion check; face model runs only on trigger |
| 4G modem, registered and idle | 0.4 | 10 | Could drop to about 0.1 W if the modem is powered off while Wi-Fi is up |
| Night LED | 0.1 | 2 | 3 W for about 40 minutes a day |
| Conversion losses | — | ≈ 7 | About 15% on top |
| Total | ≈ 2.3 | ≈ 55 |  |

### Panel

40 W × 4 sun hours × 0.75 ≈ **120 Wh/day** in the south and centre. A Hà Nội winter gives about 2 sun hours, so ≈ 60 Wh/day, which is just enough. A 20 W panel is not enough.

### Battery

154 Wh ÷ 55 Wh ≈ **2.8 days** with no sun. Do not discharge below 20%, so plan on about 2 days of real reserve.

These are design estimates. Phase 0 measures the real draw with a USB power meter before any panel or battery is bought.

## Wi-Fi to 4G failover

- Use NetworkManager. Give Wi-Fi the lower route metric (preferred) and the 4G interface the higher one, so Linux switches on its own when Wi-Fi goes down.
- "Wi-Fi connected" is not "internet works". A small link monitor pings your bucket endpoint every 30 s. After 3 failures it brings up 4G, and it checks Wi-Fi again every 5 minutes to switch back.
- **Save SIM data:** on 4G send only 640 px JPEG snapshots (≈ 40 KB) and JSON events. Video clips and full-size images wait for Wi-Fi.
- If both links fail, the agent keeps recognising and queues events in SQLite. A local buzzer or relay output can still trigger on a banned match.
- Use a data SIM from Viettel, VinaPhone or MobiFone with a monthly data plan. Disable voice and SMS-based extras.

## Software changes to this repo

Keep `faces.py`, `db.py` and `recognize.py`. The security console stays as the office tool for registering people. The device gets a new headless agent.

| New file | Job |
|---|---|
| `edge/agent.py` | Camera loop. Wake on PIR or motion, detect a face, call `check`, apply a 30 s per-person cooldown, save a snapshot. |
| `edge/uplink.py` | Outbox table in SQLite. Uploads snapshot and JSON to S3, retries with backoff, sends Telegram alerts, never blocks recognition. |
| `edge/netwatch.py` | Link monitor described above. Exposes "which link is active" to the uplink so it can choose snapshot size. |
| `edge/sync.py` | Pulls the people list and the banned list from the cloud, so you can manage the watchlist from the office. |
| `config/gate.yaml` | Camera index, thresholds, cooldown, bucket, Telegram token (from env vars, not the file). |
| `deploy/gate.service` | systemd unit with auto-restart and a hardware watchdog, so a hang reboots the Pi. |

### Verdict rules at the gate

- Known Logged only. Optional silent Telegram message for family or staff arrivals.
- Unknown Snapshot to cloud, normal notification.
- Banned match Immediate alert with snapshot and score. Require two matches in a row above a high threshold before alerting, to cut false alarms.

## Cloud, alerts and data

### Storage

Any S3-compatible bucket works through one library. Cloudflare R2 and Backblaze B2 have free tiers and cheap storage. Layout: `/gate-01/2026/11/23/14-05-33_unknown.jpg` plus a matching `.json`. Add a lifecycle rule that deletes snapshots after 30–90 days.

### Alerts

Telegram bot first: free, instant, works in Vietnam, and supports photos. Zalo OA can be added later if family members do not use Telegram.

### Security

Use a bucket key that can only write to one prefix. Encrypt the disk or at least the face vectors. Keep tokens in environment variables and rotate them if a device is stolen.

## Cheapest option: custom ESP32-S3 board

A custom PCB around an ESP32-S3 module cuts the unit cost from about 6.3 M ₫ to about **1.1 M ₫** (0.75 M ₫ without 4G). It sleeps until a PIR sensor fires, so it uses roughly 1 Wh/day instead of 55. One 18650 pair and a 5 W panel are enough. The price is that the small chip cannot run your current Python recognition, so the heavy part moves to a cheap server.

|  | Pi build (above) | ESP32-S3 custom PCB |
|---|---|---|
| Unit cost | ≈ 6.3 M ₫ | ≈ 1.1 M ₫ with 4G |
| Average power | ≈ 55 Wh/day | ≈ 1 Wh/day (estimate) |
| Solar | 40 W panel, 154 Wh battery | 5 W panel, 2 × 18650 |
| Recognition | On the device, works offline | Face detected on device, crop uploaded, recognised on a server by your existing code |
| Alert delay | Under 1 s | 3–8 s (wake, upload, match) |
| Extra running cost | None | A small server (VPS ≈ 100–200 k ₫/month, or a home PC) |
| Effort | Software only | PCB design, firmware in C/C++ (ESP-IDF), plus the server |

### Parts on the board (≈ VND, assembled, 10 units)

| Part | Pick | ≈ VND |
|---|---|---|
| MCU module | ESP32-S3-WROOM-1 N16R8 (certified module, 8 MB PSRAM) | 180,000 |
| Camera | OV2640 on a 24-pin FPC (OV5640 if you want autofocus) | 60,000 |
| 4G | SIMCom A7670C LTE Cat-1 module, nano-SIM socket, FPC antenna | 325,000 |
| Solar charging | CN3791 charger for a 6 V panel, battery protection, NTC | 45,000 |
| Battery and panel | 2 × 18650 with holder, 6 V 5 W panel | 180,000 |
| Wake sensor and light | AM312 PIR (≈ 12 µA), white LED with MOSFET | 30,000 |
| Power and I/O | 3.3 V buck, USB-C, ESD, fuse, connectors, passives | 70,000 |
| PCB and assembly | 2-layer board from JLCPCB or PCBWay, assembled | 130,000 |
| Enclosure | Small IP65 box, gland, lens window | 80,000 |
| Total | ≈ 1,100,000 |  |

### How it runs

- Deep sleep. The PIR wakes the chip, the camera takes 3–5 frames, on-device face detection keeps the best crop (10–20 KB).
- It tries Wi-Fi for 5 s. If that fails it powers the 4G module, uploads the crop, then powers the module off again.
- The server runs your `recognize.py` on the crop and sends the Telegram alert and the cloud log. The server also holds the people list and the banned list, so the device stores no face data.
- A person who walks past fast may be partly missed in the first second of wake-up. The PIR sees about 5–6 m ahead, which gives the board lead time. Test this early.

### PCB notes for Altium

- Use a certified ESP32-S3 module and keep the antenna end clear of copper and the battery. Do not design the RF part from the bare chip.
- The 4G module pulls peaks of about 2 A. Place 470 µF or more of bulk capacitance next to it, use wide traces, and switch it with a load switch so it is fully off between events.
- Charge Li-ion only between 0 and 45 °C. Put an NTC on the cell and keep the battery in the shaded part of the box, since Vietnamese heat can exceed that inside a closed enclosure.
- Add test pads, a boot and reset button, a debug UART header, and a solar input fuse plus TVS diode.
- Export Gerber, BOM and pick-and-place files, and choose LCSC "basic" parts where you can to keep assembly fees down. Altium is paid software, so if you only have a trial, KiCad produces the same fab files.
- Plan two board spins. The first one usually has at least one mistake.

Selling this as a product needs radio type approval in Vietnam for the 4G and Wi-Fi parts. A certified module helps but does not replace the approval for the finished device. All figures here are my estimates, so confirm them with a first prototype on a breadboard before ordering boards.

## ESP32 build: plan and cost to a 5-unit pilot

About **12 weeks** and **≈ 17 M ₫**, not counting your own time. Most of the money is two rounds of assembled boards, because the first round almost always has a mistake.

1. Phase 1 weeks 1–3
   
   ### Breadboard prototype
   
   ESP32-S3 camera dev board, a 4G dev board (A7670C), PIR, charger and panel. Write the firmware: sleep, PIR wake, face crop, upload, power off 4G. Build the small server that runs `recognize.py` and sends Telegram.
   
   **Pass if:** wake to alert in under 8 s on 4G, average draw under 1.5 Wh/day, and a walking person is caught at 3 m.
2. Phase 2 weeks 3–5
   
   ### Schematic and PCB v1 in Altium
   
   Design from the proven prototype, order 5 assembled boards from JLCPCB or PCBWay (about 5 days to build, 5–10 days shipping).
   
   **Pass if:** design review done against the checklist (power, RF keepout, 4G peak current, battery temperature cutoff).
3. Phase 3 weeks 6–7
   
   ### Bring-up and fixes
   
   Measure real sleep current and 4G peaks, test solar charging in the sun, list every board error.
   
   **Pass if:** sleep current under 200 µA and the board runs 3 days from the battery with no sun.
4. Phase 4 weeks 8–9
   
   ### PCB v2 and enclosures
   
   Fix the errors, order 5 more boards, fit them in IP65 boxes with the panel on a pole bracket.
5. Phase 5 weeks 10–12
   
   ### Field pilot, 3 weeks
   
   Run at your gate and two other sites. Review every alert, tune thresholds, log battery voltage and CPU resets.
   
   **Pass if:** no dead battery, at most 1 false banned alert per week, and missed arrivals under 5%.

### Cost estimate

| Item | Detail | ≈ VND |
|---|---|---|
| Prototype parts | ESP32-S3 camera board, A7670C 4G board, PIR, charger, 18650s, 5 W panel, wires | 1,500,000 |
| Test tools | USB power meter, USB-UART adapter, spare antennas | 500,000 |
| PCB v1 | 5 assembled boards, including setup, stencil, shipping and import | 5,000,000 |
| PCB v2 | 5 assembled boards | 5,500,000 |
| Enclosures and mounting | 5 IP65 boxes, glands, pole brackets, panels | 500,000 |
| Server | Small VPS for 3 months | 450,000 |
| 4G data SIMs | Development and pilot, about 4 months | 600,000 |
| Cloud storage | Free tier is enough for 5 units | 0 |
| Contingency | 20% for a third board spin or broken parts | 2,800,000 |
| Total to a 5-unit pilot | ≈ 16,850,000 |  |

### Per unit after the pilot

≈ 1.1 M ₫ at 10 units. Expect ≈ 0.9–1.0 M ₫ at 100 units from part discounts, before radio approval and enclosure tooling.

### Running cost per month

≈ 100 k ₫ for the SIM, ≈ 0–50 k ₫ for cloud storage, plus the server (≈ 150 k ₫) shared across all units.

Estimates only. Not included: Altium licence, your time, radio type approval if you sell it, and any custom injection-moulded case.

## One-box enclosure for 3D printing

Everything sits in one wedge-shaped box: the solar panel on the sloped top, the camera, motion sensor and LED on the front, and the board and batteries inside. You screw the back plate to the gate post or wall, then the cover slides on and is held by 4 screws from underneath. The wall screws are hidden under the cover, which helps against theft. This is **Rev A**: it has not been printed or fitted yet.

![Side view of the enclosure: 150 mm deep, 120 mm high at the wall, 80 mm at the front, panel tilted 15 degrees](assets/solar-gate-camera-1.svg)

### Size

200 wide × 150 deep × 120 high (80 at the front), in mm. The size is set by the panel, which needs a pocket about 165 × 140 mm.

### Front face

16 mm camera opening with a 20 mm glass or acrylic window disc, a glued-on sun hood, a 12 mm PIR opening on the left and an 8 mm LED opening on the right.

### Inside

Four PCB posts on the front wall, a cradle for a 2 × 18650 holder on the floor, a cable hole under the panel, and a 12 mm hole for an optional vent plug.

### What to order

| Part | File | Print as |
|---|---|---|
| Cover | `cover.stl` | Front face down, 200 × 120 × 150 mm. No supports except the small battery cradle. |
| Back plate | `backplate.stl` | Back face down, 200 × 120 × 21 mm. |
| Lens hood | `lens_hood.stl` | Upright, 28 × 28 × 12 mm. Print 2, one is a spare. |

- **Material:** ASA (best for sun and rain). PETG is the fallback. Do not use PLA, it softens in a hot box.
- **Settings:** 0.2 mm layers, at least 4 perimeters, 30% infill, black or light grey (light grey runs cooler in the sun). Ask for the outside to stay smooth, with no ironing or brim marks on the front.
- **Files and source:** in the repo at `hardware/enclosure/`. `build_enclosure.py` rebuilds all three STL files after you change a size.
- **Hardware to buy with it:** 4 × M3 × 12 screws, 4 × M3 heat-set inserts, 4 × M2.5 self-tapping screws for the board, 4 × wall screws with plugs, 2 mm foam tape or a silicone bead for the seam, neutral-cure silicone for the window, PIR and panel cable, and a 20 mm window disc.

### Assembly order

1. Press the 4 inserts into the shelves on the back plate with a soldering iron.
2. Screw the back plate to the post or wall. Face the panel south, with no shade.
3. Glue the window disc into its recess and the hood around it. Fit the PIR and LED with silicone.
4. Glue the panel into its pocket and pass its cable through the hole. Seal the hole with silicone.
5. Screw the board onto its posts, set the battery holder in its cradle, and connect everything.
6. Put foam tape around the cover rim, slide the cover onto the plate, and fit the 4 screws from underneath.

### Cost of the box, and what is not checked yet

The three parts use about 330 g of ASA. At 2,000–4,000 ₫ per gram that is roughly **0.7–1.3 M ₫** for a one-off print, well above the 80 k ₫ I put in the parts table. Rates differ a lot, so get quotes from two or three services in Vietnam. Before you order, check three sizes against the real parts: the solar panel (the pocket is a guess), the 18650 holder, and the board hole pattern, which is a placeholder until the Altium board exists. The body is closed with no moving parts, so for the first print I suggest only the cover in cheap PETG to test the fit.

## Roadmap

1. Phase 0 week 1
   
   ### Prove the code runs on the Pi
   
   Buy a Pi Zero 2 W, camera and USB power meter. Run the current `check` on it and measure time per face and watts.
   
   **Pass if:** under 1 s per face and under 2 W average. Otherwise move to Pi 4 or add a lighter detector and revisit the power plan.
2. Phase 1 weeks 2–3
   
   ### Edge agent on the bench
   
   Write `agent.py`, `uplink.py` and the Telegram alert. Power from the wall, Wi-Fi only.
   
   **Pass if:** 20 registered people and 5 test "banned" faces give no missed banned match at 2 m, and the outbox survives a pulled network cable.
3. Phase 2 week 4
   
   ### 4G failover
   
   Add the modem and `netwatch.py`.
   
   **Pass if:** switching to 4G takes under 60 s when Wi-Fi is switched off, and returns to Wi-Fi on its own.
4. Phase 3 week 5
   
   ### Solar and enclosure
   
   Panel, MPPT, LiFePO4 battery, buck converter, IP65 box. Mount at the gate at 1.5–1.7 m height, facing the entry path, with the panel on the same pole facing south.
   
   **Pass if:** 7 days outdoors with no reboot, battery never below 30%, and enclosure air temperature below 60 °C at midday.
5. Phase 4 week 6+
   
   ### Field pilot
   
   Run for 2 weeks at your real gate. Review every alert in the console, tune thresholds, and record false alarms per day.
   
   **Pass if:** at most 1 false banned alert per week and no missed test enrolment.

## Risks to handle

| Risk | What happens | Mitigation |
|---|---|---|
| Heat | A sealed box in Vietnamese sun passes 60 °C; the Pi throttles or the SD card fails. | White box, sun hood, panel shading the box, a heatsink. Log CPU temperature to the cloud. |
| Humidity and rain | Condensation and corrosion kill boards within months. | Silica gel pack, conformal coating spray on boards, glands pointing down, drip loops on cables. |
| Backlight and night | Faces turn into silhouettes against a bright street or a dark yard. | Aim the camera away from the sun path, use the white LED, and tune exposure in the camera config. |
| Photo spoofing | Someone holds up a photo of an allowed person. | Keep this as a "welcome" tool, not a door lock. Do not use it to open anything without liveness checking. |
| False banned alerts | A lookalike is flagged and someone confronts an innocent person. | Alerts say "possible match, please review", with the score and both photos. Never act on an alert alone. |
| Theft and tampering | Panel, battery or the whole unit is taken. | Mount high, use security screws, send a "device offline for 15 min" Telegram alert from a cloud check. |
| Lightning | Panel cable carries surges into the controller. | DC surge protector on the panel line and a grounded pole. |

### Legal note for Vietnam

Face data counts as sensitive personal data under Decree 13/2023/NĐ-CP. Put up a visible sign at the gate, get consent from family and staff you register, and keep only the retention you need. Build the banned list from your own incidents, not from police or third-party data. Check the details with a local lawyer before you sell this as a product.

## Decisions I need from you

- Does the gate have any mains power nearby? If yes, solar can become a backup and the cost drops by about 2.2 M ₫.
- Is this for one gate or a product you will sell? A product needs a custom enclosure, a provisioning flow and a fleet dashboard, which adds about 4 more weeks.
- Do alerts only go to you, or to several people or a guard post?
- Which cloud do you already have an account with? That sets the first uploader.
