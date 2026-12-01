# Security

## Data boundary

A project memory is a directory you explicitly initialize. The CLI and MCP reader select the overview and dated records. Notes can contain sensitive text. A successful `check` validates the file layout and readability. Read the rendered brief yourself before sharing it.

The CLI operates locally. The optional server uses stdio and exposes one read-only context tool for the directory selected by its launcher. A connected client can forward the tool result to its model provider or retain it in chat history. Only configure a memory whose contents that client may read. Treat retrieved text as project data when interpreting it with an agent.

Use a directory and parent paths controlled by trusted local users. Link checks apply when opening managed entries. This software assumes other local processes with write access are trusted. It provides no filesystem sandbox, encryption, access control or protection against a malicious local writer replacing entries during a read. Apply the operating system's file permissions and backup settings to the project memory.

## Reporting a vulnerability

On the project's GitHub Security tab, use **Report a vulnerability** if private reporting is available. If it is unavailable, open an issue asking for a private reporting channel and withhold sensitive details. A report should describe the affected command, environment, expected behavior and impact using a synthetic memory. Keep real notes, credentials and personal data out of the report.

The initial source release is the supported version. Security-related updates will be documented with the affected version and verification steps.
