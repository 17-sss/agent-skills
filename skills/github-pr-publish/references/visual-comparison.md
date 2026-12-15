# Visual comparisons in PR descriptions

Show the smallest example that lets a reviewer see the change. Follow the repository's PR template and the user's language. Update an existing screenshot section in place and keep the summary, test results and other required fields.

## Choose the evidence

- **Supplied media.** Inspect it first. Use the user's labels or other reliable evidence to identify the order and source. If the order is unclear, draft the rest and ask which is which. Never infer the order from which image looks better or describe a supplied screenshot as a test you ran.
- **Requested capture.** Use the project's preview or test setup. Capture the intended PR base and head separately without disturbing the working tree. Record both revisions and recheck them before publication. Exclude unrelated edits. Match route, data, account, viewport, theme, scroll position and interaction step. Describe any material difference in conditions.
- **New screen.** Show just the result and how to reach it. If a genuine baseline is missing for a change to an existing screen, label what is available and state the gap. Never fabricate a baseline.
- **Motion.** For timing or interaction changes, use a short GIF or a video with a caption describing the action and outcome. Put each video in its own paragraph outside a table.

Inspect the full frame, recording and any audio for secrets, personal data, customer details and internal URLs. Prefer synthetic data. If an asset cannot be inspected or is inappropriate for the PR audience, omit it and explain the gap privately. Keep temporary captures outside tracked source. Do not commit them or send them to another host without authorization.

## Draft the comparison

Name the scenario and describe the observable difference in text. Use a two-column table when the change is legible side by side. For wide screenshots use stacked, labeled images. Keep different viewports or scenarios separate. Use the repository's preferred labels, such as Before / After or AS-IS / TO-BE.

This example uses fictional URLs. Replace both destinations with the actual media before publication.

```markdown
### Checkout on mobile

With a long product name, the purchase button now stays fully visible.

| AS-IS | TO-BE |
| --- | --- |
| ![Right edge of the purchase button is clipped](https://example.invalid/before.png) | ![Name wraps above the full purchase button](https://example.invalid/after.png) |

Chrome, 390 × 844, same cart and product.
```

## Preview and publish

1. **Preview locally.** Show the draft, the intended base and head, and which files go in each position. Check the actual media and Markdown separately from the command preview. A preview must never upload anything, even by pasting files into a web editor.
2. **Use existing links when available.** Verify the destination and intended reviewers' access as far as possible. Avoid expiring links, credentials, chat URLs and machine-local paths. Existing hosted images need no upload flag and work with either creation path.
3. **Match local files.** Keep the Markdown and images in a private temporary directory. Replace the example URLs with `before.png` and `after.png`. Pair each local destination with one `--attach` argument in [the preview command](../README.md#optional-visual-comparison). Remove extras. Unreferenced files can appear below the table. Only execute with authorization for those files and PR creation. Uploads require push access even when no branch push is planned.
4. **Handle missing media.** If the CLI lacks attachment support, use approved hosted links or keep a local draft. An explicitly authorized [browser upload](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files) is another option. Attaching in the editor uploads immediately. Omit unavailable optional media and retain the text. Resolve required gaps before publishing. Keep unresolved paths, sample URLs and placeholders out of the published body.
5. **Verify the result.** Read back the PR body, check the order and confirm the images resolve. Report any rendering or access checks you could not perform. Even after an upload error, a PR or some attachments may already exist. Check the reported URL or look up the PR by head and base before retrying.

See GitHub's [CLI attachment guide](https://docs.github.com/en/github-cli/github-cli/attaching-files-with-github-cli) and [PR creation manual](https://cli.github.com/manual/gh_pr_create) for file handling and partial failures.
