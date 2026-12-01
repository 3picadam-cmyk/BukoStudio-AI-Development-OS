"""Nested project memories and offline maps."""

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from html import escape
from importlib.resources import files
from pathlib import Path

from . import memory


KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.ASCII)
RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{n}" for p in ("com", "lpt") for n in range(1, 10))}
MAX_DEPTH = 8


def _keys(address: str) -> list[str]:
    keys = address.split("/")
    if len(keys) > MAX_DEPTH or any(
        len(k) > 40 or not KEY.fullmatch(k) or k in RESERVED for k in keys
    ):
        raise memory.MemoryError("Use up to eight slash-separated branch keys of 1–40 lowercase letters, digits or hyphens.")
    return keys


def _descend(root: Path, keys: list[str]) -> Path:
    memory._layout(root)
    for key in keys:
        folder = root / "Branches"
        memory._plain(folder, directory=True)
        root = folder / key
        memory._layout(root)
    return root


def select(root: Path, address: str) -> Path:
    return _descend(root, _keys(address))


def create(root: Path, address: str, title: str, purpose: str) -> Path:
    keys = _keys(address)
    parent = _descend(root, keys[:-1])
    folder = parent / "Branches"
    folder.mkdir(exist_ok=True)
    memory._plain(folder, directory=True)
    target = folder / keys[-1]
    memory.initialize(target, title, memory._field(purpose) + "\n\n[Parent project](../../Project.md)")
    return target


@dataclass
class Node:
    path: Path
    title: str
    address: str
    children: list["Node"] = field(default_factory=list)


def discover(root: Path, address: str = "") -> Node:
    memory._layout(root)
    title = memory._read(root / "Project.md").splitlines()[0].lstrip("# ").strip() or root.name
    node = Node(root, title, address)
    folder = root / "Branches"
    if not os.path.lexists(folder):
        return node
    memory._plain(folder, directory=True)
    for child in sorted(folder.iterdir()):
        if not KEY.fullmatch(child.name):
            continue
        # Inspect links before probing their marker. Ignore ordinary unmarked folders.
        memory._plain(child, directory=True)
        if os.path.lexists(child / memory.MARKER):
            key = f"{address}/{child.name}" if address else child.name
            _keys(key)
            node.children.append(discover(child, key))
    return node


def _canvas(root: Node, vault: Path) -> str:
    base = root.path.resolve().relative_to(vault.resolve())
    nodes, edges = [], []
    row = 0

    def place(node: Node, depth: int) -> tuple[str, int]:
        nonlocal row
        identifier = hashlib.sha256(node.address.encode("ascii")).hexdigest()[:24]
        positions = []
        for child in node.children:
            child_id, y = place(child, depth + 1)
            positions.append(y)
            edges.append(dict(id="e-" + child_id, fromNode=identifier, toNode=child_id,
                              fromSide="right", toSide="left"))
        if positions:
            y = (positions[0] + positions[-1]) // 2
        else:
            y = row * 240
            row += 1
        note = base / node.path.relative_to(root.path) / "Project.md"
        nodes.append(dict(id=identifier, type="file", file=note.as_posix(), x=depth * 440,
                          y=y, width=340, height=175))
        return identifier, y

    place(root, 0)
    return json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False, indent=2) + "\n"


def render_map(directory: Path, kind: str, vault: Path | None = None) -> str:
    root = discover(directory)
    if kind == "canvas":
        try:
            return _canvas(root, vault or directory)
        except ValueError:
            raise memory.MemoryError("The project must be inside the selected vault root.") from None
    if kind != "html":
        raise memory.MemoryError("Choose html or canvas.")

    def card(node: Node) -> str:
        title = escape(node.title)
        path = escape((node.path.relative_to(directory) / "Project.md").as_posix())
        label = escape(node.address) or "Project"
        body = f'<span class="key">{label}</span><strong>{title}</strong>'
        location = f'<code>{path}</code>'
        if not node.children:
            return f'<li><article>{body}{location}</article></li>'
        children = "".join(card(child) for child in node.children)
        return f'<li><details open><summary>{body}</summary>{location}<ul>{children}</ul></details></li>'

    template = files("bukostudio").joinpath("map.html").read_text(encoding="utf-8")
    return template.replace("<!-- PROJECT_TREE -->", card(root))
