# Nhà Mình

A Flutter app for a smart home: lights, air conditioners, locks, cameras, scenes and rules, our own devices and devices of other makers.

**This is the interface only.** The devices are samples, and nothing real is switched yet. The compatibility answers are real: they come from [Device Hub](../device-hub/README.md).

## Run
```bash
flutter pub get
flutter run                      # asks which phone or simulator
flutter build web --release --no-web-resources-cdn   # then: python3 -m http.server 8090 -d build/web, open it in a phone on the same Wi-Fi
flutter test                     # behaviour and layout on four screen sizes, in both languages
```

## Install on a phone
| Phone | Way | Developer mode |
|---|---|---|
| Android | `flutter build apk --release`, send `build/app/outputs/flutter-apk/app-release.apk` to the phone and open it | Not needed; allow "install unknown apps" once |
| iPhone | TestFlight, which needs a paid Apple Developer account | Not needed |
| iPhone | `flutter run` from this Mac | Needed. This is Apple's rule and is the same for Flutter and Swift |

## What is in it
| Screen | What it does |
|---|---|
| Nhà | Every device in one list. The switch on a card turns it on or off; the rest of the card opens it. Devices can be put in a group and switched together |
| Device | State, maker and connection on top; its controls and timers below. Changes open from the bottom with Cancel and Save |
| Hẹn giờ | Timers, and scenes that run with one touch and can be undone |
| Thêm | Add our own devices; check another maker's device by type and connection; results Device Hub read from documents |
| Thông báo | What needs attention, then what happened earlier |
| Tôi | Large text, language, light or dark, and users: add one and give it a permission (admin, control, view only) |

Safety choices: unlocking asks a second time, a warning stays until someone says it is dealt with, a device that does not answer goes back to its old state on the screen, and no scene stops the pond pump. Cameras have no picture yet.

## Connect a real home
Every command goes through `HomeLink.send` in `lib/model/store.dart`. Write a class that sends it to the real devices and pass it to `HomeStore(link: ...)`; the screens stay as they are. `lib/model/demo.dart` holds all sample data.

## Files made by tools
| File | Made by |
|---|---|
| `assets/hub/hub.json` | `../device-hub/.venv/bin/python tool/export_hub.py`, after a change in Device Hub's `platform.yaml` |
| App icons | `flutter test tool/icon_test.dart` |
| `assets/fonts/Icons*.ttf`, `lib/icons.dart` | `python tool/icons.py <fluentui_system_icons package>`, to add an icon |

The font is Be Vietnam Pro, under the SIL Open Font License (`assets/fonts/OFL.txt`). The icons are Fluent UI System Icons, under the MIT licence (`assets/fonts/Icons-LICENSE.txt`).
