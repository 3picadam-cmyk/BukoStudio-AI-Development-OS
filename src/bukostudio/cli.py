"""Command-line entry point for project memory."""

import argparse
import sys
from pathlib import Path

from . import branches, memory


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="buko-memory", description="Keep a project handoff in Markdown.")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create a new memory folder.")
    init.add_argument("directory", type=Path)
    init.add_argument("--title", required=True)
    init.add_argument("--purpose", required=True)
    handoff = commands.add_parser("handoff", help="Record completed work and the next step.")
    handoff.add_argument("directory", type=Path)
    handoff.add_argument("--done", required=True)
    handoff.add_argument("--next", dest="next_step", required=True)
    handoff.add_argument("--blocker")
    decision = commands.add_parser("decision", help="Record a decision and the reason for it.")
    decision.add_argument("directory", type=Path)
    decision.add_argument("--title", required=True)
    decision.add_argument("--reason", required=True)
    context = commands.add_parser("context", help="Print a bounded Markdown brief.")
    context.add_argument("directory", type=Path)
    context.add_argument("--budget", type=int, default=6000, help="Unicode characters, 512..50000 (default 6000).")
    context.add_argument("--decisions", type=int, default=3, help="Newest decisions to include, 0..20 (default 3).")
    check = commands.add_parser("check", help="Validate the layout and every managed note.")
    check.add_argument("directory", type=Path)
    for command in (handoff, decision, context, check):
        command.add_argument("--branch", help="Select a branch, for example navigation/keyboard.")
    branch = commands.add_parser("branch", help="Add a new memory under a project or branch.")
    branch.add_argument("directory", type=Path)
    branch.add_argument("address", help="Slash-separated branch keys. The parent must exist.")
    branch.add_argument("--title", required=True)
    branch.add_argument("--purpose", required=True)
    graph = commands.add_parser("map", help="Export an offline HTML tree or an Obsidian Canvas.")
    graph.add_argument("directory", type=Path)
    graph.add_argument("--format", choices=("html", "canvas"), default="html")
    graph.add_argument("--vault-root", type=Path, help="Vault containing the project (Canvas only).")
    graph.add_argument("--output", type=Path, help="Create a new file. Defaults to standard output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    directory = args.directory
    try:
        if getattr(args, "branch", None) is not None:
            directory = branches.select(directory, args.branch)
        if args.command in ("context", "map"):
            if args.command == "map":
                if args.vault_root and args.format != "canvas":
                    raise memory.MemoryError("--vault-root applies only to Canvas output.")
                brief = branches.render_map(directory, args.format, args.vault_root)
                if args.output:
                    stream = args.output.open("xb")
                    try:
                        with stream:
                            stream.write(brief.encode("utf-8"))
                    except OSError:
                        args.output.unlink(missing_ok=True)
                        raise
                    return 0
            else:
                brief = memory.render_context(directory, args.budget, args.decisions)
            # Redirected output on Windows should produce the same UTF-8 artifact as on Unix.
            if hasattr(sys.stdout, "buffer"):
                sys.stdout.buffer.write(brief.encode("utf-8"))
            else:
                sys.stdout.write(brief)
        elif args.command == "init":
            memory.initialize(directory, args.title, args.purpose)
            print("Initialized project memory.")
        elif args.command == "branch":
            path = branches.create(directory, args.address, args.title, args.purpose)
            print(path.relative_to(directory).as_posix())
        elif args.command == "handoff":
            print(memory.add_handoff(directory, args.done, args.next_step, args.blocker).as_posix())
        elif args.command == "decision":
            print(memory.add_decision(directory, args.title, args.reason).as_posix())
        else:
            counts = memory.check(directory)
            print(f"OK: {counts['Handoffs']} handoff(s), {counts['Decisions']} decision(s).")
    except (memory.MemoryError, OSError, UnicodeError) as error:
        print(f"buko-memory: {error}", file=sys.stderr)
        return 1
    return 0
