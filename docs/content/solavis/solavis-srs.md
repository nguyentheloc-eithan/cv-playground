Solavis

Requirements · system and software

# Software requirements specification

What the Solavis system must do: camera, cloud service, apps, security activation and tamper protection, and the architecture rules that keep the later Platform product possible.

- Document ID · SOL-SRS-001
- Version · 0.1 draft
- Date · 23 Nov 2026
- Status · For review
- Audience · Software, firmware, hardware, QA
- Confidentiality · Internal

## 1. Introduction

### 1.1 Purpose

This document states what the Solavis system must do. It is the single source of requirements for the camera firmware, the cloud service, the customer app and the admin console. The hardware design (SOL-HW-001) and the software design (SOL-SW-001) both trace back to the requirement IDs here.

### 1.2 Scope

Solavis is planned as two product lines that share one cloud service:

- **Solavis Camera** (first, the MVP): a solar-powered camera that detects a person at a gate, recognises the face in the cloud, and alerts the owner. Sold as a camera plus a monthly subscription.
- **Solavis Platform** (working name, later): the same software sold on its own. Customers connect cameras they already own, set up streaming, and use our recognition, alerts, plans and apps.

This SRS specifies the Camera MVP in full. It also states the **architecture requirements that the MVP must follow now** (ARCH) so the Platform product does not need a rewrite, and it lists the Platform requirements (BYO) for planning. It does not cover the custom circuit board, which is a later project.

### 1.3 Conventions

- Words: **shall** is a requirement. **should** is a goal that can slip. **may** is optional.
- Priority: M must have for the MVP. S should have for the MVP. L later.
- Verification: **T** test, **D** demonstration, **I** inspection, **A** analysis.
- Numbers marked *target* are goals to be confirmed by measurement. Numbers marked *TBD* have no value yet.

### 1.4 Definitions

| Term | Meaning |
|---|---|
| Camera | The Solavis hardware unit at the gate. |
| Tenant | One customer account. All data belongs to exactly one tenant. |
| Event | One wake-up that produced at least one face crop. |
| Crop | A small image of a detected face, sent from the camera. |
| Verdict | The result of recognition: known, unknown or possible banned match. |
| Watch list | People the customer wants to be warned about. Also called the banned list. |
| Claim code | A code, shown as a QR, that binds a camera to a tenant. |
| Plan state | trial, active, past due, suspended or closed. |
| Entitlement | The limits a plan gives: cameras, people, retention and features. |
| OTA | Over-the-air firmware update. |
| Source | Anything that sends images to the cloud: a Solavis camera, or a third-party camera through an agent. Every source has a type and a list of capabilities. |
| Agent | Solavis software that runs on the customer's own computer or small box, reads their cameras' streams locally, and sends face crops to the cloud. Used by the Platform product. |
| BYO | Bring your own camera, the Platform product. |
| Tamper | Any sign that the camera was moved, turned, covered, opened or removed. |

### 1.5 References

- SOL-HW-001 Solavis hardware engineering specification.
- SOL-SW-001 Solavis software design specification.
- Solavis implementation plan (business and programme view).

## 2. Overall description

### 2.1 Product perspective

```mermaid
flowchart LR
  OWN[Owner] --> APP[Customer app]
  OWN -. alerts .- TG[Telegram]
  CAM[Camera at gate] <-->|HTTPS| CLOUD[Solavis cloud]
  APP <--> CLOUD
  CLOUD --> TG
  STAFF[Solavis staff] --> ADM[Admin console]
  ADM <--> CLOUD
  FAC[Factory operator] --> PROV[Provisioning script]
  PROV --> CLOUD
```

### 2.2 Users

| User | Goal | Skill |
|---|---|---|
| Owner | Know who is at the gate, manage people and the watch list | Non-technical, uses a phone |
| Solavis staff | Run accounts, plans, support and device fleet | Trained, uses the admin console |
| Factory operator | Build, flash, label and test cameras | Trained, uses the provisioning script |
| Installer | Mount the camera and connect it to Wi-Fi | Basic tools, written guide |

### 2.3 Operating environment

- Outdoors in Vietnam: heat, humidity, heavy rain, direct sun, dust.
- Home or business Wi-Fi of varying quality, and Vietnamese 4G LTE networks (Viettel, VinaPhone, MobiFone).
- Cloud: one Linux server for the MVP, S3-compatible storage, Postgres.
- Phones: current Android and iOS browsers that support installable web apps and push.

### 2.4 Constraints

- The MVP uses ready-made boards and parts. No custom circuit board.
- Power is a 1.5 W solar panel and one 18650 cell, so the camera must sleep most of the time.
- The camera cannot run the full recognition model. Recognition runs in the cloud.
- The recognition code reuses the existing repository code, which produces 128-number face vectors.

### 2.5 Assumptions and dependencies

- The selected 4G board has a camera connector, a SIM slot and a usable deep-sleep mode. *To be confirmed on the real board.*
- Customers have Wi-Fi at the gate, or accept 4G with a SIM.
- A third-party cloud (storage and Telegram) stays available and affordable.
- Personal data law requirements are confirmed by counsel before public sale.

## 3. Functional requirements

### 3.1 Camera (DEV)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| DEV-001 | The camera shall wake from deep sleep on a motion signal from the PIR sensor. | M | T |
| DEV-002 | The camera shall wake on a timer every 6 hours to send a heartbeat and refresh its configuration. | M | T |
| DEV-003 | After a motion wake, the camera shall capture 3 to 5 frames and keep the sharpest. | M | T |
| DEV-004 | The camera shall detect whether a face is present. If none, it shall return to sleep without uploading. | M | T |
| DEV-005 | The camera shall limit uploads to one event per cooldown period, default 30 seconds, set by the server. | M | T |
| DEV-006 | The camera shall switch on the white light when the scene is dark during capture. | M | T |
| DEV-007 | The camera shall try to connect to the configured Wi-Fi for up to 5 seconds (server-configurable). | M | T |
| DEV-008 | On the 4G version, if Wi-Fi fails and the plan allows 4G, the camera shall power the modem, connect, and power it off afterwards. | M | T |
| DEV-009 | The camera shall try Wi-Fi first on every wake-up. | M | T |
| DEV-010 | The camera shall fetch its configuration at least every 6 hours, cache it, and obey the plan state in it. | M | T |
| DEV-011 | The camera shall upload each crop through a short-lived upload link and then report the event. | M | T |
| DEV-012 | With no connection, the camera shall keep up to 20 events in flash, drop the oldest first, and send them when a connection returns. | M | T |
| DEV-013 | The camera shall send a heartbeat with battery voltage, board temperature, signal strength, firmware version, reset reason and queue depth. | M | T |
| DEV-014 | The camera shall install a signed firmware update, reject an unsigned one, and roll back if the new version does not confirm itself after start. | M | T |
| DEV-015 | An unconfigured camera shall open a hotspot named Solavis-XXXX with a local page to choose the Wi-Fi network. The hotspot shall also open after a reset-button hold of 10 seconds. | M | D |
| DEV-016 | The camera shall keep its device ID and key in protected storage and shall send the key only as authentication to the Solavis API. | M | I |
| DEV-017 | When the plan state is suspended, the camera shall upload no events, shall sleep 6 hours between checks, and shall keep sending heartbeats. | M | T |
| DEV-018 | Below 3.4 V battery the camera shall disable the white light and cut events to a reduced rate. Below 3.2 V it shall sleep and send one heartbeat a day. | S | T |
| DEV-019 | The camera shall set its clock from the network on each connection and use UTC timestamps. | S | T |
| DEV-020 | The camera should send up to 3 crops per event (the best frames). | S | T |

### 3.2 Recognition (REC)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| REC-001 | The server shall compare each crop only with the face vectors of the camera's own tenant. | M | T |
| REC-002 | The server shall return one verdict per event: known, unknown or possible banned match, with the score and the matched person. | M | T |
| REC-003 | Match thresholds shall be settings, per tenant with defaults. The default values are *TBD* and shall be set from pilot data. | M | A |
| REC-004 | A possible banned match shall need at least 2 of the event's crops to match the same person above the banned threshold, or a single crop above a higher threshold. | M | T |
| REC-005 | The server shall reject low-quality crops (face narrower than 80 pixels, or too blurry). They are logged with no alert. | M | T |
| REC-006 | The owner shall be able to confirm or dismiss each verdict. The decision is stored. | M | D |
| REC-007 | Registering a person shall need at least 3 photos that pass the quality check. | S | D |
| REC-008 | Spoof detection (photo or screen held up to the camera). | L | T |

### 3.3 Customer app (APP)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| APP-001 | The owner shall sign in with a one-time code sent to a phone number or email. There are no passwords. | M | T |
| APP-002 | The owner shall claim a camera by scanning its QR or typing its claim code. | M | T |
| APP-003 | The owner shall register a person with a name, photos, a kind (allowed or watch list) and a consent confirmation. The system records who confirmed and when. | M | T |
| APP-004 | The owner shall be able to edit, disable and delete a person. Deleting erases photos and face vectors within 24 hours. | M | T |
| APP-005 | The app shall show an event feed with photo, time, camera and verdict, filtered by date, verdict and person. | M | D |
| APP-006 | The app shall let the owner review an event: confirm or dismiss, with a note. | M | D |
| APP-007 | The app shall show each camera's status: online or offline, battery, signal, firmware and last seen. | M | D |
| APP-008 | The app shall show the plan, its state and usage against each limit. | M | D |
| APP-009 | The app shall install on a phone and deliver push alerts. | M | T |
| APP-010 | The owner shall link a Telegram chat with a one-time code. | M | T |
| APP-011 | The owner should set which verdicts alert, and quiet hours. | S | D |
| APP-012 | The owner shall be able to export all their data and delete their account. | M | T |
| APP-013 | The app shall be available in Vietnamese and English, with Vietnamese as default. | M | I |
| APP-014 | The app shall offer a printable gate notice sign that says face recognition is in use. | M | I |
| APP-015 | Several users per account with roles. | L | D |
| APP-016 | The app shall guide arming: mount the camera, check the view, press Arm. It shall show each camera's security state (mounting, armed, service, locked). | M | D |
| APP-017 | The app shall let the owner unlock a locked camera with a second one-time code, open and end a service window, turn recovery mode on or off, mark a camera stolen, and release it to a new owner. | M | T |
| APP-018 | The app shall show tamper alerts with the photo, the type (moved, turned, covered, removed, relocated, offline) and the time. | M | D |

### 3.4 Alerts (ALR)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| ALR-001 | The server shall send an alert within 3 seconds of the verdict, on every channel the owner enabled. | M | T |
| ALR-002 | An alert shall include the camera name, time, verdict, a thumbnail and a link to the event. | M | I |
| ALR-003 | An alert for a watch list match shall say "possible match" and never state it as a fact. | M | I |
| ALR-004 | The server shall alert the owner when a camera is silent for more than 12 hours or its battery is below 25%. | M | T |
| ALR-005 | The server should limit alerts per camera (10 a minute) and send a digest above that. | S | T |
| ALR-006 | Zalo notifications. | L | T |

### 3.5 Admin console (ADM)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| ADM-001 | Admin accounts shall use two-factor sign-in. | M | I |
| ADM-002 | Staff shall search tenants and devices and see their state. | M | D |
| ADM-003 | Staff shall suspend and reactivate a tenant. A camera shall obey by its next wake-up. | M | T |
| ADM-004 | Staff shall revoke a device key. | M | T |
| ADM-005 | Staff shall export and delete all data of a tenant. | M | T |
| ADM-006 | Staff shall give a reason before opening customer photos. Every access is recorded in the audit log. | M | T |
| ADM-007 | Staff shall register new cameras in inventory with serial number and claim code. | M | T |
| ADM-008 | Staff shall edit plans and limits without a code release. | M | D |
| ADM-009 | Staff shall record a payment and extend a subscription period. | M | D |
| ADM-010 | Staff should see fleet health: offline cameras, low battery, firmware versions. | S | D |
| ADM-011 | Staff should release firmware to a percentage of cameras first. | S | T |

### 3.6 Subscriptions (SUB)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| SUB-001 | Plan limits (cameras, people, retention days, watch list, 4G, alert channels) shall be stored as data, not in firmware. | M | I |
| SUB-002 | A tenant shall be in one of five states: trial, active, past due, suspended, closed. | M | T |
| SUB-003 | Claiming the first camera shall start a 14-day trial. | M | T |
| SUB-004 | The server shall check limits and state on every request. A modified camera shall not get around them. | M | T |
| SUB-005 | Past due shall last 7 days, then suspended. A tenant suspended for 30 days becomes closed, after an export is offered. Closed tenants' data is deleted. | M | T |
| SUB-006 | A daily job shall delete photos older than the plan's retention. | M | T |
| SUB-007 | Automatic payment and renewal. | L | D |

### 3.7 Secure activation and tamper protection (TAM)

A camera at a gate can be turned, covered, carried to another corner or stolen. The camera therefore ships **unarmed**, is **armed** by its owner at the final position, and then raises an alert and **locks itself** when anything suggests it was touched. Detection is layered, because no single sensor catches every case.

```mermaid
stateDiagram-v2
  [*] --> Unclaimed
  Unclaimed --> Mounting: owner claims camera
  Mounting --> Armed: owner presses Arm at final position
  Armed --> Service: owner opens a service window
  Service --> Armed: window ends or owner ends it
  Armed --> Locked: tamper detected
  Locked --> Mounting: owner unlocks with step-up check
  Armed --> Revoked: owner marks stolen
  Locked --> Revoked: owner marks stolen
  Armed --> Unclaimed: owner releases camera
```

### Arming

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| TAM-001 | A new camera shall be unarmed. It shall arm only after the owner has claimed it and pressed Arm in the app at the final mounting position. | M | T |
| TAM-002 | Arming shall record a baseline: tilt (from the accelerometer), heading (from the compass, if fitted), a low-resolution reference image of the view, the Wi-Fi network fingerprint, and the position (if the board has satellite positioning). | M | T |
| TAM-003 | Mounting mode shall end after 60 minutes if the owner has not armed the camera. The camera then sleeps and sends only heartbeats until armed. | M | T |

### Detection

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| TAM-010 | **Moved.** An accelerometer interrupt shall wake the camera. Movement lasting 2 seconds or more, or a tilt change of 8° or more from the baseline (both server-set), shall count as tamper. | M | T |
| TAM-011 | **Turned.** A heading change of 15° or more from the baseline shall count as tamper. A tilt sensor alone cannot see a pure left-right turn, so this needs a compass. | S | T |
| TAM-012 | **View changed or covered.** After any motion interrupt, and at every check-in, the camera shall send a small grayscale frame. The server shall compare it with the baseline and raise tamper when the view differs beyond a threshold, or stays dark or blocked for 5 minutes or more. | M | T |
| TAM-013 | **Removed or opened.** A magnet-and-reed switch shall detect the cover separating from the back plate and raise tamper. | M | T |
| TAM-014 | **Knocks.** A shock below the tamper level shall be logged with a photo. Three or more within 10 minutes shall send a warning without locking. | M | T |
| TAM-015 | **Gone quiet.** An armed camera shall check in every 15 minutes on Wi-Fi, or every 60 minutes on 4G only. The server shall raise "offline while armed" after two missed check-ins. | M | T |
| TAM-016 | **Relocated.** If the baseline Wi-Fi network is no longer seen, or the position moved more than 50 m, the camera shall report tamper. | S | T |

### Response

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| TAM-020 | On tamper the camera shall first take a photo, even with no face in view, then send a tamper alert with the photo, the type, the time, the battery level and the position if known. It shall use the best link available and retry until delivered. | M | T |
| TAM-021 | Next the camera shall **lock**: stop all recognition events, turn off the light, drop the customer Wi-Fi and data session, and sleep. It may wake only to send beacons allowed by TAM-024. | M | T |
| TAM-022 | The lock shall be stored in the camera's flash and on the server. A reboot, power loss or Wi-Fi reset shall not clear it. | M | T |
| TAM-023 | The server shall refuse every request from a locked camera except tamper beacons and unlock checks. | M | T |
| TAM-024 | If the owner turned on **recovery mode**, a locked camera shall send a minimal beacon each hour (battery, signal, position if known) until the battery is low. Recovery mode is off by default. | S | T |
| TAM-025 | The owner shall be alerted at once on every enabled channel with high severity. The alert shall repeat after 15 minutes until the owner acknowledges it. | M | T |

### Unlock, service and ownership

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| TAM-030 | Only the signed-in owner shall be able to unlock a camera, after a second confirmation (a fresh one-time code). | M | T |
| TAM-031 | An unlocked camera shall return to mounting mode and must be armed again, which records a new baseline. | M | T |
| TAM-032 | The owner shall be able to open a **service window** of 15 to 120 minutes (cleaning, battery swap) in which tamper is ignored. The owner is alerted when it starts and ends. It ends on its own. | M | T |
| TAM-033 | The owner shall be able to mark a camera **stolen**. Its key is then revoked for good. | M | T |
| TAM-034 | The owner shall be able to **release** a camera for a new owner. It becomes unclaimed with a new claim code. | M | T |
| TAM-035 | Staff shall unlock a camera only on the owner's verified request. The request and the action are written to the audit log. | M | I |

### Resistance to bypass

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| TAM-040 | The tamper state, baseline and thresholds shall be controlled by the server. The camera applies them, and the server also checks the view and the check-ins itself. | M | T |
| TAM-041 | Pressing the reset button or opening the Wi-Fi hotspot while armed shall count as tamper. | M | T |
| TAM-042 | A locked or stolen camera shall be of no use to a thief for reaching customer data. It holds none, and its key no longer works. | M | I |
| TAM-043 | Secure boot and flash encryption, so a thief cannot re-flash the board and remove the lock logic. | L | I |

### What tamper detection cannot do

It cannot stop a theft. It raises the alert, takes a photo and makes the camera useless to the thief. Someone who jams Wi-Fi and 4G at the same time can delay the alert. The camera keeps trying, and the server raises "offline while armed" when check-ins stop. A thief can still re-use the bare hardware for their own purposes until secure boot is enabled. Wind, birds and slamming gates can cause false alarms, so the thresholds must be tuned in the pilot.

### 3.8 Architecture now, Platform product later (ARCH, BYO)

The second product sells the software alone. A customer adds any camera they own, sets up streaming, and uses Solavis recognition, alerts, plans and apps. The Camera MVP must be built so this needs new components, not a rewrite. The ARCH items below are **MVP work**. The BYO items are later.

### Design now (MVP)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| ARCH-001 | The recognition service shall accept crops from any source type through one input contract: image, source ID, time, optional quality hints. It shall not depend on how the crop was produced. | M | I |
| ARCH-002 | The data model shall describe every camera as a **source** with a type (`solavis_cam` now; `agent_rtsp`, `agent_onvif` later) and a list of capabilities (for example pir, imu, reed, night_light, ota). | M | I |
| ARCH-003 | Plans shall limit sources by count and by allowed type. | M | T |
| ARCH-004 | Usage (events and bytes) shall be counted per source per month, so per-channel billing can be added without a schema change. | M | T |
| ARCH-005 | Apps and the API shall show only the features a source's capabilities support (for example tamper sensors appear only on Solavis cameras). | S | D |
| ARCH-006 | The recognition code shall live in a separate library with no web or device code in it, so the same code can run in the cloud and, later, in an on-site agent. | M | I |
| ARCH-007 | The device API shall be versioned (`/v1`) and shall be the only way any source talks to the cloud. No source type shall get a private path to the database or storage. | M | I |

### Platform product (later)

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| BYO-001 | A customer shall add a third-party camera by RTSP address or by ONVIF discovery, through an on-site agent. | L | D |
| BYO-002 | The agent shall run on Linux, Windows and Docker, including a Raspberry Pi or a small PC. It shall need no inbound network port. | L | T |
| BYO-003 | The agent shall read the stream locally, find faces on the local machine, and send only face crops through the same device API as a Solavis camera. | L | T |
| BYO-004 | The agent shall register with a one-time code and then use its own key, which can be revoked. | L | T |
| BYO-005 | The agent shall report per-camera status in its heartbeat: stream up or down, frame rate, resolution, last frame time. | L | T |
| BYO-006 | The agent shall update itself with signed updates and report its version. | L | T |
| BYO-007 | One agent on a small PC shall handle at least 8 streams. *Target, to be benchmarked.* | L | T |
| BYO-008 | Plans and billing shall work per channel (per camera source) as well as per account. | L | T |
| BYO-009 | Third-party sources shall get the view-changed and gone-quiet checks (TAM-012, TAM-015). Motion and removal sensors do not apply. | L | T |
| BYO-010 | Camera passwords for third-party cameras shall be stored only on the agent's machine and never sent to the cloud. | L | I |
| BYO-011 | The product shall publish a list of tested camera models and stream formats (H.264 and H.265 over RTSP, ONVIF Profile S or T). | L | I |
| BYO-012 | The cloud shall not pull streams from customer networks. Customers shall not have to open ports. | L | I |
| BYO-013 | A self-hosted edition with a licence server may be offered to customers who will not use the cloud. | L | D |

### Why an on-site agent

Pulling video from a customer's home or shop network into our cloud would need open ports, large video bandwidth, and storage of far more footage. An agent on the customer's side does the heavy work locally and sends only small face crops, the same thing a Solavis camera sends. The cloud stays the same for both products.

## 4. External interface requirements

| Interface | Requirement |
|---|---|
| User interface | Customer app and admin console are web apps. The customer app works on a 360 px wide phone screen. Text is Vietnamese or English. |
| Camera to cloud | HTTPS with TLS 1.2 or higher, JSON bodies, bearer token per camera, timestamp and nonce on each request. Crops are uploaded by HTTPS PUT to a short-lived link. |
| Camera hardware | Camera sensor over its parallel interface, PIR as a wake input, accelerometer (and optional compass) over I2C with an interrupt line, reed switch as a wake input, light by a GPIO output, battery voltage by an analogue input, modem over its serial or USB link. Details in SOL-HW-001. |
| Object storage | S3-compatible API. Cameras have no storage credentials. |
| Telegram | Telegram Bot API for outbound messages and the link command. |
| Phone push | Web Push with VAPID keys. |
| Database | Postgres with a vector extension. Row-level security by tenant. |

## 5. Non-functional requirements

### 5.1 Performance and capacity

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| PERF-001 | Median time from motion to alert shall be 5 seconds or less on Wi-Fi and 8 seconds or less on 4G. *Target.* | M | T |
| PERF-002 | Server recognition shall take 500 ms or less at the 95th percentile for a tenant with up to 500 people. | M | T |
| PERF-003 | The camera config call shall answer in 300 ms or less at the 95th percentile. | M | T |
| PERF-004 | The system shall handle 1,000 cameras at 100 events a day each (about 1.2 events a second on average, 10 a second at peak). | S | T |

### 5.2 Power

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| PWR-001 | The 4G camera shall use 1.5 Wh a day or less at 50 events a day. *Target.* | M | T |
| PWR-002 | With a full battery at 25 °C and no sun, the camera shall run for 7 days or more. | M | T |
| PWR-003 | Sleep current shall be 1 mA or less on the ready-made board. A later custom board shall reach 200 µA or less. | S | T |

### 5.3 Reliability and availability

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| REL-001 | At least 98% of expected heartbeats shall arrive over any 7 days. | M | T |
| REL-002 | The cloud service shall be available 99.5% of each month. | S | A |
| REL-003 | An event accepted by the API shall not be lost. Daily backups, recovery point 24 hours, recovery time 4 hours. | M | A |
| REL-004 | A camera that crashes shall restart itself and report the reset reason. | M | T |

### 5.4 Environment

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| ENV-001 | The camera shall work outdoors from 5 to 45 °C ambient. The board shall stay at or below 60 °C. Battery charging shall stop outside 0 to 45 °C. | M | T |
| ENV-002 | The enclosure shall stop rain from any direction. The goal is the IPX4 level. No rating is claimed until tested. | M | T |
| ENV-003 | The enclosure material shall resist sunlight (UV-stable). | M | I |

### 5.5 Security

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| SEC-001 | All network traffic shall use TLS 1.2 or higher. | M | T |
| SEC-002 | Each camera shall have its own key. The server stores only a hash of it. The key can be revoked. | M | I |
| SEC-003 | Upload links shall expire in 5 minutes or less, work once, and be limited to one tenant and camera. | M | T |
| SEC-004 | The database shall enforce tenant separation with row-level security. Automatic tests shall try to cross tenants and fail. | M | T |
| SEC-005 | Face vectors shall be encrypted at rest with a per-tenant key. | M | I |
| SEC-006 | Cameras shall accept only signed firmware. | M | T |
| SEC-007 | The API shall rate-limit requests and reject replayed ones. | M | T |
| SEC-008 | No shared secret shall be present in the firmware image. | M | I |
| SEC-009 | Secure boot and flash encryption shall be on before volume sales. | L | I |

### 5.6 Privacy and compliance

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| PRV-001 | The system shall record consent for every registered person. | M | T |
| PRV-002 | Deletion on request shall complete within 30 days, with backups clearing 35 days after. | M | T |
| PRV-003 | Data export shall be machine-readable (JSON) with the images. | M | T |
| PRV-004 | The terms of use shall forbid use of police or third-party criminal data in watch lists, and shall say the owner is responsible for their lists. | M | I |
| PRV-005 | Staff access to customer data shall be limited to roles that need it. | M | I |
| COM-001 | The finished camera shall have Vietnamese radio type approval before public sale. | L | I |
| COM-002 | The service shall meet Vietnamese personal data law, as confirmed by counsel, before public sale. | L | I |

### 5.7 Usability, maintenance and scale

| ID | Requirement | Pri | Ver |
|---|---|---|---|
| USE-001 | A non-technical owner shall finish set-up (Wi-Fi, claim, first person) in 10 minutes or less. | M | D |
| MNT-001 | Settings that may change (thresholds, cooldown, plan rules) shall come from the server so they need no firmware update. | M | I |
| MNT-002 | The system shall log errors and expose health metrics for the API, queue and camera fleet. | M | I |
| SCL-001 | The API shall be stateless and the recognition workers shall scale by adding processes. | S | A |

## 6. Data requirements

| Data | Held by | Retention | Notes |
|---|---|---|---|
| Face photos of registered people | Cloud storage | Until the owner deletes | Per-tenant path |
| Face vectors | Database, encrypted | Until the owner deletes | Per-tenant key |
| Event crops | Cloud storage | Plan retention (7, 30 or 90 days) | Deleted by a daily job |
| Event records (without photo) | Database | Plan retention | Verdict, score, time, review |
| Camera telemetry | Database | 90 days | Heartbeats |
| Consent records | Database | For as long as the person is registered, plus 3 years *(TBD with counsel)* | Who, when, which person |
| Audit log | Database | 2 years *(TBD with counsel)* | Staff access to customer data |
| Camera secrets | Camera (key), server (hash) | Until revoked | Never in logs |

## 7. Verification and traceability

| Requirement group | Verified by |
|---|---|
| DEV-001 to DEV-020 | Firmware bench tests and field tests, SOL-SW-001 section 10 and SOL-HW-001 section 10 |
| REC-001 to REC-008 | Recognition accuracy test and tenant isolation test, SOL-SW-001 section 10 |
| APP, ALR, ADM, SUB | End-to-end scenario tests and demonstrations, SOL-SW-001 section 10 |
| PERF, REL | Latency and load tests, SOL-SW-001 section 10 |
| PWR, ENV | Power, heat and water tests, SOL-HW-001 section 10 |
| SEC, PRV, COM | Security tests, inspections and legal review |

### Pilot acceptance

The MVP is accepted when every **M** requirement passes its verification, with these pilot results: recognition correct on at least 90% of the test set, at most 1 false watch list alert per camera per week, no dead battery in the pilot, and at least 3 of 5 pilot users agree to pay.

## 8. Open issues

| Issue | Affects | Owner |
|---|---|---|
| Confirm the exact 4G board, its deep-sleep current, and whether it charges from solar | DEV, PWR, HW | Hardware |
| Choose the on-camera face detector and measure its time and memory use | DEV-004, PERF-001 | Firmware |
| Set default match thresholds from pilot data | REC-003, REC-004 | Software |
| Retention periods for consent and audit records | PRV, Data | Counsel |
| SIM policy: included, customer-paid, or Wi-Fi only | DEV-008, SUB-001 | Business |
| Reset button access in the enclosure (the Rev B enclosure has none) | DEV-015 | Hardware |
| Radio type approval route and cost | COM-001 | Business |
| Tamper thresholds (tilt, heading, view difference, knock count) tuned against wind, birds and gate slams | TAM-010 to TAM-014 | Firmware, software |
| Whether the chosen board has satellite positioning and what it costs in power | TAM-002, TAM-016, TAM-024 | Hardware |
| Enclosure Rev C: magnet pocket in the back plate and reed holder in the cover, plus access to the reset button | TAM-013, TAM-041 | Hardware |
| Power cost of 15-minute armed check-ins on Wi-Fi and hourly on 4G | TAM-015, PWR-001 | Hardware |
