---
name: reviewed-plan
description: Use when the user requests consensus planning or a reviewed implementation plan for architecture, high-risk changes or a handoff. Stay read-only. Approval requires fresh, isolated Architect and Critic reviews in sequence.
---

# Reviewed Plan

Stay read-only. Do not edit project files, generate artifacts, format, install or implement. Use the host's planning surface if available (in Codex, `/plan $reviewed-plan <task>`). No planning command or companion skill is required.

## Preflight

Require two fresh, independent reviewers. Use isolated subagents or separate sessions with tool-enforced read-only access. Before preparing reviews, verify the [effective permissions and inputs](references/review-contracts.md#workspace-integrity) for each role. A read-only prompt is insufficient. Reviewers may not start other workflows or delegate recursively. Never simulate an independent verdict or reuse the author's context.

If isolation is unavailable, a gate fails or returns no evidence, stop with `NOT APPROVED`. Name the missing gate and return any provisional plan already available. Do not spend review rounds on a missing capability.

Use the role and integrity checks in [review-contracts.md](references/review-contracts.md). Capture the initial workspace content fingerprint. Compare it before and after each gate and before handoff. On drift, stop with `NOT APPROVED`, discard affected verdicts, report changed paths and preserve the user's files.

## Run the review sequence

1. **Planner** (may be the author) checks instructions, docs, code, tests and repository patterns. Verify version-sensitive facts against authoritative sources. Separate observations, inferences and open decisions. Ask one focused question if the answer materially changes scope, architecture, safety or acceptance. Draft the handoff below.
2. **Architect** reviews the frozen revision. On `REVISE`, fix actionable blockers through Planner and repeat Architect. Only `ACCEPT` opens the next gate.
3. **Critic** evaluates the same revision. On `APPROVE`, check integrity and hand off. On `ITERATE` or `REJECT`, first apply the stop rules below. If actionable, revise through Planner, then repeat Architect before Critic.

Never run Architect and Critic in parallel. Bind both verdicts to one immutable revision of the requirements, plan, step order and verification criteria. Any material change invalidates both verdicts even if no file changed. Return to Planner and seek fresh reviews. Pure formatting may preserve approval only if meaning and order are unchanged.

## Stop rules

- At either gate, stop with the best plan marked `NOT APPROVED` if progress requires an external decision or evidence that is unavailable. Name the blocker and what would resolve it. A rejection alone never authorizes another attempt.
- Request all currently identifiable blocking findings in one pass. Recheck fixes and their regressions. Keep unrelated preferences out of the revision loop. Stop if a reviewer repeats an addressed blocker and supplies no new repository evidence, changed constraint or unresolved decision.
- Limit the Critic-driven re-review loop to five iterations. Pre-acceptance Architect review is still progress-bounded. Revisions before the first Architect `ACCEPT` do not consume an iteration. The first Critic verdict is the baseline review and does not consume one.
- Each actionable Critic non-approval starts one re-review iteration through Planner and Architect, including any Architect revisions. Count the iteration as completed only after the subsequent Critic verdict. Stop as `NOT APPROVED` after five completed Critic-driven re-review iterations without `APPROVE`. Include remaining findings.

## Produce the handoff

Give requirements and non-goals, testable acceptance criteria, file and symbol evidence, ordered steps, decisions and tradeoffs, risks, mitigations, verification commands and expected results, unresolved assumptions, verdicts for the revision and the implementation stop condition. Stop before execution.

For authentication, security, migration, destructive changes, public contracts, compliance or production risk, include explicit drivers, two viable options or why alternatives fail, failure scenarios, rollback or containment, and applicable unit, integration, end-to-end and operational checks.

## Offer an optional next workflow

Offer at most one best-fit workflow and one genuinely applicable alternative only after Architect `ACCEPT` and subsequent Critic `APPROVE` on the same executable revision, with no material decision outstanding. Omit suggestions for `NOT APPROVED`, missing gates, unresolved decisions, or a user request to stop. Never invoke or install the next workflow automatically.

Use only the current task's available-skill inventory and the advertised runtime requirements to establish availability. Do not inspect the filesystem, installation directories, catalog, or downstream skill contents. If availability or compatibility is unclear, make no suggestion. The user must explicitly choose and invoke a suggestion later.

| Approved handoff | Best-fit suggestion |
| --- | --- |
| Multiple ordered, independently verifiable, restartable stages | `$milestone-runner` |
| One coherent outcome with concrete acceptance and verification criteria | `$completion-loop` |

Do not substitute a weaker route merely because the best fit is unavailable. A missing `$milestone-runner` permits `$completion-loop` only when the plan can safely execute as one goal. Render a copyable invocation in the current agent's supported syntax and stop before implementation.
