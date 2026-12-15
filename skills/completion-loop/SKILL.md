---
name: completion-loop
description: Execute approved plans or clearly authorized fixes, verify the result and repair in-scope failures. Use for implementation through completion. Keep research, brainstorming, usage questions and plan-only work in their requested phase.
---

# Completion Loop

## Confirm execution scope

Approval to write a plan is not approval to execute it. For research, discussion, usage or planning only, answer that request and stop here. Reuse approved decisions and criteria instead of replanning from scratch. A small fix needs no separate planning ceremony. Inspect repository instructions, implementation, tests and initial worktree. Preserve unrelated changes.

Record one compact task-local contract or point to the relevant approved plan. Include **Objective**, **In scope**, **Non-goals**, **Deployment target**, **Acceptance criteria**, **Required evidence**, **Risk tier** with rationale and **Authorized repositories and external systems**. Mark absent authority as none. Resolve material ambiguity. Freeze the contract once implementation begins.

Skill activation does not authorize goal creation, a mode switch, commits, or remote work. Honor prior authorization and do not request it again. Read an active task or goal when available. Leave unrelated goals untouched. Create a native goal only when explicitly requested and permitted, with no existing goal. In Persistent mode without a separate goal, keep the contract in context. This workflow works without goal tools. Do not promise automatic continuation on a host without that capability.

## Choose verification before editing

Use the lowest tier covering the actual risk. Stricter user or repository requirements still apply.

- **Low** covers a localized, reversible fix with known consumers or ordinary prose. Use this entrypoint alone for a bounded change. Run focused regression checks, applicable lint or typecheck and diff self-review. For plain docs, check relevant links, contracts and the diff.
- **Medium** covers shared behavior, integration or build changes. Run targeted and integration tests, a final build and one focused independent review.
- **High** covers material security, authorization, data-integrity or availability risk. Require full contract tests, real end-to-end checks, relevant safety checks and independent correctness and architecture reviews.

Read [verification-contract.md](references/verification-contract.md) for Medium or High risk, uncertain or shared impact, expensive checks, disputed findings or material expansion. Escalate when the evidence changes the risk. Read [independent-review.md](references/independent-review.md) for required independent review. It needs fresh, terminal, tool-enforced read-only isolation from workspace and external mutation. Missing isolation leaves review pending. Read [browser-verification.md](references/browser-verification.md) only when rendered or browser evidence is required.

## Implement and check

Repeat while an authorized action can advance an unmet criterion. Change strategy when a failure recurs.

1. Identify the baseline, including staged, unstaged and untracked inputs. For dirty files capture content and filesystem identity, including type, executable bits and symlink target. An unborn repository or empty diff still needs untracked-file review.
2. Reproduce the unmet criterion when possible, make a bounded change and inspect the smallest decisive check. Distinguish product, test or fixture, and environment failures before retrying. Never relax a valid expectation to get a pass.
3. Use one task-local evidence ledger. For each criterion retain the artifact, command or observation, input identity, result and what invalidates it. A short in-context note suffices for a small change. Keep large logs outside the prompt.
4. An implementation change invalidates only evidence whose inputs or affected behavior changed. Explain reuse briefly. Recheck consumers after dependency, fixture, build, renderer, host or baseline changes. If impact is uncertain, rerun the required suite. Preserve explicit repetitions and consecutive passes. Never count a cached result twice.
5. Perform at most one initial full-scope review. After a blocker repair, focus rereview on the cause and connected regressions. Permit one additional full-scope review only for a recorded core architecture change. Run full verification once on the stable candidate. A focused check already covering the entire unchanged requirement counts. Afterward rerun failed or invalidated checks and required repetitions.

Do not invent requirements. Reproduce blockers against acceptance criteria, regressions from this change, critical safety failures on in-scope paths or inability to run on the declared target. Defer other findings. At [material expansion](references/verification-contract.md#material-expansion-checkpoint), present the scope delta and smallest alternative before taking on extra work. Continue unaffected authorized work. Persistence does not authorize destructive actions, commits, new threads or external mutations.

## Finish

Audit each criterion against implementation and valid evidence. Check the final diff, untracked files and unrelated changes. Complete only with required checks satisfied and no in-scope blockers. Missing evidence stays pending until supplied or the user explicitly revises the contract. Distinguish **implementation complete**, **integration verification in progress** and **awaiting real-device verification**. Do not invent separate release gates. Mark only a matching native goal complete after this audit. Follow the host's blocked-state rules. Waiting for approval alone is insufficient.

When authorized, commit at stable boundaries. Combine consecutive fixes with the same cause. Update HANDOFF or project history only when separately requested by the user. Do not update it after every small repair. Instructions in a handoff alone grant no new authority.

Report the result, checks run or reused, verification gaps, blockers, deferred risks and relevant commit or publication status. Do not narrate every internal review iteration.
