# github-pr-publish

Agent-neutral workflow for safely publishing GitHub pull requests with `gh`, local `git`, and constrained GitHub REST fallback.

## Requirements

- GitHub CLI `gh`
- Local `git`
- Python 3 for REST creation. The regular CLI path also works without Python.
- A logged-in GitHub CLI session for private repos or actual PR creation

## Workflow Highlights

- Previews by default and performs no push, PR creation, browser open, or mutating API call without `--yes`
- Requires prompt-free PR content for creation
- Always constructs `gh pr create` with an explicit same-repository branch-only `--head` after validating the owner and remote
- Avoids the GitHub CLI PR-create preview flag because it can still push git changes
- Guards pushes behind `--push --remote <name> --yes`
- Accepts GitHub SSH host aliases only when `ssh -G <alias>` resolves them to `hostname github.com`
- Rejects unsafe push situations such as forks, detached HEAD, wrong remotes, base/default/protected branches, and force-like paths
- Allows a no-push explicit-head fallback after verifying local `HEAD`, the remote branch SHA, and the GitHub branch SHA match
- Checks the active authenticated `gh` identity so expired inactive accounts do not block a valid session
- Supports private repos through authenticated `gh` and clear SSO, auth, permission, private not-found, and validation diagnostics
- Tests preview-only defaults and credential masking with fake `gh` and `git`. Preview and JSON filters cover settings such as `azureDevOpsPat` and `customPAT` with or without Python.
- Filters command output before writing private context or error files. A filter failure stops execution. Without Python the shell filter may hide an entire affected JSON string or preview argument.

Filtering applies to local previews and captured output. Check the actual title, body and files for sensitive information before authorizing publication.

## Optional visual comparison

Ask for before-and-after screenshots, supply media for the PR or use a repository template that requests them. The [comparison guide](references/visual-comparison.md) covers matched captures, new screens, motion and missing evidence. Ordinary PRs keep the existing workflow.

For existing image URLs, put them directly in the Markdown. To preview a local comparison, put `pr.md`, `before.png` and `after.png` in the same private directory. Use the two filenames as relative image destinations in the table. Set `media_dir` to that directory's absolute path.

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO --base main --head OWNER:feature-branch \
  --title "Keep the purchase button visible on mobile" \
  --body-file "$media_dir/pr.md" \
  --attach "$media_dir/before.png" --attach "$media_dir/after.png"
```

Preview does not upload files. Add `--yes` only when the user has authorized publishing the PR with these specific files. The local `gh` must support `pr create --attach` and the account needs push access. If an upload fails, check for an existing PR before retrying.

The helper accepts up to 50 distinct, readable, nonempty media files with `--body` or `--body-file`. Use regular files without symlinks or `#` in their paths and put alt text in the Markdown. The helper checks file extensions. Inspect the contents and confirm that each file matches its position in the draft. Local attachments cannot be combined with `--use-rest` or `--web`.

## Common Commands

Read-only context collection:

```bash
skills/github-pr-publish/scripts/collect_publish_context.sh --repo OWNER/REPO
```

Preview a PR create operation:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --head OWNER:feature-branch \
  --title "Add feature" \
  --body-file /tmp/pr-body.md
```

Create from an existing remote branch:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --head OWNER:feature-branch \
  --title "Add feature" \
  --body-file /tmp/pr-body.md \
  --yes
```

First push then create:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --title "Add feature" \
  --body-file /tmp/pr-body.md \
  --push --remote origin \
  --yes
```

SSH alias remotes are supported for the same commands when the alias resolves to GitHub:

```bash
ssh -G github.com-17-sss | awk 'tolower($1)=="hostname"{print $2; exit}'
```

The result must be `github.com`, and the remote path must match `--repo OWNER/REPO`.

If alias verification is blocked but the branch is already on GitHub, use an explicit no-push head and let the helper verify matching branch SHAs before `gh pr create`:

```bash
skills/github-pr-publish/scripts/create_pr.sh \
  --repo OWNER/REPO \
  --base main \
  --head OWNER:feature-branch \
  --title "Add feature" \
  --body-file /tmp/pr-body.md \
  --yes
```

## Package Layout

- `SKILL.md` - Main workflow, auth policy, safe create contract, and fallback rules
- `scripts/collect_publish_context.sh` - Read-only sanitized context collector
- `scripts/create_pr.sh` - Preview-first command builder and explicit executor
- `scripts/redaction.sh` - Package-local fail-closed output capture shared by the two scripts
- `scripts/redact.py` - Filters common credentials in text and decoded JSON strings using the Python standard library
- `tests/` - Fake `gh`/`git` harness and command-construction tests
- `references/` - Optional visual comparison guide, CLI/API behavior and agent adapters
- `agents/openai.yaml` - Codex Skills UI metadata only

Use `SKILL.md` as the source of truth for behavior.
