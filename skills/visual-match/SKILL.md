---
name: visual-match
description: Implement or restyle a runnable UI against an approved screenshot, generated image or live URL. Use for strict visual parity with repeated paired-image review and verified repairs across states and viewports.
---

# Visual Match

Use only with a fixed reference. Run the evidence loop here without requiring another skill. Consult [capability routing](references/capability-routing.md) for live or generated references, tool selection or missing renderers.

## Freeze the reference and capture conditions

- Use a user-provided image, an approved generated image or an authorized live URL. Obtain explicit approval of a generated reference before implementation, even when generation ends the turn.
- Record the reference path, viewport, device scale, required interactions, responsive states, exclusions and accepted threshold (default 90). Treat live references as read-only. Do not submit forms, purchase, change settings, permissions or data, or cause external state changes without separate explicit, narrowly scoped authorization. Prefer local or staging fixtures.
- Inspect repository instructions, reusable components and tokens, assets, render paths and checks. Use existing tokens and component variants for reusable decisions. Keep one-off screenshot details local unless broader evidence supports a global rule.
- Before editing, prove equivalent rendering and capture are possible for every required viewport and state. Verify that you can inspect both images. For a new UI use a smoke render until the first candidate exists. Match route, scroll, data, locale, theme, authentication, component state, and animation timing. If no renderer exists, [offer a minimal isolated Chromium bootstrap](references/capability-routing.md#no-renderer-available) with network, disk and cache effects. Obtain approval unless already authorized. Remember that the skill invocation alone is not installation approval. Preserve manifests, lockfiles and `node_modules`. Smoke-test an approved bootstrap. If capture remains unavailable, stop before editing with `BLOCKED`.
- Keep the reference, conditions and numbered captures in one task-scoped temporary or ignored artifact directory. Keep evidence outside the skill and agent configuration. Never commit it unless requested.

## Compare before each repair

Read the [verdict contract](references/visual-verdict-contract.md) and [rubric](references/comparison-rubric.md) for the first comparison. If there is no runnable candidate, build the smallest one after approval and capture preflight. Then do not make another UI edit until the latest candidate has a valid native visual verdict.

1. Capture every required target to a fresh path. Inspect raw reference and candidate pairs at useful detail before reading code or pixel output. The reviewer must remain read-only. Diagnose from outside in. Compare the capture frame, regions, repeated group boundaries, component geometry, typography, surfaces and assets. For geometry drift record a compact table of landmark positions.
2. Record all visible material differences in the same evidence file. Keep unresolved IDs stable and link each issue to a repair and next check. Check for regressions on later passes.
3. After raw inspection run the bundled PNG comparator for equivalent supported images. Use bounds and hotspots to locate differences. Record `pixel_similarity_percent`, method and tolerance separately or `null` if unsupported. Never substitute pixel similarity for semantic review.
4. Score iteration 1 with the agreed threshold. Every later report requires the immediately preceding full report. Keep target IDs and reference paths fixed. A missing or invalid report prohibits the next UI edit.
5. For `revise`, plan one coherent repair batch tied to reported IDs and a common cause. For `fail`, correct capture conditions, category mismatch or blocking defects first. Recapture every target after edits. Recheck assumptions if the score stalls and the same material difference survives two consecutive repairs. After three evidence-backed attempts with no new safe correction path, report the blocker.

Both helpers use the Python standard library. Run from the artifact root and keep separate reports per iteration.

```bash
python3 <skill-dir>/scripts/compare_png.py <reference.png> <candidate.png> \
  --heatmap <iteration-dir>/heatmap.png --output <iteration-dir>/pixel-report.json
python3 <skill-dir>/scripts/score_visual_match.py iterations/001/evidence.json \
  --threshold 90 > iterations/001/report.json
python3 <skill-dir>/scripts/score_visual_match.py iterations/002/evidence.json \
  --previous iterations/001/report.json > iterations/002/report.json
```

## Verify completion

Freeze the first pass candidate for a fresh final paired-image audit. Inspect raw images without prior scores, reasoning, pixel output or code. Check repeated grouping, landmarks, typography, responsive navigation and controls. Use an authorized fresh read-only reviewer when available, otherwise repeat in the current image surface. A missed material difference requires fresh captures, a new numbered non-pass report and another repair cycle.

Require equivalent captures, category match, high confidence, minimum target `score >= 90` (or the user-agreed threshold), zero blocking or major issues, successful interaction and focus checks, and no critical overflow, clipping or overlap. Run applicable tests, typecheck, lint and build. Review the final diff. Revalidate after changes.

Report each final paired-image verdict, evidence paths, aggregate report and lowest `visual_similarity_percent`. Include functional checks and explain any accepted differences or exclusions. Ineligible comparisons have no fidelity score. An unresolved blocking or major difference leaves the task `BLOCKED` or `INCOMPLETE`. The scorer alone cannot prove parity.
