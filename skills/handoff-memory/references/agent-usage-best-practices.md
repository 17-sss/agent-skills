# Agent Usage Best Practices

Use this guide when an agent is actively relying on `handoff-memory` during normal work.

## Core Rule

Prefer one canonical handoff per active scope.

- Repo work: update `docs/HANDOFF.md`
- Workspace-wide cross-repo work: update `_memory/HANDOFF.md`
- Workstream-specific cross-repo work: update `_memory/workstreams/<name>/HANDOFF.md`
- Only touch `_memory/WORKSPACE.md`, `_memory/DECISIONS.md`, or `_memory/PATTERNS.md` when durable shared context changed
- Use `_memory/workstreams/<name>/WORKSTREAM.md`, `DECISIONS.md`, or `PATTERNS.md` only when that workstream's durable context changed
- Use snapshots only when the extra history is worth keeping
- When creating a snapshot, always choose a `--snapshot-kind` and add a short `--snapshot-reason`

## Start-of-Session Flow

1. Detect the right scope before writing anything.
   - Single repo task: repo scope
   - Parent folder coordinating one shared cross-repo effort: workspace-wide scope
   - Parent folder with multiple independent repo combinations: workstream scope

2. Resolve the resume target first when resuming.

```bash
python3 scripts/resolve_handoff_path.py --project-root <path> --scope auto --document handoff --resume --format json
```

3. Check whether the document is stale before trusting it.

```bash
python3 scripts/check_staleness.py --project-root <path> --scope auto --document handoff --format json
```

In mixed multi-repo workspaces, do not assume `workspace root` means `scan every child repo`. Resume targeting should prefer explicit overrides, then current repo overlap, then `_memory/INDEX.json`, then a unique current workstream. If none of those produce a single target, stop on ambiguity instead of guessing.

4. Read the canonical handoff before planning, searching, or editing.

5. Read companion workspace documents only when they are directly relevant.
   - `WORKSPACE.md` for repo map, ownership, or shared commands
   - `DECISIONS.md` for cross-repo decisions
   - `PATTERNS.md` for conventions worth reusing
   - `workstreams/<name>/WORKSTREAM.md` for one initiative's repo set, purpose, or boundaries

6. If the codebase drifted from the handoff, call it out and correct the handoff before relying on it.

### Taking over on another machine or as another agent

For example, suppose the first action is to run the form tests. If the fix is uncommitted, the outgoing agent can write in the current-state section: “The empty-email guard in `src/form.ts` exists only in the laptop’s `form-fix` worktree.” The receiving agent checks for that guard in the checkout where the tests will run. A matching branch name or a clean staleness report cannot establish that the edit arrived. For committed work, a commit containing the fix can serve as the reference. Older notes may omit the source worktree. If the guard is present, run the tests. If it is absent or cannot be verified, record the blocker and any known source. Keep independent queued work available.

### Workspace Resume Narrowing

When resuming from a parent folder that contains multiple unrelated repositories, prefer the active workstream or the repositories named in the active handoff over a parent-folder-wide stale check.

- If one initiative dominates the current task, prefer the matching workstream handoff.
- If `_memory/HANDOFF.md` clearly names the active repositories, treat them as authoritative for the current session.
- Ignore unrelated dirty repos unless the task actually touches them or the user asks for workspace-wide status.
- Use `--workspace-wide` only when you intentionally want status for every child repository.
- Do not use branch as the main restore selector.

### Resume Execution Priority

When the user says "continue", "resume", or "pick up where we left off", treat the active handoff as an execution queue, not just as background notes.

- Treat the first unfinished item in `Next Actions` as the default plan.
- Treat `Resume Prompt` as the preferred continuation frame.
- Verify the repo state before acting, but do not turn that verification into a redesign pass.
- Reopen architecture or implementation shape only when the user explicitly asks for it, the repo contradicts the handoff, or the handoff is stale or ambiguous.
- Use exploration to support execution of the next action, not to replace it with a new plan.

## During-Session Rules

- Keep the canonical handoff current enough that another agent could resume within a minute
- Keep `TL;DR`, `Current Objective`, and `Next Actions` especially fresh
- Prefer workspace-relative paths, commands, and repo names
- Keep implementation detail in repo handoffs, not in the workspace handoff
- Keep workspace-wide coordination in the workspace handoff
- Keep initiative-specific coordination in the matching workstream handoff
- When a task deeply changes one repo and lightly affects others, update the repo handoff in detail and keep the workspace handoff at the coordination level
- On resume, favor executing the first unfinished next action over reopening settled design questions

### Overlength Maintenance

The validator's recommended HANDOFF maximum is an advisory, not a validity gate. When a HANDOFF exceeds it:

- Use `document_metrics.largest_sections` to find where completed or duplicated detail accumulated.
- Keep `TL;DR` to the smallest current summary, keep only recent changes that still affect continuation, and keep validation evidence relevant to the current state.
- Preserve every unresolved risk, blocker, and justified next action even when the document remains above the recommendation.
- Use this package's snapshot support before a substantial rewrite when the previous point-in-time state is worth retaining.
- Move older completed detail only to an existing repository-owned history document when that document already owns long-term history; otherwise rely on the snapshot and Git rather than creating a new history system implicitly.
- Re-run validation after compaction. Do not truncate mechanically to satisfy the line count.

### Optional Durable-History Routing

Complete the HANDOFF compaction first. This package does not depend on a separate history workflow.

- Treat details about project evolution, lasting rationale, alternatives, and consequences as durable-history candidates. Routine completed steps and repeated validation output usually need only Git or a meaningful snapshot.
- Link an existing canonical repository history from `Quick Reference` when it helps continuation, but do not edit that history unless the user requested history maintenance.
- Suggest `$project-chronicle` only when the canonical HANDOFF is resume-usable, durable-history candidates remain, and the exact skill is advertised in the current task's available-skill inventory with compatible runtime requirements.
- Do not search installation paths, inspect the downstream package, install it, or invoke it automatically. If availability or readiness is unclear, omit the suggestion.
- When the user explicitly requests both workflows, keep current operational state in the HANDOFF, durable evolution in the history documents, and validate each artifact with its owning workflow.

## End-of-Session Flow

1. Refresh the canonical document metadata and structure.

```bash
python3 scripts/create_handoff.py --project-root <path> --scope auto --document handoff
```

2. Add a snapshot only when it buys real value.

```bash
python3 scripts/create_handoff.py --project-root <path> --scope auto --document handoff --snapshot --snapshot-kind handoff --snapshot-reason "Context transfer before ending the session"
```

Good reasons to snapshot:

- A risky migration or deploy boundary
- A major context handoff between people or agents
- A large rewrite of the canonical handoff
- A debugging session whose intermediate state may matter later

If you are unsure, skip the snapshot and keep the canonical handoff current instead.

Snapshot kinds:

- `handoff`
- `risk`
- `deploy`
- `migration`
- `debug`
- `decision`
- `milestone`
- `other`

3. Validate before you stop.

```bash
python3 scripts/validate_handoff.py --project-root <path> --scope auto --document handoff
```

Use `--strict` only when strict template conformance should fail the session close-out.

4. If the task touched multiple repos, also update the affected repo-local handoffs.

## Decision Matrix

- One repo, one task:
  - update that repo's `docs/HANDOFF.md`
- Multiple repos, one shared task:
  - update `_memory/HANDOFF.md`
  - update repo-local handoffs only for repos with meaningful implementation changes
- Multiple repos, but only one initiative among several in the same workspace:
  - update `_memory/workstreams/<name>/HANDOFF.md`
  - keep `_memory/HANDOFF.md` as the workspace-wide summary or index if needed
- New cross-repo technical decision:
  - update `_memory/DECISIONS.md`
- New workstream-only technical decision:
  - update `_memory/workstreams/<name>/DECISIONS.md`
- New reusable convention:
  - update `_memory/PATTERNS.md`
- New reusable convention that only applies to one initiative:
  - update `_memory/workstreams/<name>/PATTERNS.md`
- Workspace structure, ownership, or command changes:
  - update `_memory/WORKSPACE.md`

## Good Handoff Characteristics

- Starts with a strong `TL;DR`
- Names the real next action, not a vague intention
- Separates confirmed facts from unverified assumptions
- Includes the smallest useful set of file paths and commands
- Mentions validation status honestly
- Makes risks visible without turning into a chat transcript

## Anti-Patterns

- Appending the full conversation to the handoff
- Letting snapshots replace the canonical handoff
- Creating snapshots for every routine update
- Updating all workspace documents every session
- Mixing unrelated repo combinations into one workspace handoff
- Running workspace-wide stale checks from a parent folder when the handoff already narrows the active repositories
- Leaving old machine-specific absolute paths in the handoff when a workspace-relative path would work
- Reopening design decisions during resume even though the active handoff already names a concrete next step and implementation direction
- Copying repo-level detail into `_memory/HANDOFF.md` when it does not affect coordination
- Leaving template placeholders behind in a final handoff
- Treating agent-specific folders as the primary mutable store

## Suggested Agent Prompts

- "Resume from the canonical handoff, narrow validation to the active workstream or repo set, then call out any drift before editing."
- "Resume from the canonical handoff, verify alignment, then execute the first unfinished next action without reopening settled design direction unless the repo or user request invalidates it."
- "Write or refresh the repo handoff using the current code state, then validate it strictly."
- "Update the workspace handoff only for cross-repo coordination and keep repo-specific detail in the repo handoffs."

For more detailed guidance, see [snapshot-strategy.md](snapshot-strategy.md).
