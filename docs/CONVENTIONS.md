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

## Documents
- How to run a thing: `README.md` next to its code. Research, design and plans: `docs/content/<project>/`.
- Add a project to the docs site by adding one entry to `spaces` in `docs/nav.json`: `id`, `kind` (`Projects`, `Cores` or
  `Workspace`), `title`, `status`, `summary` and `groups` of pages. The home page, menu and search are built from it.
- A research project starts with these pages: overview, research review, data protocol, training and evaluation, system
  design, roadmap. [Pond Guard](content/pond-guard/overview.md) is the example.
- After adding, moving or renaming a page, run `python3 docs/check_docs.py`.

## Git
- Commits are made by hand, one topic per commit.
- Branch per area when useful (`uav/...`, `face/...`).
