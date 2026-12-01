"""Version 1 of the on-disk Markdown memory format."""

import os
import re
import stat
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path


class MemoryError(ValueError):
    """A memory is missing, malformed, or outside the supported limits."""


MARKER = ".buko-memory"
FORMAT = "bukostudio-memory-v1"
NOTE_LIMIT = 128 * 1024
COLLECTIONS = ("Handoffs", "Decisions")
EVENT_NAME = re.compile(r"\d{8}T\d{12}Z-[0-9a-f]{12}\.md", re.ASCII)


def _plain(path: Path, *, directory: bool = False) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise MemoryError(f"Missing required entry: {path.name}") from None
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise MemoryError(f"Linked entries are unsupported: {path.name}")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise MemoryError(f"Expected a directory: {path.name}")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise MemoryError(f"Expected a regular, unshared file: {path.name}")


def _read(path: Path) -> str:
    _plain(path)
    with path.open("rb") as stream:
        data = stream.read(NOTE_LIMIT + 1)
    if len(data) > NOTE_LIMIT:
        raise MemoryError(f"Note exceeds {NOTE_LIMIT} bytes: {path.name}")
    try:
        content = data.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise MemoryError(f"Expected UTF-8 text: {path.name}") from None
    if "\0" in content or not content.strip():
        raise MemoryError(f"Expected non-empty text: {path.name}")
    return content.strip()


def _field(value: str) -> str:
    if not value.strip() or "\0" in value:
        raise MemoryError("Note fields must contain non-empty text.")
    return value.strip()


def _encoded(content: str) -> bytes:
    data = (content.rstrip() + "\n").encode("utf-8")
    if len(data) > NOTE_LIMIT:
        raise MemoryError(f"Each note must fit in {NOTE_LIMIT} UTF-8 bytes.")
    return data


def initialize(directory: Path, title: str, purpose: str) -> None:
    """Create a fresh project directory. The parent must already exist."""
    overview = _encoded(f"# {_field(title)}\n\n{_field(purpose)}")
    try:
        directory.mkdir()
    except FileExistsError:
        raise MemoryError("Choose a new project directory. The destination already exists.") from None
    except FileNotFoundError:
        raise MemoryError("Create the parent directory before initializing a memory.") from None
    created = []
    try:
        for name in COLLECTIONS:
            child = directory / name
            child.mkdir()
            created.append(child)
        for name, data in (("Project.md", overview), (MARKER, _encoded(FORMAT))):
            child = directory / name
            with child.open("xb") as stream:
                created.append(child)
                stream.write(data)
    except OSError:
        for child in reversed(created):
            if child.is_dir():
                child.rmdir()
            else:
                child.unlink()
        directory.rmdir()
        raise


def _layout(directory: Path) -> None:
    _plain(directory, directory=True)
    if _read(directory / MARKER) != FORMAT:
        raise MemoryError("Unrecognized project memory format.")
    _plain(directory / "Project.md")
    for name in COLLECTIONS:
        _plain(directory / name, directory=True)


def _record(directory: Path, collection: str, heading: str, sections: list[tuple[str, str]]) -> Path:
    _layout(directory)
    now = datetime.now(timezone.utc)
    body = "\n\n".join(f"## {label}\n\n{_field(value)}" for label, value in sections)
    content = _encoded(
        f"# {_field(heading)}\n\n{now.isoformat(timespec='seconds')} · [Project](../Project.md)\n\n{body}"
    )
    folder = directory / collection
    existing = _events(directory, collection)
    if existing:
        try:
            latest = datetime.strptime(existing[0].name[:22], "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)
        except ValueError:
            raise MemoryError(f"Invalid event filename: {existing[0].name}") from None
        if latest >= now:
            try:
                now = latest + timedelta(microseconds=1)
            except OverflowError:
                raise MemoryError("The latest event timestamp cannot be advanced.") from None
    # The collection reader ignores temporary files. Publish a complete note in one rename.
    while True:
        target = folder / f"{now:%Y%m%dT%H%M%S%fZ}-{uuid.uuid4().hex[:12]}.md"
        pending = folder / f".writing-{target.stem}"
        try:
            stream = pending.open("xb")
        except FileExistsError:
            continue
        published = False
        try:
            with stream:
                if os.path.lexists(target):
                    continue
                stream.write(content)
            os.replace(pending, target)
            published = True
            return target.relative_to(directory)
        finally:
            if not published:
                pending.unlink(missing_ok=True)


def add_handoff(directory: Path, done: str, next_step: str, blocker: str | None = None) -> Path:
    sections = [("Completed", done), ("Next step", next_step)]
    if blocker is not None:
        sections.append(("Blocker", blocker))
    return _record(directory, "Handoffs", "Session handoff", sections)


def add_decision(directory: Path, title: str, reason: str) -> Path:
    return _record(directory, "Decisions", title, [("Rationale", reason)])


def _events(directory: Path, collection: str) -> list[Path]:
    folder = directory / collection
    return sorted((p for p in folder.iterdir() if EVENT_NAME.fullmatch(p.name)), reverse=True)


def check(directory: Path) -> dict[str, int]:
    """Read all managed notes, including records too old to appear in context."""
    _layout(directory)
    _read(directory / "Project.md")
    counts = {}
    for collection in COLLECTIONS:
        paths = _events(directory, collection)
        for path in paths:
            _read(path)
        counts[collection] = len(paths)
    return counts


def render_context(directory: Path, budget: int = 6000, decisions: int = 3) -> str:
    """Return a source-labelled brief bounded in Unicode characters, including its final newline."""
    if not 512 <= budget <= 50000 or not 0 <= decisions <= 20:
        raise MemoryError("Budget must be 512..50000 characters and decision count must be 0..20.")
    _layout(directory)
    handoffs = _events(directory, "Handoffs")[:1]
    recent = _events(directory, "Decisions")[:decisions] if decisions else []
    paths = [directory / "Project.md", *handoffs, *recent]
    intro = "# Project context\n"
    if not handoffs:
        intro += "\nNo handoff recorded.\n"
    if decisions and not recent:
        intro += "\nNo decisions recorded.\n"
    # Reserve space for paths first so each selected note stays attributable.
    labels = [f"\n## {path.relative_to(directory).as_posix()}\n\n" for path in paths]
    clip = "…"
    omitted = "\n[Older decisions omitted to fit the budget.]\n"
    end = ""
    # Keep enough room for useful excerpts. Drop the oldest decisions first.
    overhead = sum(len(label) + 97 for label in labels)
    while len(intro) + overhead + len(end) > budget:
        overhead -= len(labels.pop()) + 97
        paths.pop()
        end = omitted
    room = budget - len(intro) - sum(len(label) + 1 for label in labels) - len(end)
    bodies = [_read(path) for path in paths]
    # Share space evenly, then give unused portions of short notes to longer ones.
    remaining = len(bodies)
    limits = [0] * remaining
    for i in sorted(range(remaining), key=lambda n: len(bodies[n])):
        limits[i] = min(len(bodies[i]), room // remaining)
        room -= limits[i]
        remaining -= 1
    parts = [intro]
    for label, body, limit in zip(labels, bodies, limits):
        excerpt = body if len(body) <= limit else body[:limit - len(clip)] + clip
        parts.extend((label, excerpt, "\n"))
    return "".join(parts) + end
