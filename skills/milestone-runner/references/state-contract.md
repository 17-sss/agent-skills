# Durable state contract

Only the parent task writes plan state. Keep it in the target repository so a later task can resume with a standalone copy of this package and the capabilities required by the recorded mode.

## Directory

```text
.agent-workflows/
  goals/
    .init.lock
    <slug>/
      brief.md
      goals.json
      ledger.jsonl
      .state.lock
      .pending-transaction.json  # transient; present only during recovery
```

- `<slug>` must be lowercase kebab-case and at most 64 characters.
- `goals/.init.lock` serializes descriptor-relative, no-overwrite plan publication.
- Initialization publishes a completed temporary plan with the platform's atomic no-replace directory primitive. If that primitive is unavailable, it stops without publishing state.
- `brief.md` presents the objective and constraints. Only the Markdown comparison normalizes line endings. Use the exact objective in `goals.json` for native completion proof.
- `goals.json` is the current plan projection and contains a monotonic `revision`.
- `ledger.jsonl` is an append-only logical audit trail. Every event contains the prior event hash. Read one JSON object per physical line. Older records may contain literal Unicode line separators inside strings. The helper reads both literal and escaped forms without changing event hashes.
- `.state.lock` serializes local mutations where the platform supports file locking.
- `.pending-transaction.json` makes an interrupted two-file mutation recoverable. The next locked command proves that it is the immediate successor of the current plan and ledger (or the identical already-written projection) before rolling it forward.
- Do not put mutable workflow state under `.codex/`, a skill installation directory, or a user-global directory.
- Do not create `.agent-workflows/` for a workflow that has no durable state.

The helper never edits `.gitignore`. Whether the target repository tracks these artifacts is a repository or user decision. Do not silently hide durable plan state from version control.

## Initialization input

Choose the mode explicitly for new plans. The helper cannot detect or change the host mode.

| Mode | Host contract |
| --- | --- |
| `--mode goal` | CLI default for existing callers. Requires an exact native objective and a successful completion result. |
| `--mode persistent` | Confirmed host continuation without a separate goal. No native snapshot. |
| `--mode local` | Continue within this invocation. Later sessions resume manually with `status` and the same slug. No native snapshot or automatic restart. |

Version 2 binds `mode` to the creation event. Version 1 plans retain their original schema, hashes and native completion requirement. If the installed helper does not recognize a plan's mode, preserve the files and use a compatible version. Never change the stored mode.

Pass a UTF-8 JSON object to `init --spec`.

```json
{
  "objective": "Complete the migration without changing the public API.",
  "constraints": [
    "Preserve backward compatibility.",
    "Do not change production data directly."
  ],
  "verification": [
    "The focused migration tests pass.",
    "The full typecheck and build pass."
  ],
  "goals": [
    {
      "id": "G001",
      "title": "Lock the migration contract",
      "objective": "Add regression coverage for the current behavior.",
      "acceptance_criteria": [
        "The old and new representations are covered."
      ],
      "verification": [
        "Run the focused migration test command."
      ]
    }
  ]
}
```

All strings must contain a non-whitespace character. The top-level `objective` retains its exact text, including leading and trailing whitespace and line endings. If an older plan already lost whitespace and no longer matches the host objective, stop before completing the host goal. Preserve the plan, ledger and proof unchanged. Goal IDs must match `G` followed by at least three digits and must be unique. The helper preserves the declared order and initializes every goal as `pending`.

## Completion evidence

Pass this shape to `checkpoint --status complete --evidence-file`:

```json
{
  "summary": "The compatibility adapter and regression coverage are complete.",
  "artifacts": ["src/adapter.ts", "tests/adapter.test.ts"],
  "checks": [
    {
      "name": "focused tests",
      "status": "passed",
      "evidence": "12 tests passed"
    }
  ],
  "residual_risks": []
}
```

Completion requires at least one passing check, no failed check, and concrete artifacts or an explicit observation artifact. Use a repository-relative file, command output, screenshot, or named inspection result as evidence.

## Blocker evidence

Pass this shape to `checkpoint --status blocked --evidence-file`:

```json
{
  "summary": "The local fixture cannot reproduce the provider callback.",
  "blocker": "A credential-gated provider sandbox is required.",
  "attempts": ["Validated the local mock path", "Checked available test fixtures"],
  "needed_action": "Provide access to the provider sandbox or approve a recorded fixture."
}
```

A failing check, uncertainty, or slow progress is not automatically a blocker. Exhaust safe in-scope alternatives first.

## Independent review

For implementation changes use a fresh reviewer with only the frozen evidence and no author conversation, further delegation, workspace writes or external mutations. Verify actual tool, shell and connector permissions. In Codex use a read-only parent or a separate read-only run because subagents inherit the parent sandbox. A prompt alone is insufficient.

Bind the verdict to the reviewed candidate, including file types, modes, symlink targets and content of relevant tracked and untracked files. Recheck this fingerprint before finalizing. Exclude bookkeeping changes only. Discard stale evidence and repeat affected checks and review on drift. The helper validates recorded evidence, but only the operator can verify that the checks and isolated review actually ran.

## Final quality gate

Use this shape for `finalize --quality-gate-file`. Add `--check-only` to validate the local gate before any native completion.

```json
{
  "status": "passed",
  "implementation_changed": true,
  "requirements": [
    {
      "requirement": "Complete the migration without changing the public API.",
      "status": "proved",
      "evidence": "The final diff preserves the public API."
    },
    {
      "requirement": "Preserve backward compatibility.",
      "status": "proved",
      "evidence": "Compatibility tests passed against both representations."
    },
    {
      "requirement": "Do not change production data directly.",
      "status": "proved",
      "evidence": "All migration checks ran against disposable fixtures without production access."
    },
    {
      "requirement": "The old and new representations are covered.",
      "status": "proved",
      "evidence": "Regression cases exercise both representations."
    }
  ],
  "verification": [
    {
      "name": "The focused migration tests pass.",
      "status": "passed",
      "evidence": "The focused migration suite passed."
    },
    {
      "name": "The full typecheck and build pass.",
      "status": "passed",
      "evidence": "Typecheck and build exited successfully."
    },
    {
      "name": "Run the focused migration test command.",
      "status": "passed",
      "evidence": "The declared command passed."
    }
  ],
  "review": {
    "status": "passed",
    "evidence": "An independent read-only review of the verified candidate found no blocking issue."
  },
  "residual_risks": []
}
```

Copy the plan objective, each constraint and each completed goal's acceptance criteria from `goals.json` into separate `requirement` entries. Use the exact text. A trimmed objective fails even in `--check-only`. Use each declared global and completed-goal verification string as its exact verification `name`. The helper rejects missing or duplicate coverage.

Set `implementation_changed` to `true` when implementation artifacts changed; its review must then be `passed`. Set it to `false` for a non-implementation workflow and use review status `not_required` with a concrete explanation. Every listed requirement must be `proved` and every verification item must be `passed`.

For `local` and `persistent`, finalize without a snapshot. For `goal`, save the host's actual completed goal object (in Codex, the successful `update_goal` result) before making another goal query. A later `get_goal` may return no active goal. The helper accepts either one direct goal object or one top-level `goal` object, rejects ambiguous nested candidates, and requires status `complete` with an objective matching either the stored objective or the generated aggregate goal exactly. Neither snapshot field is trimmed. A cleared objective, a command name or a self-authored status cannot serve as completion proof.

## Commands

Run every command with `--repo-root <repo>`. Mutations after initialization require the current revision from `status`. See [goal-state-cli.md](goal-state-cli.md) for output fields, exit behavior, recovery semantics, platform boundaries, and troubleshooting.

```text
goal_state.py --repo-root <repo> init --slug <slug> --mode <goal|persistent|local> --spec <file>
goal_state.py --repo-root <repo> status --slug <slug>
goal_state.py --repo-root <repo> validate --slug <slug>
goal_state.py --repo-root <repo> start --slug <slug> --expected-revision <n> [--goal-id G001]
goal_state.py --repo-root <repo> checkpoint --slug <slug> --expected-revision <n> --goal-id G001 --status complete|blocked --evidence-file <file>
goal_state.py --repo-root <repo> resume --slug <slug> --expected-revision <n> --goal-id G001 --reason <text>
goal_state.py --repo-root <repo> append --slug <slug> --expected-revision <n> --goal-file <file> --reason <text>
goal_state.py --repo-root <repo> replace --slug <slug> --expected-revision <n> --goal-id G001 --goal-file <file> [--goal-file <file> ...] --reason <text>
goal_state.py --repo-root <repo> reorder --slug <slug> --expected-revision <n> --order G003 G002 --reason <text>
goal_state.py --repo-root <repo> finalize --slug <slug> --expected-revision <n> --quality-gate-file <file> [--check-only | --goal-snapshot-file <file>]
```

Each `--goal-file` contains one new initialization goal with a fresh ID. Replacement is limited to `pending` or `blocked` work. The original entry remains `superseded`. For a split, supply multiple files in execution order. Together they must retain every original acceptance criterion and verification string verbatim. `reorder` requires every pending ID exactly once and leaves all other entries in place.
