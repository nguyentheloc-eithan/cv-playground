# Solavis clients

Three customer platforms. The backend contract is `../docs/api/openapi.json`.

| App | Tech | Status |
|---|---|---|
| `apps/web` | HTML, CSS, JavaScript, served by the backend | working |
| `apps/mobile` | Flutter (Android first, iOS later) | early app |
| `apps/desktop` | Tauri 2 (Windows first, macOS later) | planned, no code |

`packages/` holds TypeScript code for desktop and, later, web. Flutter cannot use it and keeps its own
API client and theme in `apps/mobile/lib`.

Plan and milestones: `../docs/CLIENTS.md`.
