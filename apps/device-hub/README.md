# Device Hub

Upload the documents of a device and see what it is, how well it can be integrated into our platform (in percent), what is missing, what is
needed, and a plan. It only reads: **nothing connects to a device**, and no document leaves this computer. The website is in Vietnamese; open it with `?lang=en` for English (the downloaded report stays Vietnamese).

## Run
Needs Python 3.12 or newer. macOS and Linux.
```bash
./setup.sh            # once. "./setup.sh --model" also installs the optional language model (about 6 GB)
./run.sh              # then open http://127.0.0.1:8410
```
`run.sh` also starts the document reader (`cores/document-analysis`, port 8400) and the model if it is installed (port 8401). Ctrl+C stops all of them.

Try it with the three samples on the first page. They are made-up devices ([samples](samples/README.md)).

## What you get
| Page | Content |
|---|---|
| One device | Score, up to three next steps with the score each leads to, contradictions to check, gaps with questions for the maker, commands and data with their page, a plan |
| **Toàn bộ thiết bị** (all devices) | Which driver to write first, and automations two devices could do together. Only proposals: nothing is run |
| Downloads | Report (Markdown), draft W3C Thing Description (JSON) |

**"Cần xác nhận"** (needs confirmation) means the command was matched without certainty. Check it against the document first.

## What you can give it
PDF, Word, Excel, CSV, HTML, Markdown, text, OpenAPI, AsyncAPI, proto. English works best. Scanned pages need Tesseract, and tables in them are mostly missed.
**Do not type or upload passwords.** The app needs to know how login works, not the password.

## Set it up for your platform
`config/platform.yaml` lists what our platform supports and what each kind of device must be able to do. **Its values are assumptions: correct them first,**
every percentage depends on them.

| Part | Holds |
|---|---|
| `protocols` | `support`: `ready`, `partial` or `none`, and the driver |
| `kinds` | functions each kind needs. `find` is the pattern to look for; `do` (read or write), `unit` and `not` rule out lookalikes |
| `scenes` | automations worth proposing |

After a change, restart the app. `config/config.yaml` holds the port, the data folder and `use_model`.

## API
| Call | Meaning |
|---|---|
| `GET /api/platform` | protocols, kinds of device, whether the reader runs |
| `GET, POST /api/projects` | list; create with form files `document`, or `text`, plus `name`, `kind`, `protocol`, `host`, `port`, `has_device`, `has_access`, `reachable` |
| `GET, PATCH, DELETE /api/projects/<id>` | one device; change `form` or `answers`; delete it with its files |
| `POST /api/projects/<id>/documents` | add documents. Without files: read again |
| `GET /api/projects/<id>/documents/<n>` | the original file |
| `GET /api/fleet` | all devices together: which driver to write first, which automations are possible |
| `GET /api/projects/<id>/report.md`, `thing.json` | the report; a draft W3C Thing Description |

Requests that change something need the header `X-Device-Hub: 1`. There is no login, so the app answers this computer only.

## Tests
```bash
.venv/bin/python -m pytest -q
```

## Code
| File | Job |
|---|---|
| `device_hub/reader.py`, `store.py` | send documents to the core; keep projects on disk |
| `device_hub/planner.py` | kind, protocol, command matching, score, needs, plan, report |
| `device_hub/insights.py` | next steps, contradictions, all devices together |
| `device_hub/thing.py` | Thing Description export |
| `device_hub/server.py`, `web/` | API and website |

Design, scoring and measurements: `docs/content/device-hub/`.
