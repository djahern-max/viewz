"""Directory walk and path safety. No web framework code lives here."""

import os
from pathlib import Path
from typing import Dict, List

# Bulky or generated folders that would drown out the real source.
IGNORED_NAMES = frozenset({".git", "node_modules", ".venv", "__pycache__", "dist"})

ROOT_ENV_VAR = "VIEWZ_ROOT"
DEFAULT_ROOT = "~/code"


class OutsideRootError(ValueError):
    """A requested path resolves to somewhere outside the root."""


class RepoNotFoundError(LookupError):
    """The requested repo is not a folder directly under the root."""


def get_root() -> Path:
    # Read on every call so a changed VIEWZ_ROOT never needs a code change.
    return Path(os.environ.get(ROOT_ENV_VAR, DEFAULT_ROOT)).expanduser().resolve()


def resolve_inside(root: Path, relative: str) -> Path:
    """Resolve `relative` under `root`, refusing anything that escapes it."""
    root = root.resolve()
    # resolve() collapses ".." and follows symlinks, so the check below sees
    # the real destination rather than the text the caller sent.
    target = (root / relative).resolve()
    if target != root and root not in target.parents:
        raise OutsideRootError(relative)
    return target


def find_repo(root: Path, name: str) -> Path:
    """Return the repo folder called `name`, which must sit directly under root."""
    target = resolve_inside(root, name)
    # Rules out "", "." (the root itself) and nested paths like "a/b".
    if target.parent != root.resolve() or not target.is_dir():
        raise RepoNotFoundError(name)
    return target


def list_repos(root: Path) -> List[str]:
    """Names of the folders directly under root, alphabetical."""
    names = [entry.name for entry in _scan(root) if _is_repo(entry)]
    return sorted(names, key=str.lower)


def build_tree(directory: Path, root: Path) -> Dict:
    """Nested description of `directory`; paths are relative to `root`."""
    children = [_node(entry, root) for entry in _sorted_entries(directory)]
    return {
        "name": directory.name,
        "path": _relative(directory, root),
        "type": "directory",
        # A folder's size is everything under it, so big folders stand out.
        "size": sum(child["size"] for child in children),
        "children": children,
    }


def _node(entry: os.DirEntry, root: Path) -> Dict:
    if _is_real_dir(entry):
        return build_tree(Path(entry.path), root)
    return {
        "name": entry.name,
        "path": _relative(Path(entry.path), root),
        "type": "file",
        "size": _size(entry),
    }


def _sorted_entries(directory: Path) -> List[os.DirEntry]:
    entries = [e for e in _scan(directory) if e.name not in IGNORED_NAMES]
    # False sorts before True, which puts directories first.
    return sorted(entries, key=lambda e: (not _is_real_dir(e), e.name.lower(), e.name))


def _scan(directory: Path) -> List[os.DirEntry]:
    try:
        with os.scandir(directory) as entries:
            return list(entries)
    except OSError:
        # One unreadable folder should not fail the whole tree.
        return []


def _is_real_dir(entry: os.DirEntry) -> bool:
    # Symlinks are never followed: they can loop, or point outside the root.
    return entry.is_dir(follow_symlinks=False)


def _is_repo(entry: os.DirEntry) -> bool:
    # Hidden folders under the root are tool config, not repos.
    return _is_real_dir(entry) and not entry.name.startswith(".")


def _size(entry: os.DirEntry) -> int:
    try:
        return entry.stat(follow_symlinks=False).st_size
    except OSError:
        return 0


def _relative(path: Path, root: Path) -> str:
    # Relative, forward-slash paths keep the user's home directory out of
    # the JSON and look the same on every platform.
    return path.relative_to(root).as_posix()
