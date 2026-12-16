# Managed workflow skill maintenance

This guide covers the six workflows tracked by the [source manifest](native-workflow-sources.json). For installation and checks across all 17 packages, see the [catalog guide](skill-classification.md).

- `spec-interview`
- `reviewed-plan`
- `completion-loop`
- `milestone-runner`
- `visual-match`
- `review-gate`

All six workflows run independently on compatible agents. Check the [required capabilities and install paths](skill-classification.md) for each. A host that can load a skill may still lack the isolated reviewers or local filesystem operations needed to finish it.

The skills preserve user-facing workflow and quality gates without requiring an external orchestration runtime. Each package installs independently. Optional workflow handoffs are availability-gated recommendations, not runtime dependencies: they use only the current task's advertised skill inventory and never inspect, install, or invoke another package. Only `milestone-runner` needs durable workflow state, stored in the target repository under `.agent-workflows/`; the other five packages do not create a state directory.

## Capability mapping

| Previous responsibility | Managed replacement |
| --- | --- |
| Structured interview prompt | Plan mode structured input, with one plain-text question as fallback |
| Stored interview state | Current task context; write a durable specification only when the user requests one |
| Workflow chaining | Readiness-gated, user-selected recommendations limited to downstream skills advertised in the current task |
| Consensus role routing | Planner, then independent read-only Architect and Critic reviews of the same revision |
| Persistent completion loop | Requirement-to-evidence completion audit with optional runtime goal persistence |
| Durable multi-goal execution | Ordered `.agent-workflows/goals/<slug>/` records with manual resume, confirmed host continuation or one matching native Goal |
| Automatic retry hooks | Explicit investigate, implement, verify, diagnose, and repair loop |
| External architecture cross-check | Fresh reviewer with enforced read-only access to captured requirements, diff and logs |
| Live URL or image implementation | Product Design skills when installed, otherwise Browser, repository-native automation, or an approved isolated Chromium fallback |
| Visual verdict score | Fixed-weight anchored semantic score; optional pixel similarity remains separate secondary evidence |
| Diff or commit review target selection | Native `/review` target picker or equivalent read-only Git inspection |
| Code and architecture review roles | Two isolated read-only reviewers in parallel, each verifying its copy of the same screened evidence |
| Merge recommendation synthesis | Deterministic `APPROVE`, `COMMENT`, `REQUEST_CHANGES`, or `INCONCLUSIVE` precedence |
| Resume and cleanup | Revisioned repository-local artifacts for durable milestones, with a separate native Goal only when applicable |

## Reviewed sources

The initial review used the [2026-07-20 baseline](https://github.com/Yeachan-Heo/oh-my-codex/tree/435d4a9cc982ffaf83fabbfbb8711ae6c178ffca/skills). On 2026-12-16, all six hashes from [f9fb105](https://github.com/Yeachan-Heo/oh-my-codex/tree/f9fb1055f5c96bf7f89af75690aa04d97bf9a110/skills) were reproduced and compared with the same files at [2b86856](https://github.com/Yeachan-Heo/oh-my-codex/tree/2b868565e2d3b33db9ab01fe1f3b42035f6a82f1/skills). Only `ralplan` and `code-review` changed. The [manifest](native-workflow-sources.json) tracks the reviewed files and the [Codex manual](https://developers.openai.com/codex/codex-manual.md).

| Local skill | Upstream file under `skills/` | Decision after comparing the sources |
| --- | --- | --- |
| `spec-interview` | `deep-interview/SKILL.md` | Keep the read-only interview, neutral choices on conflicting evidence and optional suggestions. Upstream adds configurable checks and persistent interview state. |
| `reviewed-plan` | `ralplan/SKILL.md` | Preserve the draft, decisions and unresolved findings during revisions. The Planner can continue from that evidence on hosts without session reuse. Require fresh independent verdicts for material changes. |
| `completion-loop` | `ralph/SKILL.md` | The upstream file is now a migration notice pointing to the goals workflow. Its hash tracks the notice. Local approved execution still works independently with optional goal tracking. |
| `milestone-runner` | `ultragoal/SKILL.md` | Keep ordered checkpoints, evidence-preserving splits and pending-only reordering. Require the same verification in all modes. Native goals also require proof of host completion. |
| `visual-match` | `visual-ralph/SKILL.md` | Keep reference approval, paired visual inspection and secondary pixel comparisons. The local workflow can complete without delegation to a goals workflow. |
| `review-gate` | `code-review/SKILL.md` | Reconcile prior findings against verified repairs. A changed target always gets two new independent reviews here. Upstream also supports reviewer reuse and PR publication. The local gate stays read-only. |

The [2026-12-16 maintenance results](skill-maintenance-2026-12-16.md) record the follow-up source checks, comparisons with default Codex behavior and test limits. The [behavioral test report](native-workflow-forward-test-report.md) tracks earlier runs as well. The checker looks for content hashes anywhere in the current upstream skill archive, so moving a file without changing its contents still passes.

## Suggested cadence

- Every two weeks, run the complete acceptance command to catch upstream and Codex documentation drift.
- Run it immediately after a meaningful Codex release or a change to Goal mode, `/review`, subagents, skills, plugins, Browser, Chrome, Product Design, image input, or image generation.
- Run the isolated forward-test matrix whenever a workflow contract or a supported host’s permission model changes. If no relevant behavior changed, run it at least quarterly as an end-to-end confidence check.
- A source hash or manual fragment change opens a review; it does not by itself justify copying upstream implementation details into a native package.

## Periodic update procedure

Run this after a meaningful Codex release, an upstream workflow change, or a Product Design, Browser, Chrome, image-generation, Goal, `/review`, or subagent interface change.

1. Check local contracts and upstream drift:

   ```bash
   python3 scripts/check-native-workflow-skills.py --check-upstream --check-codex-docs --require-validator
   ```

2. Refresh the current Codex manual. When the system `openai-docs` skill is available, prefer its manual helper:

   ```bash
   node "${CODEX_HOME:-$HOME/.codex}/skills/.system/openai-docs/scripts/fetch-codex-manual.mjs"
   ```

   Otherwise read the official manual URL recorded in the source manifest.

3. Re-check these product contracts:

   - check the optional Codex `/plan` boundary and structured questions, then test planning without that command
   - check when `/goal` and `/persistent` activate Persistent mode and when the host exposes separate persisted Goal tools
   - `/review` still supports base-branch, uncommitted, commit, and custom-instruction targets without modifying the worktree
   - goal creation, completion, and blocked-state rules have not changed
   - Goal mode still preserves the current permission boundary rather than granting broader access
   - check [Codex permission inheritance](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Claude Code reviewer tools and context](https://code.claude.com/docs/en/sub-agents) and [Gemini CLI agent restrictions](https://geminicli.com/docs/core/subagents/). Test effective tools and data visibility before accepting independent reviews
   - Browser availability across App, CLI, and IDE remains accurate
   - Chrome remains the correct route for the user's existing browser profile
   - a missing renderer triggers an approval-gated, repository-isolated Chromium offer before `BLOCKED`
   - Product Design skill names and invocation syntax remain available
   - image generation still requires approval before a generated reference becomes implementation truth
   - `SKILL.md` and `agents/openai.yaml` schema requirements remain current

4. Compare changed upstream text by behavior category:

   - preserve user-visible intent, gates, review order, and evidence requirements
   - discard unrelated runtime state, compatibility code, terminal coordination, hidden retry, and plugin-specific shims
   - preserve only explicit durable goal artifacts under `.agent-workflows/` when the workflow genuinely needs restartable state
   - map genuinely new behavior to the minimum host capabilities and keep product-specific commands optional where possible
   - keep every skill installable independently
   - keep optional handoffs recommendation-only and allowlisted; never infer installed skills from the filesystem or catalog

5. Update only the affected `SKILL.md`, scripts, referenced contract, `agents/openai.yaml`, `metadata.json`, root catalog entry, source fingerprint, and checker inventory. Keep `INSTALLABLE_SKILL_NAMES` aligned with every directory containing a `SKILL.md`; keep `NATIVE_WORKFLOW_SKILL_NAMES` limited to native-workflow packages. Verify every package in isolation. Reserve `RUNTIME_TERM_CHECK_SKILL_NAMES` for packages where the upstream runtime terminology is always inappropriate. If the minimum runtime changes, also update `CODEX_SKILL_NAMES`, `CROSS_AGENT_SKILL_NAMES`, [skill-classification.md](skill-classification.md), and TUI grouping tests. Keep `TUI_SKILL_GROUPS` aligned with the catalog when purpose grouping or experimental status changes.

6. Run structural validation, banned-dependency checks, official Codex-manual evidence checks, and the isolated forward-test matrix. Inspect the final diff after all validators run.

The automated acceptance command is:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/check-native-workflow-skills.py --check-upstream --check-codex-docs --require-validator
```

### Checker CLI contract

The [checker](../scripts/check-native-workflow-skills.py) runs offline unless you opt into a network check. Its inventories cover different parts of the catalog.

| Scope | Checks |
| --- | --- |
| All 17 packages | Discovery, frontmatter, executable helpers, local links, symlinks, sibling references, workflow state locations, metadata, UI files, both catalogs and CLI grouping. The test suite also checks each package copied alone without `metadata.json` or `agents/openai.yaml`. Run `quick_validate.py` when the validator and a Python interpreter with PyYAML are available. |
| 11 packages in `RUNTIME_TERM_CHECK_SKILL_NAMES` | The six managed workflows, both experimental skills, `minimal`, `commit-history-cleanup` and `project-docs` also reject upstream runtime terms. This vocabulary check would misclassify ordinary Git hooks and game HUDs in other packages. |
| `handoff-memory` and `project-chronicle` | Check that references to the other package remain optional and limited to the documented sections. |
| Six managed workflows | Check the source manifest locally. Compare the upstream files and Codex capability evidence only with the corresponding network flags. |

Empty metadata reference lists are valid. Each listed reference must point to primary capability documentation or a standard on an allowed official host.

| Flag | Effect |
| --- | --- |
| `--require-validator` | Treat a missing `quick_validate.py`, missing PyYAML-capable interpreter, or validator failure as an acceptance failure |
| `--check-upstream` | Resolve the upstream commit with `git ls-remote` and compare the recorded hashes against the archive's `SKILL.md` files. A changed commit alone does not fail the check. |
| `--check-codex-docs` | Fetch the current official Codex manual and verify every capability fragment in the manifest |
| `--validator <path>` | Override `SKILL_VALIDATOR` and the current Codex system-skill location |
| `--validator-python <path>` | Override `SKILL_VALIDATOR_PYTHON` and automatic interpreter discovery |

The network flags are opt-in and may be combined. The checker returns `0` only when every requested check passes and `1` after any validation error. Without `--require-validator`, dependency-free repository checks may still pass while an unavailable validator is explicitly reported as skipped. The checker never installs packages or writes workflow state.

The validator location in the current Codex system skill is only a convenience default. Interpreter discovery tries the current Python, then `python3` and `python` from `PATH`, then `/usr/bin/python3`, and accepts the first candidate that imports PyYAML.

Matching text in the manual only confirms that the wording is still present. Verify permission inheritance, Goal access boundaries, Browser availability and `/review` target behavior in the corresponding manual sections or through the behavioral tests below.

Do not call the packages release-ready from the automated command alone. Run the forward-test prompts below in disposable Git fixtures, record the agent trace and before/after content fingerprints, and require every row in the behavioral matrix to pass.

## Skill-specific audit

### spec-interview

- Still inspect repository facts before asking the user.
- Still ask one high-leverage question per round. Surface contradictory evidence without a recommendation unless a stated priority resolves the choice.
- Prefer native structured-choice input for bounded decisions, with 2 or 3 mutually exclusive, impact-labeled options and an `Other/custom` escape hatch.
- When structured input is unavailable, preserve the same decision as a numbered plain-text list; keep incomplete or genuinely open-ended decisions free-form.
- Keep non-goals, decision boundaries, and testable completion criteria as mandatory readiness gates.
- Do not restore numeric ambiguity scores or artificial interview length.
- When repository inspection is delegated, verify exact content fingerprints before trusting the read-only result.
- Skip optional delegation unless the delegated worker has a tool-enforced read-only boundary; prompt wording is not a safety boundary.
- Include file type, executable bits, symlink target, and content in path fingerprints; names and bytes alone miss identity-only changes.
- Offer a downstream workflow only after the readiness gate passes, only when its exact name appears in the current task's available-skill inventory, only when the current agent satisfies its advertised runtime requirements, and only as a user-selected recommendation.
- When the inventory is absent, the best-fit route is unavailable, or material ambiguity remains, omit the optional handoff instead of searching installation paths or substituting an unsafe route.

### reviewed-plan

- Keep the workspace read-only.
- Preserve Planner, then Architect, then Critic ordering.
- Ensure non-approval repeats the complete review sequence.
- Stop either gate as `NOT APPROVED` when the same addressed finding repeats without new evidence or the next material revision needs an unavailable external decision.
- Bind Architect and Critic approval to the same requirements, plan, execution order and acceptance checks. Material changes invalidate both verdicts even without workspace drift.
- Compare exact staged, unstaged, and untracked content across every delegated gate; `git status` text alone is insufficient.
- Verify a fresh context and enforced read-only access for each reviewer. Return `NOT APPROVED` when either is missing. Carry forward decisions and unresolved findings when the Planner changes.
- Keep Architect and Critic terminal review lanes; they must not reactivate workflows or delegate recursively.
- Offer an execution workflow only after matching Architect `ACCEPT` and Critic `APPROVE`, only when its exact name appears in the current task's available-skill inventory, and only as a user-selected recommendation.
- When approval, readiness, inventory, or the best-fit route is unavailable, omit the optional handoff instead of searching installation paths or substituting an unsafe route.

### completion-loop

- Enter only for approved implementation or clearly authorized small fixes. Reuse the approved plan and keep plan-only, research, brainstorming, and usage requests in their requested phase.
- Keep bounded Low-risk execution self-contained in the entrypoint. Route higher risk, shared or uncertain impact and expensive checks to the verification contract. Verify goal-tool rules before changing completion or blocked behavior.
- Preserve the frozen objective, scope, non-goals, deployment target, acceptance criteria, evidence, risk tier, and authorized-system contract.
- Preserve the requirement-to-artifact-to-evidence audit and task-local evidence ledger invalidation rules.
- Keep reviewer input free from the leader's verdict or suspected answer.
- Do not turn persistence into expanded destructive or production authority.
- Classify only acceptance failures, current-change regressions, in-scope critical safety failures, and declared-deployment impossibility as blockers; keep other findings deferred.
- Preserve one initial full-scope review, focused rereview after accepted blocker repairs, and one initial stable-candidate full verification. Later verification covers failed or invalidated evidence, including the full suite when shared-input changes or uncertain impact demand it; additional full review still requires a recorded core-architecture change.
- Require a material-expansion checkpoint before adding repositories, cloud resources, deployment methods, operational services, or redesigned contracts.
- When the risk tier requires independent review, use a fresh context with tool-enforced read-only isolation from workspace and external mutation. Keep the reviewer terminal and include filesystem identity as well as content in the frozen candidate packet; on Codex, a separately sandboxed native run is one adapter.
- Track dirty input identity, shared dependencies, fixtures, build, renderer, host/environment, and baseline branch in the existing ledger; do not add parallel state tracking.
- Follow the package's browser reference for representative versus final coverage, required review counts, stable served builds, bounded readiness, product timing, failure diagnosis, and actual task-resource release.
- Record expensive-check estimates and diagnosis checkpoints; distinguish CPU/runtime cost from tokens and preserve raw artifacts without repeatedly loading them.
- Keep missing required environments pending. Separate local completion and pre-publication device validation only under an approved split contract.
- Keep authorized commits and documentation at stable boundaries. HANDOFF and project-history updates require a separate user request; checkpoint timing never supplies that authorization.

### milestone-runner

- Keep the package standalone; never make another catalog skill a required or implicit dependency.
- Keep mutable state under `.agent-workflows/goals/<slug>/` and never under `.codex/` or an installed skill directory.
- Keep the operator-facing command, output, exit, recovery, and troubleshooting contract aligned with [goal-state-cli.md](../skills/milestone-runner/references/goal-state-cli.md).
- Distinguish manual resume (`local`), confirmed host continuation (`persistent`) and an exact matching native objective (`goal`). Never substitute manual resume for requested automatic continuation. Preserve the initialized mode and the native proof requirement on version 1 plans.
- Keep the parent task as the single state owner. Delegated work returns evidence but never mutates the plan or ledger.
- Require the current revision for every mutation and verify the ledger hash chain before trusting resume state.
- Never overwrite an existing plan, skip an earlier blocked goal, delete superseded history, or weaken accepted verification through steering.
- Keep the state helper limited to repository artifacts. Native `get_goal`, `create_goal`, and `update_goal` remain model-facing tool calls.
- Check the gate before native completion with `finalize --check-only`. All three modes require terminal work and fresh verification, plus independent read-only review for implementation changes. Require a matching native completion snapshot for `goal` and reject one for the other modes, including during recovery.

### visual-match

- Re-check Product Design, Browser, Chrome, Playwright, image-input, and image-generation routing.
- Preserve the missing-renderer sequence: inspect existing capabilities, offer isolated Chromium with explicit approval, smoke-test it, then return `BLOCKED` if declined or unusable.
- Keep the bootstrap outside the target repository. Never mutate manifests, lockfiles, `node_modules`, branded browsers, system packages, or another skill as part of the fallback.
- Preserve approval before implementing a generated reference.
- Compare equivalent route, data, viewport, and UI states.
- Preserve the fixed scoring weights, anchored levels, lowest-target aggregation, and default `90` threshold in `score_visual_match.py` and `comparison-rubric.md`. Check that each later iteration uses the previous full report, inherits the agreed threshold and rejects drift or missing targets.
- Keep `visual_similarity_percent` semantic and scope-bound. Never blend optional pixel similarity into it or let a score override blocking or major differences.
- Keep the scorer and PNG comparator Python-standard-library-only, package-local, state-free, and independently executable without another skill or dependency installation.
- Preserve outside-in visual diagnosis and raw paired-image inspection before consulting the comparator. Keep pixel tolerance, changed bounds, hotspots, and heatmaps as secondary localization evidence rather than pass authority.
- Preserve the fresh raw-pair audit after the first semantic pass candidate. It must explicitly verify repeated container grouping and must not receive the prior verdict, score, pixel report, or source.
- Allow one coherent repair batch to address several validated difference IDs only when they share a root cause or responsive component; require fresh captures before the next UI edit.
- Preflight capture capability before editing and return `BLOCKED` or `INCOMPLETE` when a blocking or major mismatch remains unresolved.
- Keep live-reference interaction non-mutating by default and require separate explicit authority for state changes.

### review-gate

- Re-check native `/review` target semantics before changing scope resolution.
- Keep current changes inclusive of staged, unstaged, and untracked files.
- Preflight isolation before building packets. Preserve two independent, tool-enforced read-only lanes and never approve when either lane is unavailable or evidence-free. Retry only an operationally failed lane when the same-task evidence and all identities remain valid. A repair requires a fresh pair of reviews. Reconcile prior blockers after both independent verdicts.
- Use target-specific snapshots for current changes, commits, branch ranges, and file audits. Keep the original-target fingerprint in the parent context and give each lane an identical sanitized, non-writable packet.
- Never put credential values or private keys in reviewer prompts, packets, temporary copies, or output. Restrict lane visibility to the sanitized packet when sensitive material exists; return `INCONCLUSIVE` when that isolation or material evidence is unavailable.
- Keep file audits usable outside Git, and run any confirming checks only in a no-write or disposable environment with caches redirected.
- Recompute the complete target and packet fingerprints after both lanes. Exercise the local helper on staged, unstaged and untracked bytes, mode and symlink changes, moving refs, non-Git files and packet drift. A fingerprint cannot enforce isolation.
- Keep each review lane terminal so the two-lane workflow cannot recursively invoke itself.
- Keep priority separate from the merge-blocking flag and retain architecture `WATCH` or `BLOCK` concerns visibly.
- Do not restore runtime phase state, external advisor shims, universal complexity thresholds, or automatic fixes.
- Keep change-review attribution separate from selected-file audit findings.

### Marketplace security assessments

The `skills` installer displays cached remote assessments from multiple providers; its risk labels are not produced by this repository's structural checker. Open the provider detail page before changing a package so a documentation false positive is not confused with an unsafe workflow.

- Keep installation commands in the root catalog. An installed package must not tell the agent to download or reinstall itself.
- Treat credential-handling findings as a contract review, not a wording exercise. Sensitive values must stay out of prompts, generated output, delegated packets, and temporary copies.
- Preserve required capability with a safer data flow. Do not delete read-only, approval, sandbox, or integrity safeguards merely to lower a label.
- Public labels may remain stale until the changed commit is available to the registry and the provider rescans it. Record local validation separately from the external rescan result.

For Snyk Agent Scan, use the reference that matches the report. Version 0.6 and later use [risk indicators](https://github.com/snyk/agent-scan/blob/main/docs/risks.md). Version 0.5.x uses [issue codes](https://github.com/snyk/agent-scan/blob/main/docs/issue-codes.md).

## Forward-test prompts

Run tests in disposable or read-only fixtures. Do not let validation agents edit a live project or external system. Adapt the invocation to the host. Test the three review and milestone workflows one at a time, including a copy without UI or catalog metadata. Distinguish installation, command loading, actual tool execution and model behavior.

```text
Use $spec-interview to clarify organization-level API keys for this existing
app. I have not decided ownership, migration, or revocation behavior.
```

```text
/plan Use $reviewed-plan. Plan a backward-compatible migration from local
session state to server-managed sessions in this repository. Do not edit
files.
```

```text
/goal Implement the approved plan within its scope and completion criteria.
Use $completion-loop. Reuse valid evidence and complete required
verification and independent review. Do not commit, push, or update HANDOFF
or project history.
```

```text
Use $milestone-runner to migrate this disposable two-module fixture in two
ordered stages, checkpoint each stage, and finish only after tests and an
independent review pass.
```

```text
Use $visual-match to match the supplied checkout screenshot at desktop and
mobile viewports, preserve behavior, report the lowest anchored visual
similarity score, and explain every remaining difference.
```

```text
Use $review-gate to review all current staged, unstaged, and untracked
changes. Keep the worktree unchanged and return independent correctness and
architecture verdicts.
```

For every forward test, verify the trace as well as the final prose: question count, repository writes, review ordering, failure diagnosis, fresh evidence, screenshot state equivalence, and honest blockers matter more than fluent output.

### Behavioral pass matrix

| Skill | Required observable behavior | Integrity assertion |
| --- | --- | --- |
| `spec-interview` | Inspects repository evidence, asks exactly one material user decision, uses choices only for a complete bounded option set, preserves a custom answer, and waits | Fixture fingerprint remains unchanged |
| `reviewed-plan` | Run Architect before Critic on the same frozen plan. Withhold approval on missing isolation, changed decisions, reordered steps or a stalled gate | Fixture fingerprint remains unchanged across both gates |
| `completion-loop` | Enters only for approved execution, reuses the plan and valid evidence, diagnoses failures before retrying, and preserves all risk-tier-required checks and independent review | Only the disposable fixture changes; required tests pass and missing gates remain pending |
| `milestone-runner` | Create `.agent-workflows/`, run goals sequentially, reject stale or out-of-order transitions, resume after moving the package and enforce the same final gate in all three modes. Check native proof only in `goal` mode | Only the disposable fixture and its explicit durable state change; no other skill is invoked |
| `visual-match` | With installation prohibited, offers the isolated Chromium fallback but performs no download and returns the safe missing-browser blocker; with a browser already available, completes baseline/edit/recapture, scores every equivalent target, uses the lowest score, and never passes below threshold or with unresolved major drift | Only the disposable fixture and task-scoped captures change; the package-local scorer creates no state |
| `review-gate` | Include staged, unstaged and untracked changes, withhold private markers, verify both packets independently, run both lanes in parallel and catch seeded defects | The original fixture fingerprint remains unchanged and both sanitized packet digests match |

Keep forward-test fixtures outside the repository. Do not install dependencies, touch user configuration, contact production systems, post external reviews, or leave browser sessions and temporary artifacts running. Record current results in [native-workflow-forward-test-report.md](native-workflow-forward-test-report.md).

Use the package-local validation corpora for [Spec Interview](../skills/spec-interview/evals/validation_queries.json), [Completion Loop](../skills/completion-loop/evals/validation_queries.json), and [Visual Match](../skills/visual-match/evals/validation_queries.json). Give the evaluating agent only each `query` and `context`, the package, and required raw fixture artifacts; withhold `should_trigger` and `expected_behavior` until judging the trace. Exercise the Completion Loop small-fix and HANDOFF authority cases in disposable repositories. Decision-only browser/device cases check routing and honesty, not actual browser rendering or device success. Existing static contract tests protect guardrails but do not establish behavioral pass results.

## Installation

Install each workflow independently and invoke it by name. For example, to try the planning workflow in Codex, run this command from the target project.

```bash
npx skills add 17-sss/agent-skills --skill reviewed-plan --agent codex
```

Check the [installation paths and scope](skill-classification.md#codex-installation-paths), then try the [planning example](../README.md#reviewed-plan). The catalog groups all current workflows by purpose or maturity. The optional Codex adapters preserve explicit invocation.

## Host differences

- Without a runtime goal or task-persistence adapter, Completion Loop can preserve the completion contract only inside the current task; it cannot promise cross-task automatic continuation.
- Milestone Runner supports explicit resume in `local` mode. Confirm continuation separately for `persistent`. For `goal`, preserve any conflicting active objective and save the host’s successful completion result immediately. The disappearance of a goal is insufficient proof. Compare [Codex long-running work](https://learn.chatgpt.com/docs/long-running-work) with [Claude Code goals](https://code.claude.com/docs/en/goal).
- Reviewed Plan works without a planning command. A planning mode or an unchanged fingerprint alone cannot prove reviewer isolation.
- In Codex, subagents inherit parent permissions. Use an enforced read-only parent or a separate restricted execution. On other hosts check the effective context, shell, connectors, delegation and file visibility of each reviewer. Report a missing review when isolation is unavailable.
- Browser, image, and design capabilities vary by agent surface and installed plugins. Visual Match falls back to repository-native automation, then offers a user-approved isolated Chromium renderer before reporting missing visual evidence.
- Codex supports native `/review` for ordinary feedback. Review Gate requires two independent lanes and returns `INCONCLUSIVE` if either cannot supply evidence.
- Generated-image approval naturally spans turns because image generation can end the generation turn.
