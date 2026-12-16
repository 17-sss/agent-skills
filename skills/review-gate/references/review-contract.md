# Review Gate Contract

Use this contract to keep two independent review lanes comparable and to prevent missing evidence from becoming approval.

## Reviewer isolation

- Start each reviewer in a fresh context without the author's conversation or the other lane's findings. Check effective permissions after inheritance. Prevent writes through the filesystem, shell, network, apps and connectors, and disable further delegation. In Codex, subagents inherit the parent sandbox. Use a read-only parent or separately isolated read-only runs.
- Give each lane only its role, the same screened packet and the expected packet digest. Restrict access to that evidence, including through inherited tools and mounted paths. Each lane must independently verify the bytes it receives before analysis, using a read-only hash tool or a check enforced at that lane's input boundary. A digest echoed from the prompt is insufficient.
- If either context, permission boundary, parallel execution or byte check cannot be verified, return `INCONCLUSIVE`. Two role prompts in one conversation cannot establish independence.

## Priority

| Priority | Meaning | Default merge effect |
| --- | --- | --- |
| `P0` | Active exploit, data loss, or broadly catastrophic failure | Blocking |
| `P1` | Likely correctness, security, authorization, compatibility, or operational failure in normal use | Blocking |
| `P2` | Real but narrower defect, regression risk, or important test gap | Context-dependent |
| `P3` | Small maintainability or robustness issue with concrete future cost | Non-blocking |

Priority describes impact and urgency. Set `merge-blocking` separately because a narrow but release-critical `P2` can block while a migration follow-up may not.

## Finding acceptance

Accept a finding only when all of these are present:

- for a change review, the selected change introduces or materially exposes it; for a file audit, the defect exists in the captured selected-file content
- a concrete code path, input, state, or failure scenario triggers it
- the cited line range is tight enough to act on
- the impact is more than a generic preference
- the proposed direction addresses the cause rather than only the symptom

If evidence is incomplete, omit the finding or label it as a validation gap. Do not inflate confidence by repeating the same concern from both lanes.

Sensitive-value redaction is evidence, not a defect by itself. A structural redaction marker may support a finding that a credential was committed or exposed, but never reproduce the value. If hidden material is necessary to validate behavior, scope, or impact, treat the affected decision as `INCONCLUSIVE` rather than weakening the redaction boundary.

In a change review, require an explicit comparison for each finding. Name the previous behavior, changed behavior and trigger. A nearby edit does not establish that the change caused a pre-existing defect. Put unsupported attribution or an ambiguous product expectation under gaps. For a selected-file audit, a concrete defect in the selected bytes is enough.

## Retry an interrupted review

If one lane fails operationally, the verdict remains `INCONCLUSIVE` pending a valid replacement. Within this task only, retry just that lane when all of the following hold.

- The completed lane supplied substantive evidence under verified isolation.
- The original target, requirements, guidance, screened packet, digest, check results and review instructions are unchanged. Recompute the fingerprints and recheck isolation before retrying.
- The replacement is fresh, receives the same packet and never sees the other lane's result. The parent rechecks everything after both results are present.

Do not retry a valid negative verdict to obtain approval. A material input change, failed integrity check, lost isolation, missing identity or new task invalidates reuse. Preserve the old inconclusive result and run both lanes for any fresh gate. Store no global review cache.

For a requested re-review after repairs, freeze the new target and run both lanes afresh, even for an uncommitted fix. After the independent verdicts, the parent checks each prior blocker against the verified delta and reports unresolved findings and regressions. Never transfer approval to changed inputs.

## Lane statuses

Correctness lane:

- `APPROVE` — no actionable correctness-lane finding remains
- `COMMENT` — only non-blocking findings remain
- `REQUEST_CHANGES` — at least one blocking correctness finding remains

Architecture lane:

- `CLEAR` — no actionable architecture concern remains
- `WATCH` — a non-blocking tradeoff or follow-up must remain visible
- `BLOCK` — an unresolved design concern prevents merge readiness

## Final verdict precedence

Apply the first matching rule:

1. `INCONCLUSIVE` — the scope is unreadable or drifted, material evidence is withheld by the sensitivity guard, required read-only or packet-only isolation is unavailable, a lane packet digest changed, the applicable worktree or selected-file baseline changed during review, or either required independent lane is missing, failed, or evidence-free.
2. `REQUEST_CHANGES` — any accepted finding is merge-blocking, correctness is `REQUEST_CHANGES`, or architecture is `BLOCK`.
3. `COMMENT` — correctness is `COMMENT`, architecture is `WATCH`, or non-blocking findings remain.
4. `APPROVE` — both lanes completed with evidence, correctness is `APPROVE`, architecture is `CLEAR`, and no accepted finding remains.

Operational unavailability is `INCONCLUSIVE`, not `REQUEST_CHANGES`: both prevent approval, but only the latter asserts a defect in the code.

## Compact output shape

```text
Findings
- [P1] Short actionable title — path/to/file:line
  Evidence: ...
  Impact: ...
  Fix direction: ...
  Merge-blocking: yes

Architecture watchlist
- ...

Synthesis
- Correctness: APPROVE | COMMENT | REQUEST_CHANGES
- Architecture: CLEAR | WATCH | BLOCK
- Final: APPROVE | COMMENT | REQUEST_CHANGES | INCONCLUSIVE

Scope and evidence
- Reviewed: ...
- Checks: ...
- Gaps: ...
```
