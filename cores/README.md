# Cores: the system's engines

Everything AI lives here. Each core runs as its own service on its own port ([docs/SERVICES.md](../docs/SERVICES.md)).
Apps call it over HTTP, using the contract in the core's README, and never load its models.
A core never imports from an app, and cores do not depend on each other.

| Core | Job | Language | Port | Status |
|---|---|---|---|---|
| [face-recognition](face-recognition) | Find faces, turn them into vectors, compare | Python | 8200 | used by `apps/solavis` |
| [object-detection](object-detection) | Image in, detections out | C++, Python training | 8300 (8301 for everyday objects) | used by `apps/uav-defense`, `apps/pond-guard` |
| [pose-estimation](pose-estimation) | Image in, people with 17 body points out; also a mask of open water, and fish found by name | Python | 8500 | used by `apps/pond-guard` |
| [document-analysis](document-analysis) | Read hardware documents, describe how to integrate | word rules, optional Qwen3.5-9B for unusual tables | 8400 | used by `apps/device-hub` |

A new core needs a service on its own port, a README with its contract, its own tests, and an owner in `docs/OWNERSHIP.md`.
