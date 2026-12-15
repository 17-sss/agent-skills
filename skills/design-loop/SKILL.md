---
name: design-loop
description: Build, improve or audit runnable interfaces using rendered screenshots and interaction checks. Use for product UI, dashboards, responsive layouts, game screens, visual alternatives, design rules or optional Product Design exploration.
---

# Design Loop

Identify the screen, user task, target viewports, behavior to preserve, requested mode and completion criteria. Ask only about consequential unknowns. Follow repository instructions, design docs, components, tokens and assets. Distinguish observed rules from assumptions. For requested research, check primary sources and apply them in the product's context.

## Choose the scope

- **Audit only.** Inspect and report without editing. Reuse current screenshots and traces that cover the request. For missing states, [capture and inspect](#establish-evidence) the running UI and exercise the relevant flow when authorized and available. Inspect pixels before diagnosing with code. Rank findings by impact (blocking, major, minor), cite the affected state, propose a fix and identify gaps. Separate observed failures, code-based risks and untested behavior. A screenshot cannot prove an interaction. Stop after the audit.
- **Build or improve.** Follow the loop below. Use a design-source workflow when durable product direction is the task, or strict visual matching when fidelity to a specific reference is the acceptance criterion.
- When Product Design is explicitly invoked or exploration is the primary task, consult [optional routing](references/surface-capability-guide.md#optional-product-design-routing) and return to rendered verification. Keep the package usable when that plugin is unavailable.
- For variants or reusable rules, consult [comparison and extraction](references/surface-capability-guide.md#alternative-comparison-and-rule-extraction). For a reusable task brief, see [prompt recipes](references/prompt-recipes.md).

## Establish evidence

Reuse the existing browser, app preview or repository harness. For special capture surfaces or raster assets, consult the relevant section of the [capability guide](references/surface-capability-guide.md). Prefer repository viewports. Otherwise start with desktop `1440 x 900` and mobile `390 x 844`.

Keep route, seed data, account state, viewport, scroll position and open state stable between captures. Identify which build and state each image or trace represents. After an edit, earlier captures are comparison material only for affected states. If evidence is stale or cannot be inspected, report the exact gap and limit conclusions to what was observed.

If nothing can render and capture the target, follow [Optional Chromium Bootstrap](references/surface-capability-guide.md#optional-chromium-bootstrap). Offer a minimal isolated Chromium bootstrap only with explicit user approval unless installation was already authorized. Remember that the skill invocation alone is not installation approval. Do not modify the target repository's manifests, lockfiles or `node_modules` to obtain a browser.

## Build and verify

1. **Baseline.** Run the supported preview. For existing UI, reproduce the journey, capture target states before major edits and note relevant console, network or hydration failures. For new UI, capture the first functional render. Keep transient evidence outside tracked source.
2. **Implement.** Make the primary task work first. Reuse the framework, layout primitives and assets. Establish hierarchy, typography, navigation and responsive behavior. Avoid dependencies solely for polish. Generate a raster asset only when it adds value and inspect it in context.
3. **Inspect.** Review actual pixels at every target viewport before using DOM or style details to explain issues. Use the [visual review rubric](references/visual-review-rubric.md) for the full review. Check hierarchy, readability, spacing, overflow, clipping and obscured controls. Reproduce suspected failures at the relevant size or text scale before calling them confirmed.
4. **Exercise.** Use stable selectors and representative data. Check click or tap, keyboard order, visible focus, hover versus touch, dismissal and focus return where relevant. Test a stateful control through change, cancel, reopen, apply and reopen. Confirm the resulting content and persisted selection. Include applicable loading, empty, error, disabled and success states. Check for runtime failures and layout shifts.
5. **Correct and recheck.** Address one related group of issues per pass. Recapture affected states, compare like for like, repeat affected interactions and run focused checks. Expand coverage for shared changes. Keep only verified improvements and preserve unrelated work.

## Stop on evidence

Honor requested review counts. Otherwise stop on the first verified pass that meets the criteria. Continue only with a concrete unresolved issue and a plausible fix. If verification stalls, report the remaining gap. Never claim visual or interaction success from a build alone.

Report changed files, important fixes, viewports and flows inspected, evidence locations, applicable tests, lint, typecheck and build results, and unverified environments.
