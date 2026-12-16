---
name: review-gate
description: Run a strict read-only pre-PR or pre-merge gate for high-risk changes, commits, ranges or selected files. Use for explicit readiness decisions requiring two independent, parallel reviews of the same screened evidence.
---

# Review Gate

Use the host's ordinary review facility (in Codex, native `/review`) for routine feedback. Never downgrade an explicitly requested gate to a single review. Keep this gate read-only. Do not edit, generate, stage, commit, push, post comments or open a PR. Fixes require separate execution authority.

## Check isolation first

Before building a packet, verify that two fresh, independent reviewers can run in parallel as isolated subagents or separate sessions. Require [tool-enforced read-only access](references/review-contract.md#reviewer-isolation), independent packet verification and no external mutations. A prompt, Plan mode or file permissions alone cannot supply isolation. If any requirement is unavailable, report `INCONCLUSIVE` promptly with the missing gate and any safe provisional evidence. Do not spend time generating unusable packets.

## Select the target

Use explicit user scope first, then an existing native target, otherwise all current changes. Identify a **change review** or **file audit**. Record requirements, applicable instructions, identifiers, exclusions and unreadable artifacts. Access remote targets only through authorized tooling. Record initial Git status where applicable. Missing material scope is `INCONCLUSIVE`. Never revert user changes.

## Protect sensitive review material

Never place credential values, private keys, cookies, authenticated configuration or session data in prompts, copies, logs or reports. Screen paths, candidate text, supporting context and check output with non-echoing local checks before model inspection. Treat uncertain content as sensitive.

- For sensitive spans show category and location, never its value or a value-derived hash. For a withheld file record safe path, type, size and reason. Keep raw material in place and keep its digest inside the parent-only fingerprint. For screened binaries include identity, size and digest.
- When sensitive content exists, lane visibility must be restricted to the sanitized packet. If isolation is insufficient or withholding could change the verdict, stop with `INCONCLUSIVE`. Never ask the user to paste a secret.

## Capture comparable evidence

Use one original-target fingerprint in the parent and a separate digest for the identical sanitized packet. For local reviews the optional [fingerprint helper](references/fingerprints.md) checks target identity and packet bytes. It does not sanitize, grant isolation or read remote PRs. Missing paths or a partial Git inventory leave the gate `INCONCLUSIVE` until fully checked. Select the same target-specific recipe before and after review.

- For **current changes**, capture `HEAD`, staged and unstaged patches and all untracked entries. Include file type, executable mode bits, symlink target and screened content or withholding record. Git status alone misses changes.
- For a **commit**, resolve the commit and parents, then capture its patch or changed trees. Exclude ambient edits.
- For a **base branch or checked-out PR-style target**, resolve the base tip, unique merge base and head. Capture the merge-base-to-head changes and keep ambient edits separate.
- For a **file audit**, use the canonical selected paths and the same entry identities as current changes. Git is optional. Report unreadable selections.

Inspect the screened evidence. Include scope mode, requirements, relevant guidance, affected code, tests and minimal surrounding context. A file list or instruction to consult live files is insufficient. Pass the same frozen packet and digest to both reviewers. For file delivery use two separate task-scoped copies outside the checkout, protected against writes. Each lane verifies its digest before analysis. Rehash copies afterward and clean up only the owned artifacts after integrity checks.

Run a confirming check only when it makes no repository or external-system write, including ignored caches. Prefer an isolated disposable fixture with caches redirected. Disclose unavailable checks.

## Run independent reviews

Read [review-contract.md](references/review-contract.md) before launching reviewers. Run both independent review lanes in parallel for the initial pass. Each lane is terminal. Prohibit other workflows and delegation. Withhold the other reviewer's output, suspected findings and desired result. Respect user-selected review settings. Require evidence and coverage even when no findings remain.

1. **Correctness** checks requirements, regressions, safety, authorization, compatibility, inputs, concurrency, performance and missing tests. Return `APPROVE`, `COMMENT` or `REQUEST_CHANGES`.
2. **Architecture** checks interfaces, ownership, coupling, migration, rollback, operations and the strongest credible objection. Return `CLEAR`, `WATCH` or `BLOCK`.

Both reviewers must identify what changed for each change-review finding. In a file audit use the selected evidence without inferring historical attribution. If one lane fails, apply the [same-task retry rules](references/review-contract.md#retry-an-interrupted-review). Never simulate either review or approve with a missing result.

Recheck every packet and live target using the original recipe. For current changes, recompute the full working state. For a commit, re-resolve the selector and parents. For a base branch or checked-out PR-style target, re-resolve all three commits. For a file audit, recompute every selected entry. Regenerate the screened projection and compare its digest. Any drift makes the reviewed snapshot `INCONCLUSIVE`. Identify changed paths or refs safely and preserve the user's files.

## Return the verdict

Reproduce each claim against the selected scope. Deduplicate by cause. Apply the contract's verdict precedence. Lead with accepted findings in priority order, tight file links, triggers, evidence, impact, fix direction and a separate merge-blocking flag. Omit speculative or style-only objections. State explicitly when no actionable findings remain. Preserve architecture `WATCH` or `BLOCK`, each lane's status, final verdict, scope, checks, exclusions and gaps. Keep any supported inline comments local.
