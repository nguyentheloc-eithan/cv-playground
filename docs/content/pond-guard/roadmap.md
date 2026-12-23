# Roadmap

Six phases. A phase ends when its gate is met, not on a date. Only the recording and trial periods have fixed lengths.

| Phase | Work | Gate |
|---|---|---|
| 0. Read and try | Read key papers in full, repeat the dataset search, film the pond by phone, run experiment A | We know where pose and motion fail on our own clips |
| 1. Camera and data | Fence or cover, camera, 2 weeks of recording, staged clips, labels | Clip targets met and the test set locked |
| 2. App skeleton | RTSP, automatic water finding, clip buffer, web, Telegram, failure reports; works from a video file | Runs 72 hours and recovers from an unplugged network |
| 3. People first | Falls and water entry; experiments B or C if A falls short | "People" targets met on the tuning set |
| 4. Animals, objects, fish | Shared motion branch and classes; experiment D if needed | Second target column met on the tuning set |
| 5. Trial and report | 4 weeks live, test set opened once, report written | Targets met, or the shortfall reported plainly |

## Main risks

| Risk | Effect | Response |
|---|---|---|
| Too many false alarms | People mute the app, and it becomes useless | Only urgent events are loud; false alarms per week is a headline metric |
| Night is much worse | Misses when nobody is outside | Separate night results; add garden lighting if infrared is not enough |
| Too much trust in the camera | Less supervision of children | Fence first; limits stated inside the app |
| Silent failure | No alert and nobody knows | External heartbeat and stream checks |
| Staged data differs from reality | Good scores, poor real use | Continuous recording, live trial, public accident footage as an external test |
| Camera or network exposed | Private video leaks | Local network only, strong password, no open ports |

## Decisions needed from the owner

- [ ] Pond length and width, and fish length: sets resolution and mounting position
- [ ] The computer that runs all day. Proposal: develop on the current Mac, then move to a small always-on machine
- [ ] Who receives alerts, at least two people with one living nearby, and whether Telegram is acceptable
- [ ] Whether young children or older adults use the garden: if yes, choose higher sensitivity and accept more false alarms

## Decisions made

| Date | Decision | Reason |
|---|---|---|
| 2026-12-23 | A fish outside the water is urgent, and events in uploaded videos raise the real alarm at once | Owner's choice: an alert is needed, not only an analysis |
| 2026-12-23 | The pond is found automatically; drawing zones was removed | Owner's choice: uploading a video must be enough, and the camera must work the same way |
| 2026-12-22 | Animals and objects alert only when they go into the water; people also when they fall by the pond | Owner's definition |
| 2026-12-22 | A fish outside the water alerts at once, even on the rim | Owner's choice; accepts more false alarms from splashes |
| 2026-12-22 | Backend in Python with Flask; app in Flutter | Owner's choice; Python has the video and model libraries |
| 2026-12-22 | All camera settings in one `config.json`; the app sees video only through the backend | One place to set up, and the camera password stays off the phones |
| 2026-12-22 | "Things falling into the water" covers people, animals and objects | Owner's definition |
| 2026-12-22 | Large unknown objects are urgent | Missing a child costs far more than a false alarm |
| 2026-12-22 | People events are built first | Life safety |
| 2026-12-22 | Person test clips raised to 60 per event type | The earlier 20% split could not support the 95% claim |
