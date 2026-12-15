# Where each explanation belongs

## Start with the first task

Use the project's primary audience to choose the example. Treat the following as alternatives. Reuse established headings, voice and file names.

| Project | Useful detail in the root | If the explanation grows long |
| --- | --- | --- |
| CLI or script | Runtime, install or checkout path, sample input, command, output, effects on files | Flag combinations, shell-specific setup, recovery procedures |
| Library | Supported host, dependency, smallest working import and call, expected value | Full API reference, framework integrations, migration tables |
| Web or desktop app | User problem, supported environment, required settings, how to open it, one interaction and its visible result | Multi-step tours, administration, deployment variants |
| Service | Dependencies, safe sample configuration, start, harmless request, expected response | Production rollout, backups, failure recovery |
| Monorepo | Shared setup, a complete example for one representative package, compact links to the others | Long package-specific setup beside each package, shared procedures in one place |
| Dataset, catalog or prototype | Scope, a real example, how to find and interpret it, known gaps | Schema reference, collection method, future design decisions |

Identify the correct entry point before writing. A package consumer may need an import while a maintainer needs a source build. Give the primary reader the direct path. Include a short secondary path inline when it fits.

Use headings that name the task and put its explanation next to the example. A short table works well for choosing between packages, options or platforms. Use a numbered sequence when order matters. Keep badges, language selectors and preview images from pushing the project's purpose out of view.

## Decide whether to split

Follow the user's requested format and existing publishing model first. A short entry page can suit a documentation site, a repository that indexes independent packages or an explicit request for a concise README. Describe what readers can do, point them to the specific guide or package that gets them started and check that destination. Reuse a working guide even when its instructions would fit inline. Avoid a chain of indexes.

When the project has no established split, start with these checks.

1. **Try the inline version.** Keep a short option table, a small example, a warning or one screenshot with its explanation. Remove repeated marketing copy and redundant headings. Avoid word counts or a mandatory folder tree.
2. **Check the interruption.** Does a reader have to scroll through unrelated deployment variants, a lengthy API catalog or a sequence of screenshots just to finish the common task? Extract that material as one coherent guide. Preserve the recommended choice, its consequences, the working example and a specific link in the README.
3. **Reuse destinations.** Prefer an existing document or package README. A single long topic can live in `docs/<topic>.md`. Group related pages under `docs/guide/`, `docs/development/`, `docs/architecture/` or `docs/operations/` when several pages need navigation. Add a `docs/README.md` when direct links no longer make the collection easy to browse.
4. **Respect ownership.** Keep plans, decisions and verification records with their existing owners. Create such records only for a requested need. Avoid turning a user guide into a work log. Check content globs, build routes and visibility before adding files to a published docs tree. Keep private material out of public outputs.

Existing translations, media and project-mandated files can have their own paths even for a short README. Avoid empty directories for future topics. If an earlier split left readers without a way to start, restore the missing explanation or direct link in place.

## Example that fits in one file

The following fictional utility is small enough for a single README. Replace every detail with evidence from the target project.

````markdown
# Rowcount

Check how many data rows a CSV export contains before you import it. Rowcount skips the header and leaves the file untouched.

## Count your first export

Use Python 3.10 or later. From the checkout root, run the included example.

```sh
python3 rowcount.py samples/orders.csv
```

The sample prints `2` for its two orders. Replace `samples/orders.csv` with your export path. For files with no header, pass `--no-header` to count the first row too.
````

If this tool later gains a dozen dialect settings and a troubleshooting flow for malformed exports, keep the sample and common flag here. Explain the default dialect briefly and link to the detailed import guide. Adding one more flag alone does not warrant a new page.
