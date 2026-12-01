---
name: draft-handoff
description: Draft a session handoff from actions and evidence already present in the conversation.
disable-model-invocation: true
---

Use the developer's session transcript to write a draft with two headings, **Completed** and **Next step**. Mention test results only when the transcript includes the result. Add **Blocker** when work is waiting on something specific. If no change was confirmed, say what was investigated and keep the proposed change under **Next step**.

Keep each section short enough to fit in a terminal argument. Remove account details, private links and credential values. Return the text for the developer to review and record with the CLI. Do not call tools or save files.
