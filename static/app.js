"use strict";

// Folders at this depth or deeper start collapsed (the repo itself is depth 0).
const COLLAPSE_FROM_DEPTH = 2;

const repoSelect = document.getElementById("repo-select");
const treeEl = document.getElementById("tree");
const statusEl = document.getElementById("status");
const summaryEl = document.getElementById("summary");

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.classList.toggle("error", isError);
}

// Counted once per folder and cached on the node, so a large repo is not
// re-walked every time a folder is opened.
function fileCount(node) {
  if (node.type === "file") return 1;
  if (node.fileCount === undefined) {
    node.fileCount = node.children.reduce((sum, c) => sum + fileCount(c), 0);
  }
  return node.fileCount;
}

function formatSize(bytes) {
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${unit === 0 ? value : value.toFixed(1)} ${units[unit]}`;
}

function pluralFiles(count) {
  return `${count} ${count === 1 ? "file" : "files"}`;
}

// textContent, never innerHTML: file names come from disk and may contain "<".
function span(className, text) {
  const el = document.createElement("span");
  el.className = className;
  el.textContent = text;
  return el;
}

function renderFile(node) {
  const row = document.createElement("div");
  row.className = "row file";
  row.title = node.path;
  row.append(span("name", node.name), span("size", formatSize(node.size)));
  return row;
}

function renderFolder(node, depth) {
  const details = document.createElement("details");
  details.className = "folder";

  const summary = document.createElement("summary");
  summary.className = "row";
  summary.title = node.path;
  summary.append(
    span("name", node.name + "/"),
    span("count", pluralFiles(fileCount(node))),
    span("size", formatSize(node.size)),
  );

  const children = document.createElement("div");
  children.className = "children";
  details.append(summary, children);

  // Children are built the first time a folder opens, so a repo with
  // thousands of files does not create thousands of hidden elements.
  const fill = () => {
    if (!details.open || children.childElementCount > 0) return;
    children.append(...node.children.map((c) => renderNode(c, depth + 1)));
  };
  details.addEventListener("toggle", fill);
  details.open = depth < COLLAPSE_FROM_DEPTH;
  fill();
  return details;
}

function renderNode(node, depth) {
  return node.type === "directory" ? renderFolder(node, depth) : renderFile(node);
}

async function showRepo(name) {
  treeEl.replaceChildren();
  summaryEl.textContent = "";
  setStatus(`Loading ${name}…`);
  try {
    const tree = await fetchJson(`/api/tree?repo=${encodeURIComponent(name)}`);
    // A slow response for a repo the user has since switched away from.
    if (repoSelect.value !== name) return;
    treeEl.replaceChildren(renderNode(tree, 0));
    summaryEl.textContent = `${pluralFiles(fileCount(tree))} · ${formatSize(tree.size)}`;
    setStatus("");
  } catch (error) {
    setStatus(error.message, true);
  }
}

function fillRepoSelect(repos) {
  repoSelect.replaceChildren(...repos.map((name) => new Option(name, name)));
}

async function init() {
  try {
    const { repos } = await fetchJson("/api/repos");
    if (repos.length === 0) {
      setStatus("No folders found under the root directory.");
      return;
    }
    fillRepoSelect(repos);
    await showRepo(repoSelect.value);
  } catch (error) {
    setStatus(error.message, true);
  }
}

repoSelect.addEventListener("change", () => showRepo(repoSelect.value));
init();
