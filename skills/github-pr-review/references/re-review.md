# Re-review a changed pull request

1. Refresh the canonical URL, head SHA, base SHA, base branch and current patch. If either side moved, compare the full current PR diff. Use the previous head only to locate changes since the last review.
2. Read prior findings and all relevant replies, including resolved and outdated threads. Prefer a connector that exposes thread IDs, comment IDs and pagination. The PR's summary reviews alone omit discussion state.
3. Match by behavior, path, changed hunk and thread identity. Retest the original trigger against the reviewed head. A resolved thread may regress. An outdated line can still describe a live problem.
4. Report fixed items with evidence, outstanding items with their existing thread, newly introduced regressions at a current diff anchor and inconclusive cases with the missing evidence. Keep unrelated pre-existing issues separate.
5. Avoid duplicate findings. If asked to reply, refresh the thread immediately before posting and use its existing root. Never implicitly resolve, reopen or publish a separate review. Disclose unavailable pages instead of claiming discussion coverage.

## Optional CLI read

Use an authenticated read-only GraphQL query when the integration cannot supply thread state. Keep output private and sanitized. Replace the sample repository and number.

```bash
gh api graphql --hostname github.com --paginate -F owner=OWNER -F repo=REPO -F number=123 -f query='
query($owner:String!, $repo:String!, $number:Int!, $endCursor:String) {
  repository(owner:$owner, name:$repo) {
    pullRequest(number:$number) {
      headRefOid baseRefOid baseRefName
      reviewThreads(first:50, after:$endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id path line originalLine isResolved isOutdated
          comments(first:10) {
            totalCount
            nodes { id url body author { login } }
          }
        }
      }
    }
  }
}'
```

This paginates threads only. If a thread has more comments than returned, fetch the remaining replies separately using its node ID and the comments connection with its own cursor. Recheck both revisions after pagination. For REST replies, verify the top-level numeric comment ID separately. GraphQL node IDs are not numeric REST IDs.
