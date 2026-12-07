# viewz

A local tool for visualizing a codebase. Milestone 1 shows any repo under
your code folder as a collapsible tree in the browser.

## Run it

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m server.main
```

Then open <http://127.0.0.1:8000>.

The repo dropdown lists the folders under `~/code`. To use a different
folder, set `VIEWZ_ROOT`:

```sh
VIEWZ_ROOT=~/projects .venv/bin/python -m server.main
```

## Test it

```sh
.venv/bin/pytest
```

## API

| Route | Returns |
| --- | --- |
| `GET /api/repos` | `{"repos": ["name", ...]}` — the folders under the root |
| `GET /api/tree?repo=<name>` | The repo as nested JSON: `name`, `path`, `type` (`file` or `directory`), `size`, and `children` on directories |

`path` is relative to the root. A directory's `size` is the total of the
files under it. `.git`, `node_modules`, `.venv`, `__pycache__` and `dist`
are skipped, and symlinks are listed but never followed.

A repo name that resolves outside the root gets a `400`; one that is not
a folder directly under the root gets a `404`.

## Safety

The server only reads files, binds to `127.0.0.1` only, and refuses any
path that resolves outside the root.
