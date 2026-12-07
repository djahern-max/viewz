# viewz

A local tool for visualizing a codebase. It runs on your own machine and
only ever reads the file system.

## Architecture (keep to this)

- **Backend:** Python + FastAPI. Reads the file system, returns JSON.
- **Frontend:** plain HTML/CSS/JavaScript in `static/`, served by FastAPI.
  No npm, no build step, no frameworks.
- **Layout:**
  - `server/main.py` — the app and its routes
  - `server/tree.py` — directory walk and path safety (no FastAPI imports)
  - `static/index.html`, `static/app.js`, `static/style.css`
  - `tests/` — pytest, using temporary directories
  - `requirements.txt`, `.gitignore`, `README.md`

## Invariants

- The server binds to `127.0.0.1` only. Never `0.0.0.0`.
- Every repo name or path from a request must be resolved and checked to
  be inside the root before it is used. Use `resolve_inside` / `find_repo`
  in `server/tree.py`; do not build paths by hand in routes.
- The root is `~/code` by default, overridable with `VIEWZ_ROOT`.
- The walk skips `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`
  and never follows symlinks.
- The code must run on Python 3.9 (the system Python here), so no
  `X | None` annotations or `match` statements.

## Milestones

- **Milestone 1 (branch `m1-tree`):** `GET /api/repos`, `GET /api/tree`,
  and a page with a repo dropdown and a collapsible tree.
- **Milestone 2 (not started):** git/diff features. Do not build these
  until asked.

Build only what the current milestone asks for.

## Working rules

- Work on a branch per milestone. Do not commit to `main` and do not
  merge; the user merges.
- One commit per logical step, with a clear message.
- Short comments that explain why, not what.
- Keep functions small.
- Finish a piece of work by telling the user how to run it and giving a
  one-paragraph explanation of each file.

## Commands

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m server.main        # http://127.0.0.1:8000
.venv/bin/pytest
```
