# Agent Skills

English | [한국어](README.ko.md) | [Quick start](#quick-start) | [Skills](#at-a-glance) | [Checks](#maintenance-and-validation)

Pick a workflow for your coding agent, from clarifying requirements to reviewing a pull request. Each of the **17 skills** works independently on agents that provide the tools it needs.

<p align="center">
  <img src="assets/skill-visuals/agent-skills-dino-hero.png" width="420" alt="">
</p>

## Quick Start

Try a read-only README audit with `project-docs`. This example uses Codex, Git and Node.js 22.20.0+ with `npx` ([skills CLI 1.11.0](https://github.com/vercel-labs/skills/blob/v1.11.0/package.json)). In Bash, start at the root of a project with a `README.md`.

```bash
npx skills add 17-sss/agent-skills \
  --skill project-docs --agent codex
npx skills list
```

Choose **Project** if prompted. Look for `project-docs` under **Project Skills**. Installation writes `.agents/skills/project-docs/` and creates or updates `skills-lock.json`. Open Codex in the same project and send this prompt.

```text
$project-docs
Audit README.md without edits.
Can a newcomer follow the setup?
Check links and suggest a fix for
each issue, with its location.
```

The audit leaves your files unchanged. If `README.md` links to a missing `docs/setup.md`, for example, the reply should point to the broken link and suggest how to fix it.

To repeat just the link check with Python 3.9+, run the bundled helper. It reports the file and line for broken local links and exits with a nonzero status. It skips external URLs.

```bash
python3 .agents/skills/project-docs/scripts/check_docs.py --root . README.md
```

Replace `project-docs` to install another skill. Add `--global` for a user-wide install or [choose a different agent](docs/skill-classification.md#codex-installation-paths). To browse the remote catalog without installing any skills, run this command.

```bash
npx skills add 17-sss/agent-skills --list
```

## At a Glance

Choose a name to jump to a copyable prompt. The [compatibility table](docs/skill-classification.md#audited-inventory) lists the tools each skill needs.

- `Planning`: [`spec-interview`](#spec-interview) turns an open question into requirements. [`reviewed-plan`](#reviewed-plan) checks an implementation plan.
- `Execution`: [`completion-loop`](#completion-loop) carries approved work through verification. [`milestone-runner`](#milestone-runner) runs work in resumable stages.
- `Design`: [`design-loop`](#design-loop) improves a working UI. [`visual-match`](#visual-match) matches a specific reference.
- `Git Workflow`: [`commit-helper`](#commit-helper) writes a new commit and [`commit-history-cleanup`](#commit-history-cleanup) reviews existing commits. Use [`github-pr-review`](#github-pr-review) to review a PR or [`github-pr-publish`](#github-pr-publish) to prepare or open one. [`review-gate`](#review-gate) checks readiness before a PR or merge.
- `Project Memory`: [`handoff-memory`](#handoff-memory) records where to resume, [`project-chronicle`](#project-chronicle) explains past decisions and [`project-docs`](#project-docs) teaches readers how to use the project.
- `Experimental`: [`audio-asset-generator`](#audio-asset-generator) creates product audio. [`godot-dev-loop`](#godot-dev-loop) iterates on a Godot game. Both are still being validated and may change.
- `Legacy`: [`minimal`](#minimal) remains available for existing prompts.

## Usage Principles

- In Codex, name the skill with `$skill-name`. The [inventory](docs/skill-classification.md#audited-inventory) marks which skills require explicit invocation. Other agents may use different syntax.
- Each skill runs independently. A suggested follow-up is optional and depends on what is available in the current task.
- State which actions you want. A request to preview a change leaves publishing, uploads, pushes and history rewrites for a separate decision.

## Shared Skills

These skills use tools that multiple agents can provide. Open the linked instructions for prerequisites, options and limits.

### spec-interview

The [interview](skills/spec-interview/SKILL.md) checks the repository first, then asks one question at a time about unresolved decisions. It returns scope, exclusions and testable acceptance criteria without editing the project.

Usage example:

```text
$spec-interview
Who can issue or revoke team API keys?
Check the existing permissions.
Ask one question at a time.
Stop at the requirements.
```

### reviewed-plan

[Plan without editing](skills/reviewed-plan/SKILL.md). The Architect and Critic review the same revision in sequence in separate read-only contexts. If either independent review is unavailable, the result is `NOT APPROVED`. Codex also supports `/plan $reviewed-plan`.

Usage example:

```text
$reviewed-plan
Plan a move to server sessions.
Keep existing clients working.
List affected files, risks, rollback
and checks.
```

### completion-loop

[Implement and verify](skills/completion-loop/SKILL.md) an approved plan or a clearly requested fix. Reuse valid test results and rerun checks affected by changes. If the risk level requires an independent read-only reviewer and none is available, that review stays pending.

Usage example:

```text
$completion-loop
Fix the reproduced cache-key bug.
Run the regression test and check
the other callers of this cache.
List open checks. Do not commit.
```

Goal tracking is optional. On supported Codex models, `/goal` starts Persistent mode. Other hosts may expose a separate Goal.

> `/goal Implement the approved plan within its scope and completion criteria. Use $completion-loop.`

### milestone-runner

[Run ordered milestones](skills/milestone-runner/SKILL.md). The [state helper](skills/milestone-runner/references/goal-state-cli.md) stores the plan and verification history under `.agent-workflows/goals/`. In `local` mode, resume the same plan manually after an interruption. Hosts may also provide Persistent mode or a separate Goal. Every mode requires independent review for implementation changes.

Usage example:

```text
$milestone-runner
Run the approved session migration.
Verify each stage before moving on.
Finish with a full check and
an independent review.
```

### design-loop

[Audit or refine a running interface](skills/design-loop/SKILL.md) using screenshots and interaction checks. Audits leave the code untouched. Recheck affected states after edits. A new browser installation requires approval.

Usage example:

```text
$design-loop
Polish desktop and mobile checkout.
Try a long product name and check
that the buy button still works.
```

### visual-match

[Compare a rendered UI](skills/visual-match/SKILL.md) with an approved image or URL at the same viewport and state. By default the lowest visual score must reach 90, with high confidence and no major or blocking differences.

Usage example:

```text
$visual-match
Match both checkout screenshots.
Use the same viewports and carts.
Show remaining differences and
the lowest similarity score.
```

### commit-helper

[Draft a message or make a local commit](skills/commit-helper/SKILL.md) from staged changes. Repository rules and recent history guide the wording. The helper keeps titles within 55 characters and omits a scope when the files have no clear common one.

Usage example:

```text
$commit-helper
Commit only the staged checkout fix.
Follow local style. Do not push.
```

### commit-history-cleanup

[Inspect existing commits](skills/commit-history-cleanup/SKILL.md) against the intended base. The default review explains which patches to keep, fix up or squash, including when to leave the branch alone. An authorized [local rewrite](skills/commit-history-cleanup/references/apply.md) backs up the tip and checks that the final tree is unchanged. Publishing requires a separate request.

Usage example:

```text
$commit-history-cleanup
Compare this branch with origin/main.
Which fixes belong together?
Show commit IDs and reasons.
Leave the history unchanged.
```

### github-pr-review

[Review an existing PR](skills/github-pr-review/SKILL.md) against its current head and base. Recheck existing threads and anchor findings to changed lines. Review comments stay in the draft until you authorize posting.

Usage example:

```text
$github-pr-review
Check the PR for this branch.
Look for regressions.
Draft comments with files and lines.
Do not post them.
```

### github-pr-publish

[Preview a PR](skills/github-pr-publish/SKILL.md) from the current branch using the repository template. Add a [before-and-after comparison](skills/github-pr-publish/README.md#optional-visual-comparison) when it helps reviewers. Pushing the branch, uploading media and creating the PR each need authorization.

Usage example:

```text
$github-pr-publish
Preview a PR for this branch.
Place before.png and after.png
side by side in the mobile section.
Do not push, upload or open a PR.
```

### review-gate

[Check a high-risk change](skills/review-gate/SKILL.md) with parallel correctness and architecture reviews of identical evidence. Each reviewer needs an isolated read-only context. Missing isolation or evidence yields `INCONCLUSIVE`. For routine feedback in Codex, use native `/review`.

Usage example:

```text
$review-gate
Review this migration before merge.
Check correctness and architecture
independently. Report blockers.
Leave the working tree unchanged.
```

### handoff-memory

[Save or resume work](skills/handoff-memory/SKILL.md) in `docs/HANDOFF.md` for a repository or `_memory/HANDOFF.md` for a workspace by default. On resume, check that the current checkout contains the changes the next step depends on.

Usage example:

```text
$handoff-memory
Update and validate the handoff.
Record what passed, where to find
the prerequisite change and what
the next person should verify.
```

### project-chronicle

[Reconstruct project history](skills/project-chronicle/SKILL.md) from Git, documents and code. Group related changes by period and flag uncertain rationale. The default location is `docs/project-history/`.

Usage example:

```text
$project-chronicle
Document how authentication evolved.
Link each milestone to evidence.
Flag unknown reasons for decisions.
```

### project-docs

[Maintain READMEs and guides](skills/project-docs/SKILL.md) or audit them without edits. Keep a working example in the README when it fits. A short overview can link straight to a longer guide. Refresh related translations, screenshots and links together.

Usage example:

```text
$project-docs
Update the README in English and
Korean. Keep setup in both.
Replace the checkout screenshot
beside its step and verify
the troubleshooting guide links.
```

### audio-asset-generator

**Experimental.** [Create and integrate sound effects](skills/audio-asset-generator/SKILL.md) using existing assets or local WAV synthesis. Paid generation requires approval. File checks and listening tests are reported separately.

Usage example:

```text
$audio-asset-generator
Make click and success sounds locally.
Wire them into the mute setting.
Report which sounds you played back.
```

### godot-dev-loop

**Experimental.** [Develop a Godot 4 game](skills/godot-dev-loop/SKILL.md) in bounded iterations with project-owned progress notes. Visual verification requires opening a PNG captured from a real window. Check the [smoke test status](skills/godot-dev-loop/README.md#verification-status) before relying on it.

Usage example:

```text
$godot-dev-loop
Set up this Godot 4 project.
Agree on the brief and stop criteria.
Capture a real window. Check the PNG.
Stop before the automatic loop.
```

### minimal

**Legacy.** [Minimal](skills/minimal/SKILL.md) receives compatibility and critical fixes only. For new work, put your preferences for reusing code and preserving tests in the project’s agent instructions.

Usage example:

```text
$minimal
Deduplicate identical searches.
Reuse the cache and test retries
after a request fails.
```

## Maintenance and Validation

From the root of this catalog, run the local tests and check the packages. The second command requires `skill-creator`'s `quick_validate.py` and a Python interpreter with PyYAML.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/check-native-workflow-skills.py --require-validator
python3 skills/project-docs/scripts/check_docs.py --root . README.md README.ko.md docs/*.md
```

### Workflow checker modes

Run `python3 scripts/check-native-workflow-skills.py` with the options you need.

| Option | Network | What it checks |
| --- | --- | --- |
| No flags | No | Packages, metadata, local links, catalog coverage and grouping. Runs the validator when available. |
| `--require-validator` | No | Fails if the validator or its dependencies are missing. |
| `--check-upstream` | Yes | Compare the six managed workflows' recorded fingerprints against the upstream archive. |
| `--check-codex-docs` | Yes | Look for recorded capability descriptions in the Codex manual. |

See [catalog maintenance](docs/skill-classification.md#maintenance-rule) for discovery and package tests. The [workflow maintenance guide](docs/native-workflow-skills-maintenance.md) covers the combined network check and runtime tests.

## Repository Structure

- [`skills/`](skills/) contains one package per directory. Start with the package's `SKILL.md`. Its helpers and references travel with it.
- [`marketplace.json`](.claude-plugin/marketplace.json) groups skills in the CLI. The catalog has no Claude Code runtime dependency.
- [`scripts/`](scripts/) and [`tests/`](tests/) check the catalog and package behavior.
- [`docs/`](docs/) contains installation guidance, maintenance procedures and dated verification records. [`assets/`](assets/) holds the catalog artwork.
