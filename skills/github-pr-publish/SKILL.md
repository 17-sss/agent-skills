---
name: github-pr-publish
description: Safely draft, preflight, open or publish a GitHub pull request from a local branch with gh, git and a constrained REST fallback. Use for PR descriptions with optional before-and-after screenshots, guarded branch pushes for PR creation, and troubleshooting private repository access, SSO, permissions, unexpected prompts or forks.
---

# GitHub PR Publish

## Overview

Publish GitHub pull requests through general tools rather than agent-specific connectors. Prefer `gh`, local `git`, and GitHub REST APIs. Browser flows are explicit-only fallbacks.

This workflow supports public and private repositories. Private repositories require an authenticated GitHub CLI account with repository access, any required organization SSO authorization, and enough token or OAuth permissions to create pull requests.

## Safety Contract

- Default to preview. Show intended operations without pushing, creating a PR, uploading files, opening a browser or sending a mutating API request.
- Upload only media the user has authorized for this repository. A request for a draft, a template field or permission to push alone does not authorize uploads.
- Never print, persist, or ask the user to paste raw tokens. Prefer `gh auth login` OAuth.
- Never use GitHub CLI token-display auth flags or save raw auth logs.
- Identify the authenticated account before actual PR creation.
- Treat all created PRs and pushed branches as actions from the authenticated account and configured git remote.
- Never rely on interactive `gh pr create`. Actual creation requires complete prompt-free inputs.
- Always pass an explicit `--head` value to `gh pr create`. After verifying that the requested owner and remote match the target repository, use the branch-only form for same-repository CLI creation; reserve `OWNER:branch` for validation and REST payloads.
- Do not rely on the GitHub CLI PR-create preview flag; this skill uses its own preview path because the CLI can still push git changes.
- Do not create forks. Do not force-push. Do not push from detached HEAD.
- Push only when explicitly requested with `--push --remote <name> --yes`.
- Push only `HEAD:<branch>` to the exact named remote after branch and remote checks pass.
- Treat GitHub HTTPS remotes, direct `git@github.com:` SSH remotes, and SSH host aliases as GitHub remotes only when `ssh -G <host>` resolves the alias `hostname` to `github.com`.
- For every verified remote, require the remote path `OWNER/REPO` to match `--repo OWNER/REPO`; do not treat unverified aliases as safe push targets.
- Refuse pushing base, default, or protected branches when detectable.
- Use REST fallback only after proving the remote head exists.

## Workflow

### 1. Check tools and authentication

For read-only preflight, `git` and `gh` should be available. For private repos and actual creation, `gh` must be authenticated.

Useful commands:

```bash
gh auth status --active --hostname github.com
gh api user --jq .login
```

If auth fails, guide the user to `gh auth login`. Do not ask for token values.

### 2. Collect publish context

Use the bundled read-only helper:

```bash
skills/github-pr-publish/scripts/collect_publish_context.sh --repo OWNER/REPO
```

It captures sanitized account status, repo metadata, remotes, branch state, default/base candidates, upstream/ahead-behind details, and existing PR hints under `/tmp/github-pr-publish-*`.

For remote forms and an unverified SSH alias without push, read [github-cli-pr-create.md](references/github-cli-pr-create.md#remote-forms-and-unverified-ssh-aliases). The helper checks owner, path, alias, and local/GitHub head identity before creation.

### 3. Draft PR content before creation

Follow the user's language and the target repository's PR template when present. Prepare a final title and body summarizing the change and checks run. Include risks, rollout notes, follow-ups and linked issues where relevant.

- For requested screenshots, supplied PR media or an applicable template field, follow the [visual comparison guide](references/visual-comparison.md).
- For other visible UI changes, suggest a comparison in the preview if useful and continue without capturing or uploading. Skip the suggestion for text-only requests.

Prompt-free content is required for actual creation:

- `--title` plus `--body` or `--body-file`, or
- explicit `--fill`, `--fill-first`, or `--fill-verbose` when commit-derived content is intended

`--template` alone is not enough because a title source is still required. Use it only with `--title` or a verified fill/title source.

### 4. Preview the operation

Preview is the default:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --head OWNER:feature-branch \
  --title "Add feature" \
  --body-file /tmp/pr-body.md
```

The preview prints the intended state machine:

```text
preview -> validate -> optional guarded push -> create -> verify
```

When using `--body-file`, show the proposed Markdown separately. The command preview displays only the file path. No remote mutation occurs without `--yes`.

### 5. Create a PR from an existing remote branch

When the branch already exists on the target remote:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --head OWNER:feature-branch \
  --title "Add feature" \
  --body-file /tmp/pr-body.md \
  --yes
```

The helper verifies the remote head, creates the PR with explicit `--head`, then verifies the created PR with `gh pr view`.

For an unverified SSH alias without push, follow the [explicit-head fallback](references/github-cli-pr-create.md#explicit-head-no-push-fallback). Do not create the PR if local, remote, and GitHub head SHAs disagree.

### 6. Push then create

For a first push, be explicit:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --title "Add feature" \
  --body-file /tmp/pr-body.md \
  --push --remote origin \
  --yes
```

The helper derives and validates the expected owner and current branch, checks the branch is safe, checks the remote maps to the target repository, pushes exactly `HEAD:<branch>`, and then creates the PR with the same-repository branch-only CLI head.

SSH alias remotes are valid for this path only after alias normalization proves `hostname github.com` and the remote path matches `--repo`.

### 7. REST fallback

Use REST only when a remote head is proven and the CLI create path is blocked. Read [github-rest-create-pr.md](references/github-rest-create-pr.md#invoking-the-fallback) for the invocation and required fields. Success requires HTTP `201` and a PR URL.

### 8. Optional browser handoff

`--web` is explicit-only. Without `--yes`, it is preview-only. With `--yes`, the helper still runs account, repo, head, branch, and content validation before opening GitHub's browser-based flow.

### 9. Failure classification

Classify failures without overclaiming:

- Not authenticated or bad credentials: run or refresh `gh auth login`.
- SSO/SAML: authorize the GitHub CLI OAuth app or token for the organization.
- 403: missing repository access or insufficient permission.
- 404 on private repositories: may mean wrong repo, missing access, or unapproved SSO, not necessarily absence.
- 422: invalid base/head/title fields, duplicate PR, or API validation failure.

## Scripts

### `scripts/collect_publish_context.sh`

Read-only context collector. Keep filtered output private. Python 3 enables filtering inside decoded JSON strings and is required for REST creation. The shell fallback may hide entire values.

### `scripts/create_pr.sh`

Command renderer and explicit executor. Supports preview, guarded push, CLI creation with optional `--attach`, REST fallback for text and links, and fake CLI tests. Previews mask common credentials, including `Pat` and `PAT` suffixes in camel-case settings. Check the original inputs before publishing. Masking leaves the submitted content unchanged.

## References

Read these only when maintaining or adapting behavior:

- `references/github-cli-pr-create.md` for CLI constraints
- `references/github-rest-create-pr.md` for REST fallback constraints
- `references/agent-adapters.md` for agent installation notes
