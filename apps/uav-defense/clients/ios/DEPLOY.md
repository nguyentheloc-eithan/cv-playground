# Deploy: put UAV Defense on your iPhone

This version needs **no server and costs nothing**. The models run on the phone. You install the app from your Mac
with a free Apple Account, and GitHub builds and tests it on each change.

| What | Where | Cost |
|---|---|---|
| The app on your phone | Your Mac, Xcode, a free Apple Account | Free. The app stops opening after 7 days; reinstall (step 7). |
| Source code | This GitHub repo (public) | Free |
| Build and test check | GitHub Actions, `.github/workflows/ios-app.yml` | Free: GitHub's standard runners, macOS included, cost nothing on public repos. Runs only when the app changes. |
| Model files | Rebuilt on any Mac from pinned, hash-checked downloads (step 2) | Free |

Steps 1 to 4 are done once. After that, installing is one command (step 5).

---

## Before you start
- A Mac with Xcode 16 or newer (this Mac has Xcode 27.3).
- Your **iPhone 15 Pro** with iOS 17 or newer, and a **USB-C cable** (the iPhone 15 Pro has a USB-C port).
- An Apple Account (the Apple ID you use on the iPhone works).
- The Python environment in `cores/object-detection/.venv` (already set up on this Mac).

---

## Step 1. Add your Apple Account to Xcode (once)
1. Open Xcode.
2. Menu **Xcode > Settings… > Accounts**.
3. Click **+** at the bottom left, choose **Apple Account**, sign in.
4. Your account now shows a team named **"Your Name (Personal Team)"**. That is the free team.
5. Select that team, click **Manage Certificates…**, click **+**, choose **Apple Development**, then **Done**.
   This creates the certificate the app is signed with.

## Step 2. Build the models (once, and after each model change)
From the repo root:
```bash
cd cores/object-detection
.venv/bin/pip install -r training/requirements-coreml.txt
.venv/bin/python training/fetch_pretrained.py                                          # drone model
.venv/bin/python training/fetch_pretrained.py --config configs/pretrained_everyday.yaml  # objects, Accurate
.venv/bin/python training/fetch_pretrained.py --config configs/pretrained_wide.yaml      # objects, Wide
.venv/bin/python training/export_coreml.py       # about 1 minute
cd ../../apps/uav-defense/clients/ios
scripts/copy_models.sh
```
You should see `copied Drone.mlpackage (9.4M)`, `copied Everyday.mlpackage (9.4M)` and `copied Wide.mlpackage (9.5M)`.

## Step 3. Set your signing values (once)
1. Find your **Team ID**, the 10 characters after `OU=`:
   ```bash
   security find-certificate -a -c "Apple Development" -p | openssl x509 -noout -subject
   ```
   Example output: `subject=UID=…, CN=Apple Development: you@example.com (Q1W2E3R4T5), OU=ABCDE12345, O=…`
   Here the Team ID is `ABCDE12345`. The code in brackets after your email is **not** the Team ID.
2. Create your signing file:
   ```bash
   cd apps/uav-defense/clients/ios
   cp Config/Signing.example.xcconfig Config/Signing.local.xcconfig
   ```
3. Edit `Config/Signing.local.xcconfig`:
   ```
   BUNDLE_ID_PREFIX = com.yourname        // anything unique to you, lowercase, e.g. com.nguyenloc
   DEVELOPMENT_TEAM = ABCDE12345          // your Team ID from step 3.1
   ```
   The app's ID becomes `com.yourname.uavdefense.mobile`. App IDs are global across all Apple Accounts, so if Xcode
   says the ID is taken, change the prefix. This file is ignored by Git.

## Step 4. Connect the iPhone and turn on Developer Mode (once)
1. Unlock the iPhone and connect it to the Mac with the USB-C cable.
2. On the iPhone, **Trust This Computer?** appears: tap **Trust** and enter your passcode.
3. Open Xcode, menu **Window > Devices and Simulators**. Your iPhone appears on the left. The first time, Xcode
   prepares the phone (copies debug files); wait until it finishes, it can take a few minutes.
4. On the iPhone: **Settings > Privacy & Security > Developer Mode** (at the very bottom) > turn it **on** >
   **Restart**. After the restart, unlock it and tap **Turn On**, then enter your passcode.
   The Developer Mode option only appears after the iPhone has been connected to Xcode (step 4.3).

## Step 5. Install and open the app
Pick one way. Either one works; the script is faster from the second time on.

**A. With Xcode**
1. `open apps/uav-defense/clients/ios/UAVDefenseMobile.xcodeproj`
2. At the top of the window, the scheme is **UAVDefenseMobile**. Click the device next to it and choose your iPhone.
3. Click the blue project icon, target **UAVDefenseMobile**, tab **Signing & Capabilities**: "Automatically manage
   signing" is on and Team shows your Personal Team (from step 3). No red errors.
4. Press **⌘R** (Product > Run).

**B. With the script**
```bash
cd apps/uav-defense/clients/ios
scripts/install_on_iphone.sh
```
It builds the app signed with your account, installs it and opens it.

**The first time only**, iOS refuses to open an app from a new developer ("Untrusted Developer"):
1. On the iPhone: **Settings > General > VPN & Device Management**.
2. Under **Developer App**, tap your Apple Account, then **Trust "…"** and **Trust** again. The phone needs internet
   for this.
3. Open **UAV Defense** from the Home Screen (or run step 5 again).

When the app opens it asks for the camera: tap **Allow**. The first launch after an install shows
"Loading models…" for a few seconds while iOS prepares the models for the Neural Engine.

## Step 6. Test it
1. **Everyday objects.** Walk around and point at a cup, laptop, bottle, phone, keyboard, chair, a person.
   Cyan boxes with names and confidence appear. The top strip says **Clear**. In Settings (the sliders button),
   **Object model** switches between **Accurate** (80 common kinds, right more often) and **Wide** (365 kinds,
   such as sneakers, glasses, helmet, street lights; wrong more often).
2. **Drone on the laptop.** On the laptop, play a drone video full screen (for example an Anti-UAV clip from our
   evaluation data, or any drone video). Hold the phone 30 to 50 cm away so the laptop screen fills most of the view.
   - A red **DRONE nn%** box appears and the top strip shows **Possible drone**.
   - When the drone has stayed in view for about half a second: **ALERT**. Pulsing red border, red
     **DRONE DETECTED** banner, siren and vibration.
   - Hold the phone steady. While it turns fast, a yellow **Hold steady** sign shows and frames do not count
     towards the alarm (blurred frames give false drone boxes).
3. **Acknowledge.** Tap **Acknowledge**: the siren and vibration stop, a thin red border and the banner stay. Point
   away from the drone: 3 seconds later the app returns to **Clear**.
4. **Drone leaves without Acknowledge.** Raise the alarm again, then point away and wait: 5 seconds after the last
   sighting the siren stops and the banner changes to **Drone out of view** with the times. Tap **Dismiss**.
5. **Leave the app.** With the alarm on, go to the Home Screen: the siren stops at once. Come back: the scan starts
   fresh.
6. **No false alarm.** Wave the phone over the keyboard and desk, and play a video of birds or airplanes: no alarm.
   Birds and airplanes get orange boxes.
7. **Speed.** Read the top strip, for example `30 fps · drone 18 ms · objects 5 ms`, and send it to me. It goes into
   `cores/object-detection/models/benchmarks/`.

If the drone is not found: tap **1×** to switch to **2×** zoom or move closer (drones under about 20 pixels across
are mostly missed), turn the laptop brightness up and avoid reflections on its screen. In settings (the sliders
icon) you can lower the confidence to 30%, which finds more but also alarms more on birds.

## Step 7. Every 7 days: reinstall
With a free Apple Account the app stops opening 7 days after it was installed. Connect the iPhone and run step 5
again (`scripts/install_on_iphone.sh`). Settings are kept.

## Update the app or the models
- **Code changed:** run step 5 again.
- **New model** (our own trained model, see `cores/object-detection/TRAINING.md`, or a different input size in
  `configs/export_coreml.yaml`): step 2, then step 5. Record the new model's scores in
  `cores/object-detection/models/benchmarks/` first.

## GitHub check (free)
`.github/workflows/ios-app.yml` builds the app, runs the tests in the Simulator and compiles it for iPhone whenever
something under `apps/uav-defense/clients/ios/` changes on a pull request or on `main`. It needs no secrets and
does not sign anything. Model files are not in Git, so the 3 model tests are skipped there; `scripts/test.sh`
runs all 29 on your Mac. It starts working once you push the workflow file. See the run time of the first run
in the repo's **Actions** tab. If the repo is ever made private, macOS minutes count about 10 times faster
than Linux against the free plan's allowance.

## What I need from you so I can deploy for you
1. Step 1 done (your Apple Account in Xcode, with an Apple Development certificate). I cannot sign in for you.
2. Your bundle ID prefix (for example `com.nguyenloc`). I can read the Team ID from the certificate and write
   `Config/Signing.local.xcconfig`.
3. The iPhone connected by cable and unlocked, with Developer Mode on (step 4).

Then I run `scripts/install_on_iphone.sh`. The only taps on the phone are the first-time **Trust** in step 5 and
**Allow** for the camera.

## Later, not needed for this version
- **TestFlight or the App Store** (install without a cable, no 7-day limit, share with testers): needs the paid
  Apple Developer Program. Check the current price on Apple's site.
- **Alert history server** (save each alarm with a photo and time, view them on the web dashboard): Oracle Cloud
  Always Free (Arm VM) with PocketBase, and Cloudflare R2 for photos. The free limits are in the plan doc.
- **Detection on a server** is not planned: a free server has no GPU and would be much slower than the phone.

## Troubleshooting
| Message or problem | Fix |
|---|---|
| "Untrusted Developer" when opening | Step 5, first time only: trust your Apple Account on the iPhone. |
| "Developer Mode disabled" / Xcode cannot run on the phone | Step 4.4. |
| "Failed to register bundle identifier" / "cannot be registered" | The ID is taken: change `BUNDLE_ID_PREFIX` (step 3). |
| "No paired iPhone found" (script) | Connect by cable, unlock, tap Trust. Check `xcrun devicectl list devices`. |
| "No signing certificate" / "No account for team" | Step 1 (Manage Certificates > + > Apple Development), and the Team ID in step 3. |
| "maximum number of apps for free development profiles" | A free account can have only a few apps on one phone. Delete another app you installed from Xcode. |
| The app opened before, now it doesn't | The 7-day limit: step 7. |
| "Missing from the app: Drone.mlpackage …" on screen | Step 2 (`scripts/copy_models.sh`), then step 5. |
| "Camera access is off" | Tap **Open Settings** in the app and turn Camera on (iOS 18 and later: Settings > Apps > UAV Defense; iOS 17: Settings > UAV Defense). |
| No sound with the alarm | Check **Alarm sound** in the app's settings and the phone volume. Vibration always runs. |
