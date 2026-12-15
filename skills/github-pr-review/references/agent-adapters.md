# Agent Adapters

This package is intentionally agent-neutral. The core workflow uses `SKILL.md` with an authorized GitHub integration or API, local Git and repository tests. The optional helper scripts use Bash, Python 3 and `gh`.

## Codex

Use `<repo>/.agents/skills/github-pr-review` for one project or `~/.agents/skills/github-pr-review` for your user account. `agents/openai.yaml` is only UI metadata; it does not define the workflow.

`gh` commands that contact GitHub may need sandbox or network escalation in some Codex environments. Use an escalation argument only when the active shell tool schema exposes it and the current approval policy permits it. If a read fails because of a sandbox or network limit, follow the current environment’s approval path when permitted. If a write may already have reached GitHub, inspect the result before considering another attempt. If access remains unavailable, do not pass an unsupported argument. Use an already authorized alternative or report the gap.

Useful scoped approval prefixes:

- `["gh", "auth", "status"]`
- `["gh", "pr", "view"]`
- `["gh", "pr", "diff"]`

Treat `gh api` separately. It can mutate remote state, so scope any approval to the exact intended request.

Keep tokens out of prompts, logs, and files. Prefer the authenticated `gh` session.

## Claude Code

Place the folder where Claude Code loads skills or reference `SKILL.md` from project instructions. Keep GitHub authentication in `gh`, not in `CLAUDE.md` or project files.

## Cursor

Reference `SKILL.md` from Cursor rules or commands. Invoke the bundled scripts from the workspace terminal when collecting context or posting a confirmed review.

## Generic Agents

Load `SKILL.md` as procedural instructions. Use the scripts as optional helpers. Use an authorized GitHub integration when it provides equivalent metadata, diff, thread and revision checks. Fall back to the CLI or APIs for missing fields. The bundled github.com scripts use Bash, `gh` and Python 3.
