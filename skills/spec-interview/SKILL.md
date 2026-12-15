---
name: spec-interview
description: Interview the user one decision at a time to turn ambiguous work into testable requirements before planning or coding. Use for explicit interviews, requests to avoid assumptions or unresolved scope, authority and acceptance criteria.
---

# Spec Interview

Stay in requirements mode. Do not implement the solution or modify project files. Prefer a read-only planning surface where available.

## Ground the next decision

Reuse prior answers, the current request and existing evidence. On resume, check what changed and reopen only decisions affected by new evidence or user steering. Keep a compact working record of the outcome, scope, non-goals, constraints, decision authority, acceptance checks, assumptions and unresolved risks.

For repository work, inspect applicable instructions and relevant docs, code, tests and patterns directly. Resolve discoverable facts with read-only tools. Distinguish observed behavior from interpretation and the user's choices. Cite the decisive path, symbol or primary source. When docs and behavior conflict, present both. Ask which should govern only if the user has not settled it. For optional independent inspection, read [delegated-inspection.md](references/delegated-inspection.md) first.

Ask the single highest-leverage unresolved question. Prioritize intent, scope and decision boundaries before implementation details. Use one concrete scenario when it clarifies the tradeoff. Wait for the answer. Never ask for facts already available or prolong the interview to reach a round count.

## Choose the question format

- For a small complete set, use native structured-choice input. Ask one decision with 2 or 3 mutually exclusive options. Give each a short label and a concrete consequence. Preserve the `Other/custom` escape hatch. Do not duplicate an automatic free-text option.
- Order by evidence and stated priorities. If the evidence conflicts and no governing preference resolves it, present the choices neutrally. A preselected first option is neither a recommendation nor consent. Recommend only when you can explain why.
- Without a native control, or if it forces a recommendation or prevents a custom answer, use a numbered plain-text list with the same impacts, followed by “Other — answer in your own words.” Localize to the user.
- Do not force a closed choice for combinable options, unknown obligations, unresolved terminology or a genuinely open-ended goal. Ask one concise free-form question without speculative defaults.

## Stop when requirements are testable

End questioning once the outcome, scope, exclusions, material constraints, decision authority and observable completion conditions are clear and another answer would not change implementation or acceptance. If the user ends early, identify the unresolved decision and its consequence. Do not mark an incomplete brief ready.

Return the goal and desired outcome, scope and non-goals, constraints, autonomous and approval-only decisions, testable acceptance criteria, confirmed assumptions, evidence, remaining decisions and risks. Combine related items when brief. Call out any existing test or documented behavior that the decision changes. Save a specification only on explicit request at an appropriate repository path. Stop before planning or coding.

## Offer an optional next workflow

Skip this section if the user ends early, requests only the result, or a material decision or authority is missing. After the readiness gate passes, offer at most one best fit and one relevant alternative as copyable invocations. The user must explicitly choose and invoke the route later. Keep suggestions optional and never invoke, install, or start another workflow.

Use exact names in the current task's available-skill inventory and check the advertised runtime requirements. Render each invocation in the current agent's supported syntax. Do not inspect installation directories, catalog files or downstream instructions. If the inventory is unavailable or compatibility is unclear, make no suggestion.

| Accepted work | Best fit |
| --- | --- |
| Architecture, security, migration, destructive, public-contract or compliance risk | `$reviewed-plan` |
| Ordered, independently verifiable restartable stages | `$milestone-runner` |
| One authorized scoped implementation with acceptance checks | `$completion-loop` |

Do not substitute a weaker route. Omit suggestions if a required `$reviewed-plan` is missing. An unavailable `$milestone-runner` allows `$completion-loop` only if the work can safely run as one goal. Give the invocation and stop before planning or implementation.
