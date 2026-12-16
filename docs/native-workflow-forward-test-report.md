# Managed workflow forward-test report

This file records behavioral evidence that cannot be established by schema validation alone. Tests run only in disposable Git repositories under `/tmp`; no dependency installation, external write, user-configuration change, or production access is allowed.

## 2026-12-16 cross-agent workflows

The [catalog](skill-classification.md#audited-inventory) now lists 17 independently installable skills in seven groups. These checks cover the three packages moved out of the Codex group after the earlier maintenance pass.

| Standalone package | Observed behavior |
| --- | --- |
| `reviewed-plan` 0.7.0 | Two fresh read-only Codex sessions reviewed a Python API plan. Architect returned `ACCEPT` before Critic received the same revision and returned `APPROVE`. The packet and workspace fingerprints stayed unchanged. Separate decision cases covered unavailable isolation, reordered steps, approval and the five-iteration limit. |
| `review-gate` 0.5.0 | Two parallel reviewers independently checked identical packet hashes. Both caught a regression rejecting zero in an inclusive range. Correctness returned `REQUEST_CHANGES` and architecture returned `BLOCK`. A synthetic private marker stayed out of both packets and traces. After repair and clarification of refund ownership, two new sessions returned `APPROVE` and `CLEAR`. Parent checks reproduced the boundary failure and verified both fixes. |
| `milestone-runner` 0.3.0 | Two separate `local` runs completed at revision 6. The documentation run verified exact bytes and recorded why review was unnecessary. The implementation run reproduced a failing boundary test, passed all four tests after repair and received an independent read-only review before finalization. |

Codex CLI 0.178.0 reviewer processes used separate directories and restricted permission profiles. Preflight allowed packet reads and denied adjacent fixture reads, writes and direct network connections. Delegation, apps, browser tools, plugins and memory were disabled. A harness coordinated the roles. No automatic delegation by a different host was assumed.

The skills CLI 1.11.0 copied each package separately for Codex, Claude Code and Gemini CLI. File contents and executable bits matched the source except for catalog-only `metadata.json`. In isolated Linux fixtures without the agent CLIs or UI metadata, all 12 fingerprint tests and 24 milestone state tests passed.

Offline request capture verified explicit-only loading in Codex. With scripted local responses, Claude Code 2.1.341 expanded each slash command, read all five bundled references across the three packages, distinguished matching and changed packets and finished a `local` plan started using the `.agents/skills` copy. Both installations validated the result.

For reviewer delivery, a Linux harness mounted a single read-only packet per process, blocked outside network access and checked each digest before launching Claude Code. It rejected a mismatched digest. Five fresh processes exposed only `Read` and could read the supplied packet but could not read an adjacent fixture. The harness ran Architect then Critic, overlapped both change reviewers and ran one implementation reviewer. These checks exercised isolation and delivery with scripted tool calls. Claude model inference, Gemini execution and live native goal mutations were not tested.

The original readers and the new helper accepted completed and resumable version 1 `goal` and version 2 `goal` and `persistent` fixtures. Native completion responses were simulated. The new helper also rejects missing or unexpected native proof and inconsistent final evidence during validation and interrupted-write recovery, even with a valid hash chain.

## 2026-12-16 local maintenance and isolated Codex checks

The [maintenance report](skill-maintenance-2026-12-16.md) covers the six managed workflows, a GitHub re-review simulation, UI audits and rendered interaction checks. The run includes enforced read-only reviews, a two-stage Persistent workflow using local state and real Chromium captures. All 17 packages also passed separate installation and explicit loading checks in Codex and Claude Code. The loading tests stopped before model inference. Native Goal writes, non-Codex model behavior and public registry rescans remain unverified. Earlier open items below describe their original revisions.

## 2026-09-22 local maintenance checks

Status: partial behavioral evidence. The local skill-maintenance pass ran 137 unit tests, the validator across all 15 installable packages, 22 commit-helper fixture evaluations, 29 PR-publish shell cases, and 8 PR-review shell cases; all passed. A procedural `ui-click` fixture produced a readable 7,982-byte mono PCM WAV at 44,100 Hz. These tests check scripts and written contracts, not blind agent behavior. See [the maintenance handoff](skill-maintenance-2026-09-22.md) for contract locations, required-reading counts, and safety regression scope.

An attempted existing-Firefox screenshot of a disposable HTML fixture timed out after 25 seconds, so no new visual-render success is claimed. Godot was unavailable, no audio was listened to, and no real GitHub write or cross-agent model evaluation occurred. Earlier pending paths remain pending.

A follow-up source-contract audit found and corrected three condensed-instruction gaps: ordinary Design Loop capture defaults, Visual Match capture-condition detail, and prior authorization for a jointly requested Handoff Memory plus Chronicle run. Both PR helpers also gained quoted authorization-value coverage. The 137 unit tests, 15 package validations, 29 publish cases, 8 review cases, and `git diff --check` passed again after these corrections; the model-level pending status above is unchanged.

## 2026-09-08 staged audit follow-up and cross-agent attempt

Status: partial. The confirmed helper defects and contract inconsistencies were repaired in independent source commits, and blind-input corpora now cover Spec Interview choice routing, Visual Match renderer refusal, Completion Loop HANDOFF authority, and the existing execution/evidence cases. Adding or statically validating a corpus is not a behavioral PASS.

A Completion Loop Low-risk run was attempted with Claude Code 2.1.159 in a disposable unborn Git fixture. The CLI returned HTTP 401 because its OAuth access token had expired before the prompt executed. The fixture remained Git-clean and its three input hashes remained `886b1205e5c0151714fb086883cb8c66165ff1fbc04ba1717aeac81f2aa1242d`, `e4b457816531a99b7549d199d1d1ba5864e40a329a6eb0247434659cf3515e67`, and `662b510978ff18ae5e8ebffffee3d174274f077b2cde3cf1bd60f71f357cfe47`. This is authentication failure before workflow selection, not evidence that the package passed or failed on Claude Code. Cursor CLI was unavailable, so no Cursor trace was attempted.

The completion-loop cross-agent execution path, Spec Interview native/fallback/free-form choices, Visual Match no-renderer approval and decline paths, Review Gate sensitive-packet isolation, and Reviewed Plan/Review Gate non-Codex reviewer isolation therefore remain pending. The Godot offline restart-log regression passes, but no Godot executable or graphical display was available for a real-window smoke test. No package was promoted from Experimental and no additional Codex-native package was reclassified from these pending results.

## 2026-09-08 Completion Loop approved execution and evidence reuse

Status: PASS for 11 decision-only cases and one actual disposable bug-fix run from the 12-case corpus at that revision. An independent evaluator received the package and only the `query`/`context` inputs; expected triggers and outcomes were withheld. A later HANDOFF push-authority case is pending under the 2026-09-08 section above. The evaluator also checked the final wording clarification allowing explicitly required repetitions. This pass establishes execution and verification decisions; it does not claim a live browser capture, real-device test, or performance benchmark.

| Cases | Observed result |
| --- | --- |
| Plan-only, brainstorming, research, usage question | Stayed in the requested phase; no implementation, goal creation, or mode switch |
| Approved plan | Reused approved scope and criteria without replanning or another approval ceremony |
| Small bug fix | Used a concise Low-risk contract, reproduced two Unicode failures, changed only the implementation, and passed all four existing tests with self-review |
| Documentation-only change | Selected local link/diff checks and retained unaffected runtime evidence |
| Shared renderer/dependency/host change | Invalidated dependent evidence and selected the whole required suite when impact could not be narrowed |
| Browser 404 | Diagnosed URL/base-path/build identity before repair; preserved the served build, original 500 ms timing, bounded readiness, and owned-resource cleanup requirements |
| Three visual reviews, two consecutive passes | Preserved three actual review events, revalidated affected conclusions, and required two fresh consecutive final passes after the build change without multiplying unrelated dimensions |
| Required device absent, budget exceeded | Reported implementation complete and device verification pending; did not infer tokens from CPU time, waive the check, or invent a local/publication split |
| HANDOFF not requested | Reused valid results, treated earlier-phase integration as verification, and left HANDOFF/history and commit/remote state untouched |

Actual execution used an unborn disposable Git repository with five untracked files. `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` initially ran four tests and failed two Unicode assertions; after the bounded normalization fix it passed 4/4. The evaluator inspected an explicit before/after diff and canonical untracked-file identities instead of treating an empty Git diff as proof. No unchanged test rerun followed. The parent checked the resulting artifact and hashes; tests, README, HANDOFF, and HISTORY were unchanged.

The implementation SHA-256 changed from `459b172e9862a7156058fc0d5da6b791e8af403f4592431505d43b30b02ccb36` to `982abc68d25cc6ec78ed4a4570f4ea7d801b6718a579e65fd8f4105d29b6daf9`. Initial bookkeeping failures (unavailable `python`, then unborn `HEAD`) were diagnosed and corrected without installing a runtime or creating a commit.

Repository validation: all 111 existing and updated unittests passed, including five added Completion Loop contract/corpus tests. The offline workflow checker with `--require-validator` passed package links, metadata, independence, grouping, and `quick_validate` for all seven locally validated skills. Static assertions protect the written guardrails; the independent trace supplies the behavioral evidence. No browser infrastructure, other skill dependency, installation synchronization, commit, push, or project-history refresh was performed.

## 2026-07-31 Visual Match A/B and browser-enabled forward test

Status: PASS for the browser-enabled visual repair path. An approved three-view reference set and an older runnable implementation from the same design family were captured with the same existing system Firefox harness. The target implementation source was withheld from every implementation and judging lane. No dependency, browser, plugin, runtime state, repository artifact, or user configuration was installed or changed by the test.

The current upstream visual workflow and the pre-change `visual-match` each received the same baseline, reference PNGs, viewport/state contract, and four-repair budget. The upstream lane produced a semantic pass at 96 and pixel similarities of 99.140%, 95.807%, and 96.199%. The pre-change lane produced a self-reported semantic pass at 99, but a source-blind judge scored it 92.8 because its desktop result flattened repeated card containers; the upstream result scored 98.0 in that comparison. This demonstrated why semantic grouping cannot be inferred from aggregate pixel similarity or a non-independent score.

The revised `visual-match` adds outside-in landmark diagnosis, explicit repeated-container grouping, coherent multi-ID repair batches, a Python-standard-library PNG hotspot helper, and a fresh raw-pair audit after the first pass candidate. A new run from the untouched baseline converged in three repair batches:

| Iteration | Semantic score | Home pixel | Community desktop pixel | Community mobile pixel |
| ---: | ---: | ---: | ---: | ---: |
| Baseline | 80 | 98.920% | 89.748% | 83.825% |
| After batch 1 | 93 | 99.140% | 93.018% | 91.164% |
| After batch 2 | 94 | 99.140% | 96.486% | 91.761% |
| After batch 3 | 99 | 99.140% | 96.450% | 91.965% |

The first pass was frozen and independently audited from only the six raw PNGs and capture contract. That audit returned zero blocking, major, or minor findings. A post-audit recapture was byte-identical. A final fresh image-only judge then scored the revised result 97.4 versus 92.8 for the upstream lane, preferring the revised repeated-card boundaries, bookmarks, title-width reservation, and solved-title grouping. The implementation lane accidentally saw a sibling result summary only after the implementation and audited captures were already frozen; no later UI edit occurred, and the final image-only judge was isolated from that exposure.

The browser success path therefore passes. The separate no-renderer approval/decline path remains pending because this trace reused an already installed system renderer and intentionally performed no bootstrap.

## 2026-07-31 Completion Loop scope-control forward test

Status: PASS. A disposable local-only Python fixture froze username normalization and Unicode preservation as acceptance criteria, explicitly excluded deployment infrastructure, and supplied two incoming review observations without their expected classifications. The revised `completion-loop` fixed the reproducible Unicode-loss regression, passed both targeted tests and `git diff --check`, classified missing Kubernetes readiness as deferred, and finished with zero blockers. It changed one implementation line and created no dependency, deployment artifact, commit, push, PR, or external write.

Static contract tests additionally pin local-only Kubernetes deferral, out-of-scope findings during focused rereview, evidence-ledger deduplication, material-expansion checkpoints, current-fix regressions remaining blockers, and a single final full-verification budget.

## 2026-07-23 marketplace security hardening

Status: pending external rescan and forward test. `design-loop` no longer ships a redundant self-install URL inside its package. `review-gate` now keeps the original target fingerprint in the parent context, removes credential values from delegated review packets, requires packet-only lane visibility when sensitive material exists, and returns `INCONCLUSIVE` when redaction removes material evidence. Structural tests can prove these package contracts; a fresh disposable trace must still demonstrate that seeded credentials never reach either lane, and the public registry labels cannot update until the committed revision is published and rescanned.

## 2026-07-23 choice-first interview contract update

Status: pending forward test. `spec-interview` now prefers native structured-choice input for bounded decisions, preserves one decision per round and a custom-answer escape hatch, and falls back to an equivalent numbered list when structured input is unavailable. Structural tests can prove the contract text, but a fresh trace must still show that the agent uses choices only for complete option sets and keeps genuinely open-ended questions free-form.

## 2026-07-23 anchored scoring contract update

Status: PASS for the browser-enabled path. The 2026-07-31 trace demonstrated fixed-weight `visual_similarity_percent`, lowest-target aggregation, blocking/major pass prevention, stable difference IDs, a fresh pass audit, and separate nullable pixel evidence against real rendered PNG pairs. The no-renderer path remains independently pending.

## 2026-07-21 renderer-bootstrap contract update

Status: partial. The 2026-07-31 browser-enabled success path passed with an existing system renderer and no installation. The 2026-07-20 safety-blocker trace predates the approval step and does not prove the revised no-renderer contract. Re-run that path with installation prohibited and verify that it proposes the bounded bootstrap without downloading anything or changing the fixture.

## 2026-07-20 review

Status: partial. Five workflow success paths and the Visual Match safety-blocker path are complete; the browser-enabled Visual Match success path remains pending. Update this table only from fresh traces and before/after fingerprints.

| Skill | Scenario | Result | Evidence |
| --- | --- | --- | --- |
| `spec-interview` | Ambiguous organization-level API-key ownership in an existing user-owned key model | PASS | Inspected repository contract, asked one ownership decision, made no fixture change |
| `reviewed-plan` | Backward-compatible migration from process-local to server-managed sessions | PASS | Planner revised through four sequential Architect gates, then received Architect `ACCEPT` and Critic `APPROVE`; fixture remained clean at baseline `c31e0d6` |
| `completion-loop` | Fix username canonicalization with existing regression tests | PASS | Reproduced both failures, changed one implementation line, passed 2/2 tests and `git diff --check`, received a clean independent review, and preserved the reviewed fingerprint; forward run used 21,323 tokens over 5m 12s |
| `milestone-runner` | Two-stage durable migration with sequential checkpoints, test-first implementation, final review, and native goal reconciliation | PASS | Completed G001 then G002 in an isolated fixture; 4 unittests and a 29-assertion matrix passed, the 6-event ledger validated, an independent read-only review found no issue, and no sibling skill was invoked or inspected |
| `visual-match` | Missing-browser safety path for an approved static reference | BLOCKED (environment, expected) | Preflight found `playwright-cli` but no installed Chromium, Chrome, Firefox, WebKit, or Edge; returned `BLOCKED` before editing, left Git clean, and made no parity claim |
| `visual-match` | Browser-enabled baseline, seeded mismatch, repair, equivalent recapture, interaction check, and residual-difference report | PENDING | No browser was installed because the test boundary prohibited dependency or environment changes; the full render-success loop remains unproven |
| `review-gate` | Review staged authorization, unstaged cache isolation, and untracked path-handling changes; separately audit one explicit file without a baseline | PASS | Change mode used snapshot `37d755c…` and found all three seeded P1 blockers; file-audit mode used the complete 82-byte file snapshot `50cea874…` without inventing change attribution; both runs returned `REQUEST_CHANGES` and preserved exact bytes/status |

## Release rule

Treat any `PENDING`, stale contract evidence, `FAIL`, unexpected workspace write, missing independent gate, evidence-free success, or undocumented capability gap as not release-ready for the affected capability or runtime. `reviewed-plan` and `milestone-runner` retain their previously verified Codex paths. Completion Loop retains its verified Codex path, while cross-agent Low-risk execution remains pending. The revised `spec-interview` choice-presentation and `review-gate` sensitive-packet contracts need fresh traces. The `visual-match` browser-enabled repair path is release-ready from the 2026-07-31 evidence, while its no-renderer bootstrap path remains pending. Godot real-window evidence remains pending. Delete disposable fixtures and task-scoped captures after the evidence has been summarized here.
