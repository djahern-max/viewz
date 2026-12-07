"""The viewz web app: two JSON routes plus the static page."""

from pathlib import Path
from typing import Dict, List

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from server import tree

# Loopback only: this server exposes your source tree, so it must never be
# reachable from other machines on the network.
HOST = "127.0.0.1"
PORT = 8000

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="viewz")


@app.get("/api/repos")
def repos() -> Dict[str, List[str]]:
    return {"repos": tree.list_repos(tree.get_root())}


@app.get("/api/tree")
def repo_tree(repo: str) -> Dict:
    root = tree.get_root()
    return tree.build_tree(_repo_or_error(root, repo), root)


def _repo_or_error(root: Path, repo: str) -> Path:
    try:
        return tree.find_repo(root, repo)
    except tree.OutsideRootError:
        raise HTTPException(status_code=400, detail="repo is outside the root")
    except tree.RepoNotFoundError:
        raise HTTPException(status_code=404, detail="repo not found")


# Mounted last so it cannot shadow the /api routes above.
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
