# Security Policy

## Reporting a vulnerability

Please do not publish exploitable security details in a public issue. Use GitHub's private vulnerability reporting feature if enabled for this repository, or contact the repository maintainer privately.

## Security expectations

- Do not commit secrets, API keys, tokens, or credentials.
- Keep local configuration files such as `.env` out of Git.
- Bind local services to `127.0.0.1` by default; do not expose them to a network without a deliberate security design.
- Validate all messages received from local scripts and files.
- Treat project files, plugins, presets, and downloaded scripts as untrusted input.
- Do not execute arbitrary code found in a project or plugin.
- Ask before uploading user content to an AI provider.
- Require confirmation before any future project write-back or destructive action.

## Scope

This is an early-stage project. Do not use it with valuable or unrecoverable sessions without backups.
