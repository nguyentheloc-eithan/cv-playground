# Pond Guard

Watches a garden pond through one IP camera and raises an alarm when a person falls, or when a person, animal or object
goes into the water, or a fish leaves the water. Research and design: [docs](../../docs/content/pond-guard/overview.md).

> A second layer of protection only. It can miss an accident. Keep the fence or cover, and keep watching children.

```
uploaded video --website--+
                          +--> backend (Flask, 8320) --HTTP--> pose engine (8500), object engine (8301)
IP camera ------RTSP------+         |
                                    +--> website, Flutter app, Telegram, siren
```
A video and the camera go through the same engines, motion detection and rules. Only the source of the frames differs.

## Run
```bash
cd apps/pond-guard
./setup.sh            # once: installs everything
./run.sh              # start; works without a camera
./run.sh check        # with a camera: test config.json and the stream; saves data/check.jpg
./run.sh --demo       # play a drawn video as if it were the camera
```
It prints a link to the **website**, and the **address** and **token** for the app (phone on the same network).

## Website: test with a video
Open the printed link and upload an MP4 or MOV. That is all: analysis starts by itself. The result is the video with
people, fish, objects and the water outlined, and a list of events to jump to.

**Something found in a video raises the real alarm while the video is still being read**: for people a red
full-screen alert with a siren until accepted, the app's alarm, and Telegram and the siren when they are configured; for
fish, objects and faults a card with one chime. The alert names the video. Browsers
allow sound only after you have clicked somewhere on the page.
Videos are kept in `data/videos/` until you delete them on the website.

The water is found automatically; there is nothing to draw. Without water in the picture only falls are checked. When
the camera moves, shakes or the video has cuts, people, fish and animals are still checked, but falling objects are not,
because that needs a still background. Never act out a fall into water; use a mannequin or objects.

## Teach the system
The **Teach the system** tab of the website, six steps for everything the owner provides. It is all kept in `data/`, on this computer.

| Step | What | What it does today |
|---|---|---|
| 1, 2 | Who uses the garden, the pond, fence or net | Kept in `data/profile.json` for choosing tests and rules; nothing reads it automatically yet |
| 3 | Practice videos, and what really happened in each | They become the test set. They never sound the alarm |
| 4 | Score and sensitivity | Caught, missed, false alarms, slowest alarm. *Cautious* changes four `rules` |
| 5, 6 | Telegram, siren, camera | Written to `config.json`; tokens and passwords are never shown again |

Every second clip of a kind is set aside as an **exam**: never tune on it. `./run.sh report` prints everything as JSON.
It contains names and notes about the family, so do not share it.

## When the camera arrives
Fill in step 6 on the website, or `camera.*` in `config.json`, then `./run.sh check`.

## App (`clients/mobile`, Flutter: iPhone, Android, macOS)
```bash
cd clients/mobile
flutter run --release -d macos                   # on this Mac
flutter run --release                            # on a phone connected by cable
flutter build apk --release                      # Android file to install by hand
```
iPhone: copy `ios/Signing.example.xcconfig` to `ios/Signing.local.xcconfig` and set your team. With a free Apple account
the app must be installed again every 7 days.

The pond is found automatically a few seconds after the camera starts, and looked for again every minute.

- **Ao**: the live picture and whether the pond is being watched right now.
- **Video**: choose a video from the phone, follow the analysis and play the result.
- **Sự kiện**: everything reported, with pictures. Mark each one right or wrong.
- Someone in danger fills the screen in red and rings until answered. Fish and objects only show a small card.

**When the iPhone is locked**, the app is built to keep watching and ring ("Canh cả khi khóa màn hình", on by default):
allow notifications when asked. It uses more battery, needs the same network as the server, and stops when the app is swiped away
or the phone restarts; a phone call may also stop it. This has not been tested on a real iPhone yet, so keep Telegram or the siren as
well. On Android the app rings only while it is open.

## config.json
Created on the first start from `config.example.json`, readable only by you and ignored by Git. Changes apply within two
seconds, except `server`, which needs a restart. A mistake is named in the app and the last good settings stay in use.

| Setting | Meaning |
|---|---|
| `camera.source` | `none`, `rtsp`, or `file` to play the video in `camera.file` |
| `camera.host`, `port`, `path` | Where the stream is. The path depends on the brand, see below |
| `camera.username`, `password` | Typed as they are; special characters are handled |
| `camera.url` | A complete `rtsp://` address. Used instead of the fields above when set |
| `camera.transport` | `tcp` (reliable) or `udp` |
| `live.*` | Frame rate, width and quality of the picture sent to the app |
| `engines.*` | Engine addresses, and how many frames per second they get |
| `rules.down_seconds`, `down_seconds_pond` | How long someone must be down before it is reported: anywhere, and within about 1 m of the water |
| `rules.edge_notice`, `edge_seconds` | Notice when anyone is right at the water, once per visit; after how long |
| `rules.vanished_seconds`, `lying_seconds` | Someone gone at the edge, or lying by the pond, for this long |
| `rules.rough_water` | Share of the water that must move before someone may be thrashing in it |
| `rules.fish_out_seconds` | Fixed camera only: how long something that left the water must stay out before it is reported |
| `rules.fish_confidence`, `named_person_confidence` | How sure the find-by-name model must be |
| `rules.fall_drop` | How far the hips must drop within a second, in body heights, to count as a fall |
| `rules.min_speed` | Slower things are ignored (frame widths per second) |
| `rules.small_area`, `large_area` | Smaller is ignored; larger and unknown is urgent (share of the picture) |
| `uploads.*` | Largest and longest video the website accepts |
| `clips.*` | Seconds kept around an event, and days before unreviewed clips are deleted |
| `alerts.telegram` | `enabled`, `bot_token` from @BotFather, `chat_ids`. Photos leave the home network unless `send_photo` is false |
| `alerts.siren_command` | Run on every urgent alert, for example `["afplay", "/System/Library/Sounds/Sosumi.aiff"]` |
| `alerts.heartbeat_url` | Called every minute while all is well, so an outside service can notice a dead computer |

Common stream paths (check your camera's manual):

| Brand | Path |
|---|---|
| Hikvision | `/Streaming/Channels/101` |
| Dahua, Imou | `/cam/realmonitor?channel=1&subtype=0` |
| TP-Link Tapo | `/stream1` |
| Reolink | `/h264Preview_01_main` |

## Security
Every API call needs the token; the website keeps it in a cookie that scripts cannot read. Traffic is plain HTTP, so use it only inside the home network and do not open port 8320 to
the internet. The camera password stays in `config.json` and is never sent to the app.

## Tests
```bash
.venv/bin/python -m pytest                       # rules, config, API
(cd clients/mobile && flutter test)
```

## Status
First version. Falls were measured on a public indoor dataset: 12 of 13 caught, 3 false alarms in 19 daily-activity clips
([details](../../docs/content/pond-guard/training-and-evaluation.md#results-so-far)). Objects and fish were tested only on
the drawn demo video. Two real videos of people jumping into
a pool were each reported once, at the jump. **Not yet tested with a real camera, a real RTSP stream or a fall into a garden pond.**
A fish that lands back in the water is not logged yet.
