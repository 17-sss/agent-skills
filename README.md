# Agent Skills

English | [한국어](README.ko.md)

A catalog of small, independent workflows for repeated use across AI coding agents. It contains both agent-neutral skills built on common tools and Codex-native workflows that directly use Codex Plan, Goal, Review, and subagent capabilities.

![Agent Skills](assets/skill-visuals/agent-skills-dino-hero.png)

> Every skill is designed for standalone installation. Actions that change the user environment or external state—such as posting comments, pushing branches, opening pull requests, or installing a browser—remain subject to each skill's approval rules.

## Quick Start

Open the interactive catalog and choose the skills to install.

```bash
npx skills add https://github.com/17-sss/agent-skills
```

The selection screen separates Codex-dependent workflows from shared skills grouped by purpose or experimental status.

- `Codex`: explicitly invoked workflows that use native Codex Plan, Goal, Review, and subagent contracts
- `Planning`: requirements interviews and specification preparation
- `Execution`: approved implementation with evidence-led verification and capability-gated independent review
- `Design`: interface implementation, refinement, and reference matching
- `Git Workflow`: commit creation, branch history cleanup, pull request publication, and PR review
- `Project Memory`: project documentation, current handoffs and long-term project history
- `Experimental`: skills still being validated, currently `audio-asset-generator` and `godot-dev-loop`; behavior and interfaces may change

All groups except `Codex` contain shared skills that work with Codex and other compatible agents. `Experimental` describes maturity, not an agent requirement.

The `skills` CLI currently reads the explicit skill lists in [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) as TUI grouping metadata. The group changes only how skills are presented; it does not select an install directory or add a Claude Code runtime dependency. See [Skill classification and installation](docs/skill-classification.md) for the audited dependency matrix.

`npx skills list --global` reads group names saved at installation time. After updated grouping is published, re-add the affected installed skills from the repository to refresh those names; a catalog edit alone does not update existing installations.

Choose the target agent independently with `--agent`. For Codex, the current CLI installs project skills under `.agents/skills/` and global skills under `~/.codex/skills/`:

```bash
npx skills add https://github.com/17-sss/agent-skills --skill reviewed-plan --agent codex
npx skills add https://github.com/17-sss/agent-skills --skill reviewed-plan --agent codex --global
```

You can also install a single skill.

```bash
npx skills add https://github.com/17-sss/agent-skills --skill <skill-name>
```

For example, install only `design-loop` with:

```bash
npx skills add https://github.com/17-sss/agent-skills --skill design-loop
```

Start a new agent task after installation so the refreshed skill discovery result is loaded reliably. The executable contract for each skill lives in `skills/<skill-name>/SKILL.md`.

## At a Glance

| Group | Runtime | Skill | Best for |
| --- | --- | --- | --- |
| Design | Shared | [`design-loop`](skills/design-loop/SKILL.md) | Iteratively improving a UI against real rendered evidence |
| Experimental | Shared | [`audio-asset-generator`](skills/audio-asset-generator/SKILL.md) | Planning, generating, integrating, and honestly verifying product audio assets |
| Experimental | Shared | [`godot-dev-loop`](skills/godot-dev-loop/SKILL.md) | Refining a Godot game through durable state, rendered captures, and fresh agent iterations |
| Planning | Shared | [`spec-interview`](skills/spec-interview/SKILL.md) | Resolving ambiguous requirements one material question at a time |
| Execution | Shared | [`minimal`](skills/minimal/SKILL.md) | Choosing the smallest correct implementation within accepted scope |
| Execution | Shared | [`completion-loop`](skills/completion-loop/SKILL.md) | Finishing approved implementation with reusable verification evidence |
| Design | Shared | [`visual-match`](skills/visual-match/SKILL.md) | Matching an implementation to an approved image or URL |
| Project Memory | Shared | [`handoff-memory`](skills/handoff-memory/SKILL.md) | Creating or resuming a repository or workspace HANDOFF |
| Project Memory | Shared | [`project-chronicle`](skills/project-chronicle/SKILL.md) | Reconstructing and maintaining durable project history from repository evidence |
| Project Memory | Shared | [`project-docs`](skills/project-docs/SKILL.md) | Creating, organizing, updating and auditing READMEs and project guides |
| Git Workflow | Shared | [`github-pr-review`](skills/github-pr-review/SKILL.md) | Reviewing a PR with `gh` and GitHub APIs and optionally posting the review |
| Git Workflow | Shared | [`github-pr-publish`](skills/github-pr-publish/SKILL.md) | Safely pushing the current branch and publishing a pull request |
| Git Workflow | Shared | [`commit-helper`](skills/commit-helper/SKILL.md) | Creating a commit that matches repository rules and staged changes |
| Git Workflow | Shared | [`commit-history-cleanup`](skills/commit-history-cleanup/SKILL.md) | Reviewing branch history and folding only redundant follow-ups |
| Codex | Codex-native | [`reviewed-plan`](skills/reviewed-plan/SKILL.md) | Producing an implementation plan reviewed by Planner, Architect, and Critic |
| Codex | Codex-native | [`milestone-runner`](skills/milestone-runner/SKILL.md) | Executing large work as resumable, sequential milestones |
| Codex | Codex-native | [`review-gate`](skills/review-gate/SKILL.md) | Running a strict two-lane gate before a high-risk change is published or merged |

## Shared Skills

These workflows do not depend on commands exclusive to one agent. They work in Codex and adapt to the browser, shell, GitHub, and image tools available in other compatible agents.

### audio-asset-generator

> **Experimental:** This workflow is still being validated, and its behavior and interfaces may change.

Create and integrate audio assets for games, interactive web apps, and native products after inspecting the target runtime, playback architecture, asset conventions, delivery constraints, and licensing needs.

- Route each asset through existing reusable audio, local dependency-free procedural synthesis, an actually available first-party capability, an already-configured richer generator, or a prompt-only fallback—in that order.
- Generate deterministic mono PCM WAV variations for short synthetic `ui-click`, `success`, `error`, `pickup`, `whoosh`, `impact`, and `portal` effects without third-party Python packages.
- Keep voice, music, ambience, realistic Foley, and synthetic SFX as distinct capability classes; a speech/TTS surface proves only a voice route.
- Specify ambience layers, spatial perspective, temporal variation, and loop seams; preserve exact voice scripts, pronunciation guidance, speaker authorization, and required AI-generated-voice disclosure.
- Require approval before potentially billable generation, preserve provenance and licensing constraints, and never treat configured credentials as spending approval.
- Integrate through the product's existing manifest, preload, lifecycle, mute, music, and SFX-volume architecture, then distinguish file validation from actual playback or listening verification.

Usage example:

```text
Use $audio-asset-generator to inspect this web game's audio architecture, create suitable zero-cost procedural UI and gameplay SFX, return exact prompts for any ambience or music that cannot be generated with available tools, integrate the assets, and report file-level and listening verification separately.
```

### design-loop

Refine UI implementation through an `inspect → implement → render → review → interact → fix → verify` loop. Validate desktop and mobile layouts, primary interactions, and visual regressions against real rendered output. When Product Design workflows are available and the task needs design exploration, use them as optional accelerators before returning to the same implementation and verification loop.

- Inspect existing design docs, tokens, components, and repository commands first.
- If no browser or screenshot capability exists, offer an isolated Chromium fallback only after user approval.
- Never claim visual completion or interaction success without rendered evidence.
- Keep Product Design optional; do not install or require it for the standalone workflow.

Usage example:

```text
Use $design-loop to polish the checkout screen. Preserve behavior, inspect desktop and mobile renders, test the primary flow, and iterate on major visual issues.
```

### godot-dev-loop

> **Experimental:** This workflow is still being validated, and its behavior and interfaces may change.

Build and refine Godot 4.x playable slices through deterministic state entry, real-window PNG capture, native image inspection, repository-owned handoff state, and intentionally fresh agent processes.

- Establish a concise three-question game brief and execution-ready `docs/DESIGN.md` before autonomous implementation.
- Bootstrap `DESIGN`, `STATUS`, and human-owned `feedback/INBOX` state plus an isolated Godot capture harness without changing the real main scene.
- Require one explicit import pass, a non-headless rendered capture, and actual inspection of the new PNG before visual success.
- Run one coherent improvement per disposable process and stop safely for DESIGN completion, blockers, optional iteration limits, or repeated runner failure.
- Use the generated Bash loop on macOS, Linux, or compatible Unix-like environments; Claude Code and Codex adapters are optional conveniences, and custom executable adapters remain supported.

Usage example:

```text
Use $godot-dev-loop to bootstrap this Godot 4 project, establish the game brief and stop criteria, prove real-window capture with an inspected PNG, and prepare bounded fresh-agent iterations. Do not launch the autonomous loop until visual QA is ready.
```

### spec-interview

Inspect repository facts before implementation, ask one highest-leverage user decision at a time, and produce an execution-ready requirements specification.

- Keep the interview and repository inspection non-mutating.
- Do not ask the user for facts that tools can establish.
- Present bounded decisions with the agent's native choice control when available; otherwise show the same 2 or 3 options as a numbered list with a custom-answer escape hatch.
- Keep genuinely open-ended questions free-form instead of inventing choices.
- Finish when scope, non-goals, constraints, and testable completion criteria are clear.
- After readiness passes, optionally recommend only a best-fit workflow advertised in the current task; never require, install, or invoke it.

Usage example:

```text
Use $spec-interview to clarify organization-level API keys for this app. Inspect the existing model first, ask one material decision at a time, and do not implement anything yet.
```

### visual-match

Match an implementation to an approved screenshot, generated image, or live URL by repeatedly capturing the same viewport and UI state.

- Use semantic visual review first and pixel diff only as supporting localization evidence.
- Report an anchored `visual_similarity_percent` for every accepted viewport and state; use the lowest score and require `90+` with no blocking or major difference.
- Treat live references as read-only unless separately authorized to change external state.
- If no renderer exists, offer the approved isolated Chromium fallback; return `BLOCKED` before editing if rendering remains unavailable.

Usage example:

```text
Use $visual-match to match the attached checkout screenshot at desktop and mobile viewports, preserve the purchase flow, report the lowest visual similarity score, and explain every remaining difference.
```

### handoff-memory

Create, validate, refresh, and resume shared HANDOFF documents for one repository, a multi-repository workspace, or an individual workstream.

- Default to `docs/HANDOFF.md` for a repository and `_memory/HANDOFF.md` for a workspace.
- Preserve completed state as timestamped snapshots when useful.
- Keep mutable project memory in Git-trackable project locations instead of agent-specific configuration folders.
- Complete HANDOFF maintenance independently; offer `$project-chronicle` only as an availability-gated, user-selected follow-up when compacted material warrants durable history.

Usage example:

```text
Use $handoff-memory to refresh the canonical handoff for this repository, preserve the completed milestone as a snapshot, and validate the final document.
```

### project-chronicle

Reconstruct and maintain long-term project history from Git, repository documents, current code, and focused human clarification.

- Bootstrap an existing project by grouping evidence into meaningful periods and workstreams instead of copying commit chronology.
- Add one lightweight log record on every chronicle run while updating the timeline and detailed entries only when the durable story changes.
- Separate verified facts, supported inference, and unknown history, and keep historical background distinct from current HANDOFF state.
- Treat existing HANDOFF files as optional time-bounded evidence and never require `handoff-memory` to reconstruct or maintain history.

Usage example:

```text
Use $project-chronicle to reconstruct this repository's history from Git and current docs, group repeated work into explicit periods, and mark any rationale that cannot be verified.
```

### project-docs

Help a new reader understand the project and get started. Choose how much belongs in the README based on the reader, the existing docs and the requested format.

- Keep a working example in the README by default. Link to longer guides or use a short overview when requested.
- Update affected examples, translations and screenshots in place. Check local links, anchors and image paths, or audit without editing.

Usage example:

```text
Use $project-docs to refresh the README for the current release, add the attached screenshot beside the relevant step, and check the translated guides and links.
```

### github-pr-review

Review public or private pull requests with `gh`, local Git, tests, and GitHub APIs, then optionally post the review as the authenticated user.

- Accept a PR URL, `owner/repo#123`, a PR number, or the PR associated with the current branch.
- Verify account and repository access without printing authentication tokens.
- Draft findings first by default; publish only when explicitly requested or approved.

Usage example:

```text
Use $github-pr-review to review https://github.com/owner/repo/pull/123. Draft the findings first and do not post the review until I approve it.
```

### github-pr-publish

Preflight the local branch, perform the required push, and create a GitHub pull request in a safe sequence.

- Preview by default. Push, upload media or create a PR only when authorized.
- Include optional before-and-after screenshots in the repository's PR template.
- Distinguish private repository, organization SSO, permission, and remote mismatch failures.
- Block unsafe forks, force pushes, detached HEAD state, and incorrect remotes.

Usage example:

```text
Use $github-pr-publish to preview a PR for the current branch. Compare the supplied mobile screenshots side by side. Do not push, upload files or create the PR.
```

### commit-helper

Inspect explicit repository rules, recent commit history, and staged changes to write a commit title and body that match the repository.

- Apply `explicit repository rules → recent history → conservative fallback` in that order.
- Infer meaning and scope from staged changes only.
- When the user asks for a commit, complete the local commit through the safe argv-based helper.

Usage example:

```text
Use $commit-helper to inspect this repository's commit rules and staged changes, then create the local commit. Do not push.
```

### commit-history-cleanup

Review a branch for follow-up fixes that belong with an earlier change. Keep independent work separate and recommend leaving the history alone when it already reads well.

- Preview which commits to keep, fix up or squash, with reasons based on their patches and the team's review process.
- When authorized, back up the original tip, rewrite locally and verify the final tree and commit sequence. Publishing requires a separate request.

Usage example:

```text
Use $commit-history-cleanup to review this branch against origin/main. Show which follow-ups belong together and why. Leave the history unchanged.
```

### minimal

Choose the smallest correct implementation for accepted behavior without reducing the requirement itself.

- Inspect the real execution flow, affected callers, existing helpers, conventions, tests, and relevant boundaries before minimizing.
- Prefer reuse, then the standard library, native capabilities, and already-installed dependencies before adding coherent new code.
- Fix the smallest correct root-cause boundary rather than optimizing for the fewest changed lines.
- Preserve security, authorization, validation, error handling, accessibility, compatibility, migration safety, decisive tests, and every active workflow's acceptance and review gates.
- Remain standalone and explicit-only; the skill does not install tools, create persistent behavior, or invoke another workflow.

Usage example:

```text
Use $minimal to add request deduplication here. Reuse the existing cache and avoid new abstractions or dependencies unless the current behavior actually requires them.
```

### completion-loop

Complete approved implementation or clearly authorized small fixes within frozen scope. Reuse the approved plan; brainstorming, research, plan-only requests, and usage questions do not start implementation.

- Freeze objective, scope, non-goals, deployment target, acceptance criteria, evidence, risk, and authorized systems before editing.
- Treat out-of-contract review observations as deferred instead of silently expanding the goal.
- Reuse valid evidence by tracking code, dirty changes, dependencies, fixtures, builds, and environment; rerun failed or invalidated checks and broaden coverage when impact is uncertain.
- Reuse browser runners and representative development cases while preserving required final combinations, visual reviews, timing, and resource cleanup.
- Keep risk-tiered independent review. When the runtime cannot provide a fresh tool-enforced read-only reviewer, report the required gate as pending rather than weakening it.
- Treat Goal or task-status tools as optional persistence adapters. Invocation grants no goal creation, mode switch, commit, or remote authority; HANDOFF and project-history updates need a separate request.

Usage example:

```text
Use $completion-loop to implement the approved plan within its scope and completion criteria. Reuse valid evidence and complete required verification and independent review. Do not commit, push, or update HANDOFF or project history.
```

On Codex, goal tracking can be selected explicitly without changing the core contract:

```text
/goal Implement the approved plan within its scope and completion criteria. Use $completion-loop.
```

A small fix can start without a separate plan or goal request:

```text
Use $completion-loop to fix the reproduced cache-key bug and verify it with the existing regression test. Keep public behavior unchanged.
```

## Codex-native Workflows

The following three skills require Codex Goal, isolated Codex execution, native review, or subagent contracts to satisfy their completion gates. They are explicit-only and do not require any other catalog skill.

### reviewed-plan

Create an evidence-grounded implementation plan and pass it through independent Planner, Architect, and Critic gates in sequence.

- Do not edit files or install packages during planning.
- Run Critic review only after Architect approval.
- Include target files, symbols, risks, alternatives, and verification commands in the final handoff.
- After same-revision approval, optionally recommend only an available execution workflow; never require, install, or invoke it.

Usage example:

```text
/plan $reviewed-plan Plan a backward-compatible migration from local session state to server-managed sessions. Keep the workspace read-only and return the reviewed implementation handoff.
```

### milestone-runner

Split a large outcome into sequential, independently verifiable milestones and store durable state with an evidence ledger under `.agent-workflows/`.

- Execute only one milestone at a time and reject stale revisions or out-of-order work.
- Resume safely by validating the repository plan and hash-chained ledger.
- Finish only after every milestone, final verification, independent review, and native Goal reconciliation succeeds.

Usage example:

```text
Use $milestone-runner to migrate the authentication flow in three ordered stages, checkpoint each stage with tests, and finish only after final verification and an independent review.
```

The full state-helper command contract is documented in the [Goal state CLI reference](skills/milestone-runner/references/goal-state-cli.md).

### review-gate

Run a final pre-PR or pre-merge readiness gate over current changes, files, a commit, a branch, or an already-readable PR target through independent correctness and architecture lanes. Use native `/review` for routine or lightweight review.

- Freeze staged, unstaged, and untracked changes into a sensitivity-screened snapshot while retaining a parent-only original-target fingerprint.
- Keep credential values out of reviewer packets and return `INCONCLUSIVE` when redaction removes material evidence.
- Run both lanes in tool-enforced read-only sandboxes.
- Return prioritized findings and one of `APPROVE`, `COMMENT`, `REQUEST_CHANGES`, or `INCONCLUSIVE`.

Usage example:

```text
Use $review-gate as the final pre-PR gate for this high-risk change. Keep the worktree unchanged and return independent correctness and architecture verdicts.
```

## Usage Principles

- Installing one skill must be sufficient for its core workflow to run.
- Optional workflow handoffs are recommendations only. A skill may name only a downstream workflow advertised in the current task's available-skill inventory; when that inventory or the best-fit skill is unavailable, it makes no suggestion.
- Shared skills follow their own invocation policy; specify `$skill-name` for reproducible explicit invocation.
- The three Codex-dependent workflows, plus the high-control shared `audio-asset-generator`, `spec-interview`, `minimal`, `completion-loop`, `visual-match`, `commit-history-cleanup`, and `godot-dev-loop` workflows, set `allow_implicit_invocation: false` and must be invoked explicitly.
- When an optional plugin or tool is unavailable, prefer repository-native tools and safe fallbacks.
- Invoking a skill does not grant approval for external publishing, pushes, environment installation, or destructive actions.

## Maintenance and Validation

The source snapshot, native capability mapping, update cadence, and forward-test process for the six managed workflow skills are documented in [workflow skill maintenance](docs/native-workflow-skills-maintenance.md).

The two maintenance scripts have distinct responsibilities.

- `skills/milestone-runner/scripts/goal_state.py`: manages durable repository state for `milestone-runner` only.
- `scripts/check-native-workflow-skills.py`: applies common structure, metadata, link, catalog, and `quick_validate` checks to every installable package in its inventory. Independence, standalone-package, and state-root checks cover its explicit independence inventory; source drift covers the managed packages, and guarded sibling-reference boundaries cover `handoff-memory` and `project-chronicle`.

### Workflow checker modes

| Command | Network | Purpose |
| --- | --- | --- |
| `python3 scripts/check-native-workflow-skills.py` | No | Validate packages, metadata, links, independence, state roots, and catalog grouping |
| `python3 scripts/check-native-workflow-skills.py --require-validator` | No | Require the official `skill-creator` validator and a Python environment with PyYAML |
| `python3 scripts/check-native-workflow-skills.py --check-upstream` | Yes | Compare recorded source commits and current upstream fingerprints |
| `python3 scripts/check-native-workflow-skills.py --check-codex-docs` | Yes | Verify recorded native capability evidence against the current Codex manual |

Full acceptance check:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/check-native-workflow-skills.py --check-upstream --check-codex-docs --require-validator
```

Automated validation cannot prove every runtime behavior. After changing a complex contract, also run the isolated forward-test matrix in the maintenance documentation.

## Repository Structure

```text
agent-skills/
├── .claude-plugin/
│   └── marketplace.json  # purpose, runtime, and experimental display groups for the skills CLI
├── skills/                # one independently installable skill per directory
├── scripts/               # maintenance checks for package contracts and source drift
├── tests/                 # package and workflow contract regression tests
├── docs/                  # native capability mapping and forward-test records
└── assets/                # images used by root documentation
```

Each skill package contains the following files as needed.

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Core executable contract for the agent |
| `agents/openai.yaml` | Codex UI display name, description, and default prompt |
| `metadata.json` | Catalog metadata and reference documents |
| `references/` | Detailed contracts and rubrics loaded only when needed |
| `scripts/` | Package-local helpers for repeated deterministic work |
| `README.md`, `AGENTS.md` | Retained only when an existing package genuinely needs separate documentation or editing guidance |

When adding a skill or changing an existing contract, update `SKILL.md`, metadata, the root catalog, both language versions of the README, and related tests together. Run the validator after every structural change.
