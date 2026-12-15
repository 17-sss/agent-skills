# Posting GitHub reviews

Read this reference only after the user explicitly asks to publish a review or confirms a prepared draft. Preserve the authorized target, content and event.

## Before any write

1. Identify the active authenticated account and tell the user. With the CLI, suppress auth output and check `gh api user --hostname github.com --jq .login`. If the expected identity is unavailable, stop.
2. Compare the canonical PR URL, number, `headRefOid`, `baseRefOid` and `baseRefName` with the reviewed values immediately before writing. Re-fetch from the same host and repository. If any value differs or is missing, refresh the diff, evidence and authorized draft before proceeding.
3. Keep every finding within the PR Scope Rule. Default to one batched comment review. Only set `"event": "APPROVE"` or `"event": "REQUEST_CHANGES"` at the user's explicit request.
4. Bind the review request to the reviewed head with `commit_id`. The revision check is a point-in-time observation. GitHub can still change between the read and write. Never report a stale review as covering newer commits.

## Summary review

Use the canonical github.com PR URL or `OWNER/REPO#123`. A number requires `--repo OWNER/REPO`. Supply each revision once and select at most one review event. Conflicting repositories, repeated revision flags and multiple event flags stop the helper before submission. Read the three revision values from the successful collection manifest as data. Do not execute the manifest. Preview first if useful.

```bash
<skill-dir>/scripts/post_review.sh OWNER/REPO#123 review.md \
  --commit-sha "$head_sha" --base-sha "$base_sha" --base-ref "$base_ref" --dry-run
```

Omit `--dry-run` only for the authorized submission. The helper checks the target, sends the body via standard input to the review API and verifies the receipt. Use `--approve` or `--request-changes` only within the authorized scope. An authorized integration can submit the same event, body and reviewed commit ID if it supports these checks.

For older preview commands, `--dry-run` accepts a branch or local PR number and an optional `--commit-sha` alone. This can verify the head when authenticated. It cannot establish base freshness. For submission use the canonical PR and both revisions from the reviewed manifest. Never fill missing reviewed values from a newer PR without reviewing it.

## Inline comments

Inspect the current PR patch and verify path, hunk and both ends of each range. For a head-side line use `side: RIGHT` with the current file's line number. For a removed line use `LEFT` with the base-side number. Use `start_line` and `start_side` for verified ranges. Avoid deprecated `position`. If the mapping is uncertain, omit the inline comment. Use a summary only with a reliable changed-line anchor.

For example, check the file's PR hunks and compare the corresponding numbered lines in a verified head checkout.

```bash
gh api --hostname github.com repos/OWNER/REPO/pulls/NUMBER/files --paginate \
  --jq '.[] | select(.filename == "src/example.ts") | .patch'
nl -ba src/example.ts | sed -n '38,46p'
```

Prefer one JSON payload in a private temporary file created with `mktemp`. Keep the top-level body brief. Put consequences and fixes in the inline comments. Leave routine validation and unrelated test gaps in the user response. Exclude credentials and private logs.

```json
{
  "event": "COMMENT",
  "commit_id": "<reviewed-headRefOid>",
  "body": "Reviewed the diff and left inline comments.",
  "comments": [
    {
      "path": "src/example.ts",
      "line": 42,
      "side": "RIGHT",
      "body": "The retry now submits the same order twice after a timeout. Reuse the idempotency key and cover a delayed response."
    }
  ]
}
```

After comparing both revisions and the base branch again, submit the verified file.

```bash
gh api --hostname github.com repos/OWNER/REPO/pulls/NUMBER/reviews \
  --method POST --input "$payload" \
  --jq '{id, state, html_url, commit_id, user: .user.login}'
```

Delete the exact task-scoped payload when no longer needed. Check mapping errors against the refreshed patch before considering another attempt.

## Existing discussion

If the user authorized a reply, reload that specific PR and thread, check for newer replies and verify the target root. Use the connector's reply operation, GraphQL review thread ID or REST `repos/OWNER/REPO/pulls/NUMBER/comments/ROOT_COMMENT_ID/replies` with the numeric top-level comment ID and approved body. Do not reply to a reply ID or create a duplicate review. Check the returned author, root and link. Resolving or reopening requires separate authorization.

## Verify the result

Confirm a positive review ID, `commit_id`, a link on the intended PR and that `user.login` matches the authenticated account. Expected states are `COMMENTED`, `APPROVED` and `CHANGES_REQUESTED` respectively. Return the verified link. For a timeout, unexpected receipt or ambiguous failure, inspect the PR's review list and comments before retrying. Report any uncertainty. A failed local verification can follow a successful remote write.
