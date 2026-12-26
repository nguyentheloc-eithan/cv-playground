# Pond Guard app

Flutter app for iPhone, Android and macOS. How to install and use it: [Pond Guard README](../../README.md).

```bash
flutter analyze
flutter test
```

| File | What it does |
|---|---|
| `lib/app_state.dart` | asks the server for news every 1.5 s, rings, shows notices |
| `lib/watch.dart` | keeps the app awake while the iPhone is locked |
| `lib/api.dart` | all requests to the server |
| `lib/theme.dart` | colors, type and shared pieces |
| `lib/pages/` | one file per screen |
