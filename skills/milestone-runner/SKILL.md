---
name: milestone-runner
description: Run explicitly requested multi-stage work with one active milestone, durable repository checkpoints and a final verification gate. Resume manually or use confirmed host continuation or a native goal. Implementation changes require independent read-only review.
---

# Milestone Runner

Keep this package standalone. Do not invoke or require another skill. The parent task alone writes `.agent-workflows/goals/<slug>/` in the target repository. Never use a skill installation or `.codex/` for mutable progress. Respect existing permissions, user changes and scope throughout.

## Choose or resume a plan

1. Inspect instructions, worktree, relevant code, tests and accepted requirements. Resolve ambiguity that affects scope, safety or proof before creating state. Check for an existing plan. Read the [state contract](references/state-contract.md) before changing it.
2. On resume run `status`, read the brief, current goal and recent ledger entries, and reconcile them with the current files and user steering. Use `goals.json` for exact objective text across platforms. Keep the recorded `mode` and recheck its prerequisites. Never reinitialize or switch modes to bypass a missing tool or gate.
3. At start and on resume, inspect any separate host goal first. In Codex, call `get_goal` when exposed. Preserve and report conflicting objectives. Stop if a required capability is missing or an active objective cannot be reconciled. Neither a `/goal` command nor missing tools establish Persistent mode.
4. For a new plan select the applicable mode below. Never silently substitute local checkpoints for requested native tracking or automatic continuation.
   - **Separate native Goal** (`goal`). Use a matching active goal or an explicitly requested new one. Require tools to inspect the objective and return completion proof. Match the plan objective or generated `aggregate_goal` exactly. For a new goal, verify creation is available and authorized before initialization. Invoking this skill alone does not authorize creation.
   - **Confirmed Persistent mode without a separate goal** (`persistent`). Require active host-managed continuation. Use repository checkpoints directly.
   - **Manual resume** (`local`). Use `--mode local` when no native goal or automatic continuation applies, even if inactive goal tools are installed. Continue all authorized steps in this invocation. After interruption, resume explicitly from the same repository and slug. Never promise automatic continuation.
5. Initialize only new work. Prepare JSON with the stable objective, constraints, global checks and ordered, independently verifiable milestones. Run the [helper](references/goal-state-cli.md) and inspect `brief.md`, `goals.json` and `ledger.jsonl`. Only after successful initialization, create a requested new native goal with `aggregate_goal` (Codex `create_goal`) if still absent. Neither `local` nor `persistent` may create, complete or simulate a native goal.

```text
python3 <skill-dir>/scripts/goal_state.py --repo-root <repo> init --slug <slug> --mode <goal|persistent|local> --spec <spec.json>
```

## Execute one goal at a time

Run `status` before each mutation and pass its `revision` as `--expected-revision`. Re-read on conflict. Locked commands can roll forward a validated pending transaction after interruption.

- Start the first `pending` goal with `start`. Continue an `in_progress` goal directly after checking existing work. Run `resume` on a blocked goal only when the blocker changes.
- Implement against that goal's acceptance criteria. Run focused verification, then broader checks in proportion to risk. Record [checkpoint evidence](references/state-contract.md) with `checkpoint --status complete` only when every criterion is proved.
- If safe alternatives are exhausted, checkpoint `blocked` with attempts and the minimum needed action. Never skip past the blocker. A local blocker can coexist with an active native goal. Follow the host's blocked-state rules and never clear a goal implicitly.
- Apply user steering to the remaining work. Use `append` for newly required work, `replace` for a pending or blocked goal, repeated `--goal-file` for a split, or `reorder` with all pending IDs. Record why, preserve accepted constraints and checks, and revisit affected completed work through a new goal. Never edit history or let another writer change state.

## Final verification

1. When all goals are complete or explicitly superseded, inspect the original brief, full ledger, final diff and working tree. Rerun the broadest applicable checks on the final candidate. Map exact requirements and declared checks to fresh evidence using the [quality gate](references/state-contract.md).
2. In every mode, implementation changes require a fresh independent review with [tool-enforced read-only isolation](references/state-contract.md#independent-review). Supply accepted requirements, captured candidate bytes or diff, a deterministic fingerprint and verification output. Withhold the desired verdict. Recheck the candidate after review. Fix blockers, rerun affected checks and repeat review after any implementation change. Missing isolation or review leaves the run incomplete.
3. Copy the objective from `goals.json` into the quality gate verbatim, including leading and trailing whitespace. Run `finalize --check-only` with the gate and current revision. This checks local evidence without completing anything. Reconcile any changed inputs before proceeding.
4. **Goal mode only**. Confirm the exact active objective again against `objective` or `aggregate_goal` in `goals.json`. Stop and report any mismatch, even whitespace. Complete the matching goal with the host (in Codex, `update_goal` with `complete`). Save that successful result immediately in a private temporary file for `--goal-snapshot-file`. A later query may be empty. Reuse a saved matching completion after an interrupted finalization only if the reviewed candidate and evidence remain current.
5. Run `finalize` with the same gate and revision, including the snapshot only for `goal`. Verify with `validate` and `status`. Report plan path, mode, status, goal IDs by outcome, changed artifacts, checks, review, risks and any remaining blocker or skipped verification. The ledger alone cannot establish completion.
