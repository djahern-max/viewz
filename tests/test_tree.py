import os
from pathlib import Path

import pytest

from server.tree import (
    IGNORED_NAMES,
    OutsideRootError,
    RepoNotFoundError,
    build_tree,
    find_repo,
    get_root,
    list_repos,
    resolve_inside,
)


@pytest.fixture
def root(tmp_path):
    """A root holding one repo, one loose file, and a folder outside it."""
    root = tmp_path / "code"
    repo = root / "demo"
    (repo / "src" / "pkg").mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "src" / "pkg" / "deep.py").write_text("12345")
    (repo / "src" / "b.py").write_text("bb")
    (repo / "src" / "A.py").write_text("a")
    (repo / "README.md").write_text("hello")
    (root / "other").mkdir()
    (root / "notes.txt").write_text("not a repo")
    (tmp_path / "secret").mkdir()
    (tmp_path / "secret" / "key.txt").write_text("private")
    return root


def names(node):
    return [child["name"] for child in node["children"]]


def child(node, name):
    return next(c for c in node["children"] if c["name"] == name)


# --- list_repos -----------------------------------------------------------

def test_list_repos_returns_only_folders_sorted(root):
    (root / "Zebra").mkdir()
    assert list_repos(root) == ["demo", "other", "Zebra"]


def test_list_repos_skips_hidden_folders(root):
    (root / ".cache").mkdir()
    assert ".cache" not in list_repos(root)


def test_list_repos_of_missing_root_is_empty(tmp_path):
    assert list_repos(tmp_path / "nope") == []


# --- build_tree -----------------------------------------------------------

def test_tree_root_node_shape(root):
    tree = build_tree(root / "demo", root)
    assert tree["name"] == "demo"
    assert tree["path"] == "demo"
    assert tree["type"] == "directory"
    assert set(tree) == {"name", "path", "type", "size", "children"}


def test_directories_come_first_then_files_alphabetical(root):
    tree = build_tree(root / "demo", root)
    assert names(tree) == ["docs", "src", "README.md"]
    assert names(child(tree, "src")) == ["pkg", "A.py", "b.py"]


def test_file_node_has_size_and_relative_path(root):
    tree = build_tree(root / "demo", root)
    readme = child(tree, "README.md")
    assert readme == {
        "name": "README.md",
        "path": "demo/README.md",
        "type": "file",
        "size": 5,
    }


def test_directory_size_is_sum_of_contents(root):
    tree = build_tree(root / "demo", root)
    assert child(tree, "src")["size"] == 5 + 2 + 1
    assert tree["size"] == 5 + 2 + 1 + 5


def test_empty_directory_has_empty_children(root):
    tree = build_tree(root / "demo", root)
    assert child(tree, "docs")["children"] == []


@pytest.mark.parametrize("ignored", sorted(IGNORED_NAMES))
def test_ignored_folders_are_skipped_at_any_depth(root, ignored):
    (root / "demo" / ignored).mkdir()
    (root / "demo" / ignored / "junk").write_text("x")
    (root / "demo" / "src" / ignored).mkdir()
    tree = build_tree(root / "demo", root)
    assert ignored not in names(tree)
    assert ignored not in names(child(tree, "src"))


def test_symlinked_folder_is_not_followed(root, tmp_path):
    os.symlink(tmp_path / "secret", root / "demo" / "link")
    link = child(build_tree(root / "demo", root), "link")
    assert link["type"] == "file"
    assert "children" not in link


# --- path safety ----------------------------------------------------------

def test_resolve_inside_accepts_nested_path(root):
    assert resolve_inside(root, "demo/src") == (root / "demo" / "src").resolve()


@pytest.mark.parametrize("bad", ["..", "../secret", "demo/../../secret", "/etc"])
def test_resolve_inside_rejects_escapes(root, bad):
    with pytest.raises(OutsideRootError):
        resolve_inside(root, bad)


def test_resolve_inside_rejects_sibling_with_same_prefix(root, tmp_path):
    # "code-backup" starts with "code" but is not inside it.
    (tmp_path / "code-backup").mkdir()
    with pytest.raises(OutsideRootError):
        resolve_inside(root, "../code-backup")


def test_resolve_inside_rejects_symlink_pointing_out(root, tmp_path):
    os.symlink(tmp_path / "secret", root / "sneaky")
    with pytest.raises(OutsideRootError):
        resolve_inside(root, "sneaky/key.txt")


def test_find_repo_returns_repo_folder(root):
    assert find_repo(root, "demo") == (root / "demo").resolve()


@pytest.mark.parametrize("bad", ["../secret", "/etc", "demo/../.."])
def test_find_repo_rejects_escapes(root, bad):
    with pytest.raises(OutsideRootError):
        find_repo(root, bad)


@pytest.mark.parametrize("name", ["", ".", "missing", "notes.txt", "demo/src"])
def test_find_repo_rejects_anything_that_is_not_a_repo(root, name):
    with pytest.raises(RepoNotFoundError):
        find_repo(root, name)


# --- root selection -------------------------------------------------------

def test_root_comes_from_env_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("VIEWZ_ROOT", str(tmp_path))
    assert get_root() == tmp_path.resolve()


def test_root_defaults_to_code_folder_in_home(monkeypatch):
    monkeypatch.delenv("VIEWZ_ROOT", raising=False)
    assert get_root() == (Path.home() / "code").resolve()
