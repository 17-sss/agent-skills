# Updating existing documentation

## Follow the change

- Establish the target version and the requested scope. Compare the supplied change, relevant diff or release with current entry points, configuration, tests and examples. Avoid guessing that a new working-tree feature has shipped.
- Find the pages that teach the changed task. Search for its previous command, setting, heading, path or asset name in other languages, indexes, package READMEs and site navigation. Check references into a page as well as links going out.
- Edit the owning explanation and affected summaries in place. Preserve the author's examples, meaningful caveats, manual edits and unrelated content. A second pass with the same inputs should produce no duplicate section, file, image, date change or formatting churn.
- When a move is necessary, map old paths and anchors to their destinations, repair links from each referring file and check for external consumers. Keep stable public locations when feasible. Leave uncertain or unrelated files in place. Never import a whole external notes folder to fix a single broken link.
- When only a review is requested, describe the gaps and concrete repairs without changing files or running commands that leave project artifacts.

For example, if the CLI now requires an output directory, update the root command, explain the new side effect before the example, show where to find the result and check any translated instructions or screenshots showing the old command. Leave an accurate description of the old release in historical records.

## Languages

Honor explicit language choices and existing layouts. For a new public README with no language convention, start in English. Add translations when requested or maintained by the project. Use its documentation locales. If the intended languages are unclear, resolve them before multiplying pages. Application translations alone do not define the documentation set.

For a new multilingual layout, keep the default README at the root and put translations at `docs/readme/README.<locale>.md`. Link each language to the others near the top, using the language names readers recognize. Avoid duplicating the default file. If long guides need translation, use `docs/guide/<locale>/<topic>.md`. Preserve existing alternatives such as sibling READMEs.

Check each path from its own page. For example, the root links to `docs/readme/README.ko.md`. That page links back with `../../README.md` and to a Korean guide with `../guide/ko/setup.md`. Link to an available fallback with its language visible if the local guide does not exist. Match prerequisites, commands, outputs, warnings and decisions across maintained locales, allowing natural phrasing and different heading anchors. Report gaps outside the authorized scope.

## Screenshots and other attachments

1. **Inspect the supplied asset.** Determine what it demonstrates, whether it matches the relevant version and whether it is intended for the repository. Check for secrets, personal data and private content. If a file cannot be inspected or is unsuitable for the audience, leave it out, explain the issue and continue with independent edits. Never invent a future image or link to a chat, a home directory or a temporary file.
2. **Choose its place.** Keep a representative preview in the README near the benefit it illustrates. Put a short step image beside that step. Extract a long visual walkthrough only when it obscures the common path. Keep the key action and result in text.
3. **Reuse assets.** Prefer the established asset folder. Otherwise copy the supplied file to a stable, descriptive project path such as `docs/assets/export-preview.png`. Check existing names and content first. Reuse identical bytes, keep originals intact and avoid overwriting unrelated files. For an intentional replacement, check every consumer before reusing the same path. If only one page should change, give the new version a distinct name.
4. **Link and describe.** Use relative image paths. For the same shared preview, the root uses `docs/assets/export-preview.png` and a translated README under `docs/readme/` uses `../assets/export-preview.png`. Describe what matters in each page's language, for example “The export panel shows two rows ready to download.” Use empty alt text for purely decorative or redundant images. Explain essential chart data in prose or a table.
5. **Check the result.** Verify the asset opens and its file type matches. Preview at reading width and on a narrow screen when possible. If readers need to inspect fine detail, let them open the full-size image and keep essential labels or values in the text. Check filenames, case, alt text, captions, translated references and any routes that publish the asset. Report a missing preview capability explicitly. Do not claim visual verification based on a path check.
