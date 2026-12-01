# Claude Code examples

These two original prompt files serve different moments in a session. Installation is opt-in. Copy the desired file into the project where you use Claude Code.

| Source | Destination in your own project | Use |
| --- | --- | --- |
| [Reviewer](handoff-reviewer.md) | `.claude/agents/handoff-reviewer.md` | Ask the reviewer to read the supplied brief and cite evidence for the next action. |
| [Drafting skill](draft-handoff/SKILL.md) | `.claude/skills/draft-handoff/SKILL.md` | Invoke `/draft-handoff` at the end of a session and review the proposed text. |

Create the destination subdirectories if needed. Open a fresh Claude Code session in that project. For the reviewer, paste the output of `buko-memory context examples/map-room` and ask “Use handoff-reviewer to tell me what to test next and where that instruction came from.” In the sample, the relevant source is the dated file under `Handoffs/`.

After finishing a task, invoke `/draft-handoff`. Review its text and record it with `buko-memory handoff` using the `--done` and `--next` arguments. These examples can be used with a pasted brief. The [optional MCP server](../../docs/mcp.md) supplies a brief directly to compatible clients.

Claude Code controls agent loading, model behavior and tool permissions. [Subagents](https://code.claude.com/docs/en/sub-agents) · [Skills](https://code.claude.com/docs/en/skills)
