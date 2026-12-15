---
name: milestone-runner
description: Run an explicitly requested multi-stage outcome with durable repository checkpoints, one active milestone, safe resume and a final verification gate. Use for restartable work in Codex Persistent mode or with a separate native Goal.
---

# Milestone Runner

Keep this package standalone. Do not invoke or require another skill. The parent task alone writes `.agent-workflows/goals/<slug>/` in the target repository. Never use a skill installation or `.codex/` for mutable progress. Respect existing permissions, user changes and scope throughout.

## Choose or resume a plan

1. Inspect instructions, worktree, relevant code, tests and accepted requirements. Resolve ambiguity that affects scope, safety or proof before creating state. Check for an existing plan. Read the [state contract](references/state-contract.md) before changing it.
2. On resume run `status`, read the brief, current goal and recent ledger entries, and reconcile them with the current files and user steering. Keep the recorded `mode` and recheck its prerequisites below. Never reinitialize or switch modes to bypass a missing tool or gate.
3. For a new plan choose the mode from the actual host. The spelling of `/goal` alone is ambiguous. At start and on resume, check for a conflicting active objective whenever separate goal tools are exposed. If the host no longer supports the recorded mode, preserve the plan and report the missing prerequisite.
   - **Separate native Goal** (`goal`). Call `get_goal` first. Keep an active goal only if its objective exactly matches the plan objective or generated `aggregate_goal`. Preserve any conflicting goal and report the conflict. If none exists, use `create_goal` with the helper's `aggregate_goal` only when the user explicitly requested a native goal and the tool permits creation. Invoking this skill alone does not authorize creation.
   - **Confirmed Persistent mode without a separate goal** (`persistent`). Use the repository checkpoints directly. Do not create, complete or simulate a native goal.
   - **Neither confirmed**. The bundled CLI can still inspect records and support manual handoff on another agent. Continue authorized local work where possible. Report that automatic continuation and native completion are unavailable. Missing tools alone never establish Persistent mode.
4. For new durable work, prepare the initialization JSON with the stable objective, constraints, global checks and ordered, independently verifiable milestones. Run the [helper](references/goal-state-cli.md) and inspect `brief.md`, `goals.json` and `ledger.jsonl`. Create a requested native goal only after successful initialization.

```text
python3 <skill-dir>/scripts/goal_state.py --repo-root <repo> init --slug <slug> --mode <goal|persistent> --spec <spec.json>
```

## Execute one goal at a time

Run `status` before each mutation and pass its `revision` as `--expected-revision`. Re-read on conflict. Locked commands can roll forward a validated pending transaction after interruption.

- Start the first `pending` goal with `start`. Continue an `in_progress` goal directly after checking existing work. Run `resume` on a blocked goal only when the blocker changes.
- Implement against that goal's acceptance criteria. Run focused verification, then broader checks in proportion to risk. Record [checkpoint evidence](references/state-contract.md) with `checkpoint --status complete` only when every criterion is proved.
- If safe alternatives are exhausted, checkpoint `blocked` with attempts and the minimum needed action. Never skip past the blocker. A local blocker can coexist with an active native goal. Follow the host's blocked-state rules and never clear a goal implicitly.
- Apply user steering to the remaining work. Use `append` for newly required work, `replace` for a pending or blocked goal, repeated `--goal-file` for a split, or `reorder` with all pending IDs. Record why, preserve accepted constraints and checks, and revisit affected completed work through a new goal. Never edit history or let another writer change state.

## Final verification

1. When all goals are complete or explicitly superseded, inspect the original brief, full ledger, final diff and working tree. Rerun the broadest applicable checks on the final candidate. Map exact requirements and declared checks to fresh evidence using the [quality gate](references/state-contract.md).
2. For implementation changes obtain a fresh independent Codex review under an enforced read-only sandbox. Supply accepted requirements, captured candidate bytes or diff, a deterministic fingerprint and verification output. Withhold the desired verdict. Fix blockers, rerun affected checks and repeat review after any implementation change. Missing isolation or review leaves the run incomplete.
3. Run `finalize --check-only` with the quality gate and current revision. This checks local evidence without completing anything. Reconcile any changed inputs before proceeding.
4. **Goal mode only**. Confirm the exact active objective again. Only now call `update_goal` with `complete`. Save that successful result immediately in a private temporary file for `--goal-snapshot-file`. A later query may be empty. Reuse a saved matching completion after an interrupted finalization only if the reviewed candidate and evidence remain current.
5. Run `finalize` with the same gate and revision, including the snapshot only for `goal`. Verify with `validate` and `status`. Report plan path, mode, status, goal IDs by outcome, changed artifacts, checks, review, risks and any remaining blocker or skipped verification. The ledger alone cannot establish completion.
