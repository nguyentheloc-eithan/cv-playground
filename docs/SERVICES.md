# Services and ports

Every app has its own backend, and every core runs as its own service. An app reaches a core only over its
HTTP API, at an address set in the app's config.

| Service | Folder | Port | Start | Used by |
|---|---|---|---|---|
| Face recognition | `cores/face-recognition` | 8200 | `.venv/bin/python -m face_ai.service` | Solavis backend, Entry Guard MVP |
| Object detection | `cores/object-detection` | 8300 | `./build/release/uavsd_detection_service --device coreml` | UAV defense web and video apps |
| Document analysis | `cores/document-analysis` | 8400 | started by `apps/device-hub/run.sh` | Device Hub |
| Language model for tables, optional | `cores/document-analysis/models` | 8401 | started by `apps/device-hub/run.sh` | Document analysis |
| Device Hub | `apps/device-hub` | 8410 | `./run.sh` | browser |
| Object detection, everyday objects | `cores/object-detection` | 8301 | started by `apps/pond-guard/run.sh` | Pond Guard |
| Pose estimation and water | `cores/pose-estimation` | 8500 | `.venv/bin/python -m pose_ai.service` | Pond Guard |
| Pond Guard | `apps/pond-guard` | 8320, open to the home network, token required | `./run.sh` | website, Flutter app |
| Solavis backend | `apps/solavis` | 8100 | `venv/bin/python -m solavis.manage run` | web and mobile apps |
| Solavis camera simulator | `apps/solavis` | 8101 | `venv/bin/python -m solavis.sim --package demo` | demo only |
| Entry Guard MVP | `apps/solavis` | 8000 | `venv/bin/python main.py --customer example` | |
| UAV defense web (UI and backend) | `apps/uav-defense` | 8310 | `./build/release/apps/web/uavsd_web` | browser |

## Where each address is set
| App | Setting | Override |
|---|---|---|
| Solavis backend | `face_ai_url` in `solavis/config/recognition.yaml` | `FACE_AI_URL` |
| Entry Guard MVP | `face_ai_url` in `config/default.yaml` | `FACE_AI_URL` |
| UAV defense web and video apps | `--detector` | `UAVSD_DETECTION_URL` |
| Device Hub | `document_ai_url` in `config/config.yaml` | `DOCUMENT_AI_URL` |

A core's own port is in its config: `cores/face-recognition/config/service.yaml`, `cores/object-detection/configs/engine.yaml`.

All services listen on `127.0.0.1` by default. Before opening one to the network, add authentication and TLS:
none of the core services check who is calling.
