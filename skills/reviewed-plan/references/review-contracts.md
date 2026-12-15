# Reviewed Plan Review Contracts

Use these contracts for every Reviewed Plan review cycle. Roles are review responsibilities, not hidden runtime identities.

## Shared input

Provide each role with:

- the exact user request, constraints, and non-goals
- applicable repository instructions
- concrete file, symbol, and test evidence
- a task-local revision ID for the exact requirements, constraints, draft, step order and acceptance checks. Reuse a frozen copy in memory or a digest of the same inputs. No project file is required
- prior verdicts and findings relevant to that role, including Architect acceptance for the Critic
- proof of a tool-enforced Codex `read-only` sandbox, not only a prose contract

Do not ask a role to edit files, run formatters or generators, install dependencies, or begin implementation.

Check each independent verdict against the revision ID in its request. Use the reviewer's reported ID or an unambiguous record linking the response to that frozen input. A mismatched or untraceable verdict leaves the plan `NOT APPROVED`. Keep non-blocking preferences separate from required revisions.

## Planner

Produce:

- a right-sized ordered implementation sequence
- relevant files and symbols for every material step
- decision drivers and viable alternatives
- testable acceptance criteria
- risk, rollback, and verification strategy
- explicit assumptions and unresolved decisions

Do not force a fixed number of steps. For one viable approach, explain why the alternatives fail the task constraints.

## Architect

Review:

- ownership and system boundaries
- coupling and reuse of existing abstractions
- compatibility and public contracts
- data, migration, security, and operational consequences
- rollout and rollback safety
- the strongest credible alternative and its tradeoff

Return exactly one verdict:

- `ACCEPT` — structurally sound enough for Critic review
- `REVISE` — name the defects and required plan changes

Architect acceptance is not final approval.
For `REVISE`, cite the evidence or unresolved decision that makes each requested change material. Return all currently identifiable blocking findings in the pass. Repeating a previously addressed finding without new evidence, a changed constraint, or a required external decision is a stalled gate, not a reason for indefinite revision.

## Critic

Run only after Architect acceptance. Review:

- requirement and non-goal coverage
- plan executability and ordering
- regression and edge-case coverage
- acceptance-criteria testability
- specificity of verification commands and observations
- risk mitigation and rollback sufficiency
- consistency between decisions, alternatives, and consequences

Return exactly one verdict:

- `APPROVE` — the current revision is implementation-ready
- `ITERATE` — concrete revisions can make it ready
- `REJECT` — a missing decision, evidence gap, or unacceptable risk prevents approval

Attach each finding to a concrete revision, missing evidence or user decision. State which changes can be made now. If any blocker requires unavailable input, report it and stop. Do not route an unchanged draft into another review.

## Workspace integrity

Native subagents inherit the parent permission mode. Before either independent gate, confirm that the child effective sandbox is read-only or use a separate native Codex execution explicitly configured read-only. If this cannot be enforced, the gate is unavailable and the plan is `NOT APPROVED`. Do not treat a custom-agent default as sufficient when a live parent permission override can supersede it.

Capture one deterministic content fingerprint at the start. Compare against that baseline before and after each gate and before the final response. Include all of the following.

- the current `HEAD` identifier
- exact staged and unstaged diff bytes, including binary changes
- a canonical serialization of each untracked path's normalized relative path, file type, executable mode bits, symlink target when applicable, and complete content or content hash

Keep per-path evidence local so you can identify drift. `git status --short` alone misses edits to already-modified or untracked files. If the fingerprint differs or cannot be verified, stop with `NOT APPROVED`, report known changed paths or the coverage gap, discard the affected verdict and preserve the worktree.
