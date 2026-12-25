# Ownership: who to contact

One area, one folder, one team. Today one person holds every role.

| Area (label) | Folder | Team |
|---|---|---|
| `area:face-ai` | `cores/face-recognition/` | Face AI |
| `area:solavis` | rest of `apps/solavis/` (backend, `clients/`) | Solavis software |
| `area:detection` | `cores/object-detection/` | Drone AI |
| `area:uav-app` | rest of `apps/uav-defense/` | UAV software |
| `area:pond-guard` | `apps/pond-guard/`, `cores/pose-estimation/`, `docs/content/pond-guard/` | Pond Guard |
| `area:doc-ai` | `cores/document-analysis/`, `apps/device-hub/`, `docs/content/device-hub/` | Document AI |

Apps use an AI module only through its contract, described in that module's `README.md`.
Each core runs as its own service on its own port, and each app has its own backend: see [SERVICES.md](SERVICES.md).

## Reporting a problem
1. The software team opens an issue with the **AI result is wrong** template and triages it.
2. Same input gives a wrong output from the AI module: label it with the AI area and assign that team.
3. Otherwise it stays with the software team.

An issue needs the input image or clip, expected result, actual result, module version and camera.
Faces and plates are personal data: **never attach them to a public issue**. Put them in private storage and link them.

## Changing a contract
Changing a class list, box format, vector format or function signature needs review from the app team.

## To set up on GitHub
- Create the labels above.
- Teams such as `@org/face-ai` need a GitHub organization. Until then, `.github/CODEOWNERS` names one person.
- Turn on "Require review from Code Owners" in branch protection to enforce reviews.
