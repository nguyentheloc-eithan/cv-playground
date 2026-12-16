# Conventions

## Where things go
- `cores/<engine>/`: engines the system is built on (AI). One job each.
- `apps/<app>/`: products. An app uses a core through its contract and never imports from another app.
- A core runs as its own service on its own port; apps call it over HTTP ([SERVICES.md](SERVICES.md)).
- A core never imports from an app or from another core.
- Who owns what: [OWNERSHIP.md](OWNERSHIP.md).

## Every core and app has
| Item | Rule |
|---|---|
| `README.md` | What it does, how to run, status. A core also writes down its contract |
| Environment | Own `.venv` (Python) or own CMake build; dependencies pinned in `requirements.txt` / `pyproject.toml` |
| Configuration | Settings as files, no values hard-coded in code |
| `tests/` | Runs without a camera or heavy models |
| `.gitignore` | Its own ignores |

## Data, models and results
- Big files (datasets, weights, videos) are git-ignored; document where to get them in the core's README
  (`models/README.md`, `datasets/SOURCES.md`).
- Record experiments with: date, model, data, settings, metric, conclusion.
- Name folders `kebab-case`; Python packages `snake_case`.

## Git
- Commits are made by hand, one topic per commit.
- Branch per area when useful (`uav/...`, `face/...`).
