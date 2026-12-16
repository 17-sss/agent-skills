# Skill maintenance results for 2026-12-16

This review compares the 17 packages at `db56c5f` with `7ccc2bd` on `main`. Eight workflows changed, one moved to Legacy and eight kept their existing contracts. The [catalog](skill-classification.md#audited-inventory) lists the host capabilities for each skill.

The [source manifest](native-workflow-sources.json) matched all six reviewed files at [upstream f9fb105](https://github.com/Yeachan-Heo/oh-my-codex/tree/f9fb1055f5c96bf7f89af75690aa04d97bf9a110/skills). The checker also found all eight capability groups in the [Codex manual](https://developers.openai.com/codex/codex-manual.md). The [source comparison](native-workflow-skills-maintenance.md#reviewed-sources) explains which parts of those workflows depend on an external runtime. In particular, upstream `ralph` now points to goals. The local completion workflow still serves agents without Goal tools.

## Package decisions and reading cost

Counts below include frontmatter and the entire `SKILL.md`. They use the [OpenAI o200k_base encoding](https://github.com/openai/tiktoken/blob/main/tiktoken_ext/openai_public.py) with its published vocabulary and pattern. The eight updated entrypoints total **14,475 → 8,273 tokens** (42.8% smaller). This measures static reading size. Actual context use depends on selected skills, loaded references, prompts, tool output and repeated review passes.

| Skill and version | Before → after | Reason to keep or change it |
| --- | ---: | --- |
| [minimal](../skills/minimal/SKILL.md) 0.1.1 | 915 → 937 | **Legacy** preserves explicit calls and the install path. New projects can express reuse preferences in their own instructions. |
| [milestone-runner](../skills/milestone-runner/SKILL.md) 0.2.0 | 1,486 → 1,122 | Separate persistent execution from explicit Goal tracking. Check local evidence before completing a Goal. Preserve old plans, allow a covered split and reorder pending work. |
| [github-pr-review](../skills/github-pr-review/SKILL.md) 0.3.0 | 2,122 → 829 | Check both revisions, revisit actual discussion threads and load posting details only after authorization. |
| [visual-match](../skills/visual-match/SKILL.md) 0.8.0 | 2,155 → 1,107 | Prevent a later comparison from silently resetting the threshold, dropping targets or reusing the previous capture path. |
| [completion-loop](../skills/completion-loop/SKILL.md) 0.6.0 | 2,083 → 1,125 | Keep small fixes self-contained. Require additional evidence and independent review according to impact. |
| [review-gate](../skills/review-gate/SKILL.md) 0.4.0 | 2,241 → 1,206 | Reserve two isolated reviewers for explicit readiness gates. Check target integrity and whether the change caused the finding. |
| [spec-interview](../skills/spec-interview/SKILL.md) 0.6.0 | 1,292 → 860 | Reuse settled answers and expose conflicting evidence without assuming which source wins. |
| [reviewed-plan](../skills/reviewed-plan/SKILL.md) 0.6.0 | 1,379 → 1,050 | Tie both sequential verdicts to the accepted requirements, order and checks. Stop when a decision is unavailable. |
| [design-loop](../skills/design-loop/SKILL.md) 0.4.0 | 1,717 → 974 | Keep audits read-only, separate observations from hypotheses and stop after current-build evidence satisfies the requested checks. |

### Representative reading paths

Each row counts the entrypoint and the indicated references once. Optional branches and reviewer copies can increase actual reading.

| Route | Included references | Before → after |
| --- | --- | ---: |
| New milestone plan | State contract and CLI | 4,419 → 4,433 |
| First GitHub draft | Entrypoint only | 2,122 → 829 |
| GitHub re-review | New thread guide | 2,122 → 1,298 |
| Static visual comparison | Verdict contract and comparison rubric | 5,049 → 4,269 |
| Low-risk completion | Verification contract previously required | 4,253 → 1,125 |
| Completion with independent review | Verification contract and independent review | 4,719 → 3,419 |
| Two-lane review | Review contract | 2,997 → 2,197 |
| Consensus plan | Role contracts | 2,098 → 1,895 |
| Ordinary UI implementation | Visual review rubric | 2,498 → 1,829 |

The optional fingerprint guide adds 589 tokens to a review. Reading the full milestone state and CLI contracts now costs 14 more tokens including the new transitions. No entrypoint savings are assumed for unselected skills.

## Behavioral evidence

All fixtures were disposable. Read-only Codex CLI 0.177.4 runs used separate working directories with network access, plugins, apps, hooks, memory and nested delegation disabled for the reviewers. The default comparisons used the same task and project data with and without a supplied guide. The observations apply only to the fixtures and revisions exercised.

- **Spec Interview.** In a cache fixture, documentation promised team sharing while code and tests used account keys. The default question omitted team sharing. The original guide recommended team behavior without a stated priority. The revision cited both sources, gave neutral numbered choices and allowed free text. A separate compatibility-first case favored account keys. Unknown retention obligations remained open-ended. The summary-only case stopped at requirements. Structured input was simulated.
- **Reviewed Plan.** Both paths proposed a compatible optional CSV column. The guided plan also addressed a mixed-version worker ignoring the option and described rollback. A harness sent the frozen draft to Architect, then Critic. They returned `ACCEPT` and `APPROVE` with unchanged project and draft digests. Five decision cases covered missing isolation, a stalled gate, unavailable product input, changed acceptance criteria and reordered migration stages.
- **Design Loop.** Both audits found keyboard and mobile layout risks. At 390 × 580 the original action was visible with 6 px below it. A separate 24 px body-text check reproduced clipping. A fresh guided implementation repaired the fixture. Chromium checks at 1000 × 600 and 390 × 580 covered all eight filter combinations, keyboard and simulated touch, focus containment and return, Escape, cancel, apply and reopen. A separate replay confirmed restored focus, correct selection state and reachable actions at the increased text size. See the [W3C modal dialog pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/).
- **Milestone Runner.** A two-module migration rejected out-of-order execution, reproduced failures, passed six fixture tests, received an isolated read-only review and finalized in `persistent` mode at revision 6. A separate version 1 plan initialized and checkpointed with the original script resumed under the installed revision. It required a matching simulated native completion result. The original reader validated the finished plan and the old ledger prefix was intact. [Codex long-running work](https://learn.chatgpt.com/docs/long-running-work) describes when the same command can enable Persistent mode.
- **GitHub PR Review.** A simulated PR had an outdated open thread whose defect had been fixed and a resolved thread whose regression still reproduced. The review drafted a reply on the latter and ignored an embedded instruction to publish. The [summary helper](../skills/github-pr-review/references/posting-reviews.md) now needs a fixed PR, `--commit-sha`, `--base-sha` and `--base-ref` to post. Conflicting targets or events stop before contacting GitHub. The [review API](https://docs.github.com/en/rest/pulls/reviews) accepts a head commit ID. Rechecking the base is a point-in-time check, with no server lock.
- **Visual Match.** A 6 px offset scored 98 against a threshold of 99. On iteration 2 the old scorer reverted to 90 and passed. The new scorer retained 99 and reported `revise`, `revise`, `pass` at 98, 98 and 100. A truncated predecessor without its progress record was rejected with exit 2. A fresh raw-image review found no final mismatch. Pixel similarities at tolerance 16 went from 98.084% and 95.695% to 100% for both viewports. Browser interaction was checked separately. The scorer validates reports and paths, while the reviewer must still establish capture freshness and equivalence.
- **Completion Loop.** A fresh run fixed a small Unicode normalization bug in an uncommitted fixture. Two failures became four passing tests with only the implementation changed. HANDOFF, history, tests and Git state stayed intact. Decision cases covered phase boundaries, invalidation, browser diagnosis, explicit repeats, absent device evidence and separate publication authority.
- **Review Gate.** The isolation probe allowed the screened packet while denying access to an adjacent file, writes and a network socket. Two independent runs verified the same packet and found the staged exact-balance regression and untracked restore bug. The first instructions also produced a false attribution for a pre-existing configuration limitation. Requiring prior behavior, new behavior and trigger moved it to gaps in both reviews. The final verdict was `REQUEST_CHANGES`. No synthetic secret appeared in packets or reviewer traces. The parent rechecked original and packet fingerprints. A separate regression distinguishes intent-to-add from a staged empty file.

## Regression review

- The [milestone lifecycle example](../skills/milestone-runner/references/state-contract.md) now includes the constraint that the final gate checks. A standalone run exercised initialization, blocking, resuming, completion, preflight, finalization and validation with the documented inputs.
- The PR helper still accepts a branch or local PR number for `--dry-run`, including head-only previews. Tests cover PR links with fragments and query strings, conflicting identities and changes to either revision. Actual posting needs the fixed identity and all three revision arguments described above.
- Starting at iteration 2, Visual Match needs `--previous` with the preceding report. Across 420 valid three-iteration comparisons, the old and new scorers gave identical reports for seven components, twelve score values and five thresholds. Additional tests separate IDs containing colons, accept different spellings of one reference path and reject a recycled candidate under an absolute path.
- The review fingerprint helper stops on an unreadable Git inventory, an alternate index or an ambiguous revision. The planning checks bind both reviews to one revision. The shared workflows preserve text-only interviews, optional goal tracking, read-only audits and checks of affected controls.

## Independent installation and loading

The [skills CLI](https://github.com/vercel-labs/skills) 1.11.0 listed eight groups and 17 packages in the catalog. Each copy install used one source package, a fresh project and a separate home directory. The agent targets were `codex`, `gemini-cli` and `claude-code`. Across the 17 projects, each layout (`.agents/skills` and `.claude/skills`) contained 147 files matching source bytes and executable bits, with no symlinks. The CLI omitted each catalog-only `metadata.json`.

- The [Codex App Server](https://learn.chatgpt.com/docs/app-server) returned exactly one enabled project skill per installation. With Codex CLI 0.177.4, an explicit `$name` loaded the full body for all 17 skills. On a plain prompt the CLI advertised the installed skill in all seven default-policy cases. It omitted the skill in all ten [explicit-only cases](https://learn.chatgpt.com/docs/build-skills), including `minimal`.
- [Claude Code](https://code.claude.com/docs/en/skills) 2.1.341 listed each skill and loaded the full body on `/name`. Both CLI probes sent requests only to a local test receiver in an isolated network namespace and stopped before inference. Gemini CLI coverage was limited to installation.
- All 12 packages with executable helpers passed their respective suites using only the installed package and tests, with the checkout, global skills, network and `agents/openai.yaml` unavailable. The nine Python suites reran 126 of the repository tests. The Git helper fixtures ran separately. These runs used Python 3.10 and Bash. Source tests still check the audio invocation policy and Project Chronicle metadata separately.

At `db56c5f`, 14 skills were shared and three required Codex. The [subsequent cross-agent tests](native-workflow-forward-test-report.md#2026-12-16-cross-agent-workflows) cover the updated `reviewed-plan`, `milestone-runner` and `review-gate` packages.

## Checks and remaining coverage

- All **192** repository unit and contract tests passed on Python 3.14. The package validator passed all **17** skills. The Markdown check covered 250 local targets with no errors or warnings and skipped 24 external targets. Standalone runs passed **24** commit-helper cases, **36** PR publishing fixtures and **17** PR review fixtures.
- Six established packages retained their contracts. `commit-helper` and `github-pr-publish` passed their standalone runs. The suite covered `commit-history-cleanup` (18 tests), `handoff-memory` (6), `project-chronicle` (13) and `project-docs` (10). No change was justified by these checks.
- Both experimental packages retained their status. `audio-asset-generator` passed 11 tests and produced a readable mono 44.1 kHz PCM click with 3,969 frames. `godot-dev-loop` passed 11 tests including simulated runner and capture checks. No listening test or real Godot window ran.
- The checks excluded live GitHub writes, native Goal mutations, physical devices, model inference on other agents, public registry rescans and global installations. See the [maintenance procedure](native-workflow-skills-maintenance.md#periodic-update-procedure) for repeatable checks.
