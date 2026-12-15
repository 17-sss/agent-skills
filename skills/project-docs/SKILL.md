---
name: project-docs
description: Create, organize, update, or audit a project's README and supporting documentation. Use for first-use instructions, deciding what belongs in docs/, refreshing guides after code changes, multilingual READMEs, and adding or replacing screenshots in repository docs.
---

# Project Docs

Match the README to the reader, the user's requested format and the project's existing structure. By default, help a newcomer understand the value, try one realistic task and recognize success from the root README alone.

If the user wants a short overview or the project deliberately uses the README as an index, keep it brief. Explain the purpose, give the next action and link directly to the maintained starting point. Check the destination before assuming that a bare list of links is intentional. Explicit requests for length, language or placement take priority over these defaults.

## Choose the scope

Infer the action from natural language. Combine modes when the request covers several tasks.

| Mode | Action |
| --- | --- |
| `init` | Inspect the project and write the missing introduction and first-use path. A single README may complete the job. |
| `organize` | Consolidate repeated explanations and restore missing context. Preserve useful content, existing URLs and intentional divisions between pages. |
| `update` | Trace a feature, correction, attachment or release through the affected sections, examples, translations and links. Edit in place. |
| `audit` | Stay read-only. Report specific gaps with file locations, evidence, reader impact and a suggested fix. A request for a proposal also stops before edits. |

Read applicable instructions, the existing docs and their consumers first. Check the worktree for edits to preserve. Identify the intended reader, primary task, supported version and language from the request, manifests, entry points, examples, tests and configuration. Check whether `docs/` already feeds a site or application. For generated pages, locate the source before editing. Keep targeted requests such as "add this screenshot" limited to that change and its affected references.

For new or reorganized documentation, read [placement and examples](references/placement.md). For updates, moves, translations or images, read [maintenance and media](references/maintenance.md). Use both when they overlap.

## Choose how much belongs in the README

1. Explain who benefits, what they can accomplish and a concrete situation where it matters. Show the most useful capabilities in context.
2. Give the prerequisites, working directory, necessary setup and **one complete path to a result**. Include a realistic input, invocation or UI action, the observable outcome and any essential limitations or side effects. Use the project's real names and commands.
3. Keep short explanations, common options and likely first-run fixes close to that example. Add a representative visual when it helps. Write the steps so they still work with images hidden.
4. Trim repetition first. When detail disrupts the main task, leave the useful short answer and a descriptive relative link at the point of need. Retain existing specialist pages that still serve their readers.

**Test the chosen path.** For a self-contained README, try the first task without following links and restore missing essentials. For a short entry page, follow its link and confirm readers land at the right instructions without having to search. For a non-runnable or early project, show what exists, how to use or inspect it and what remains unavailable. Never invent a release, command, result, license or screenshot.

## Verify the change

- Walk the example as written. Check commands, versions and paths against source. Run safe examples in a disposable location when possible. Keep execution evidence separate from static inspection.
- Check incoming links after renames, language switches, image paths and changed anchors. Prefer the project's own renderer for generated routes and custom Markdown. For ordinary repository Markdown, use the [offline checker](scripts/check_docs.py) with the affected files, including pages that link to them.

  ```sh
  python3 "<skill-dir>/scripts/check_docs.py" --root "<project-root>" README.md
  ```

  Resolve `<skill-dir>` from this file and replace both placeholders. Append every page to scan as a project-relative path. The Python 3.9+ helper checks the named files for local targets and common Markdown anchors offline. It treats a leading slash as the repository root, skips external URLs and does not crawl linked pages, assess prose, execute examples or verify image content. Errors return a nonzero status. Review warnings, site routes and custom syntax manually. Without Python, use equivalent repository tools or inspect the links directly.
- Verify new documents and images can travel with the repository. Inspect ignored and untracked paths as well as the diff. Check actual publication paths separately when the README also ships in a package or website.
- Compare the result to the request. Preserve unrelated edits and avoid creating scaffolding, agent rules, tracking files or publication changes as side effects. Report what stayed in the README, any reason for splitting, what changed and the precise checks and gaps relevant to the task.
