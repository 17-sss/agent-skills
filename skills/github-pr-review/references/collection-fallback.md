# Manual GitHub PR collection

A GitHub integration or API can provide the same read-only evidence when the helper or CLI is unavailable. Resolve the canonical repository and number first. Obtain both revision IDs and the base branch from PR metadata or equivalent head and base objects. Check that every page belongs to that PR. Sanitize before persisting output.

```bash
gh pr view OWNER_BRANCH --repo OWNER/REPO --json number,url,headRefOid,baseRefOid,baseRefName
# Use the returned URL for every subsequent command.
gh pr view "$url" --json title,body,author,changedFiles,files,reviews,reviewRequests,statusCheckRollup
gh pr diff "$url" --name-only
gh pr diff "$url"
gh pr checks "$url"
gh pr view "$url" --json number,url,headRefOid,baseRefOid,baseRefName
```

Compare the first and last targets. Refresh on drift. Compare the file count with the collected paths, account for renames and binary files, and recover missing hunks from a verified local merge-base-to-head comparison where possible. Treat failed or pending checks separately from unavailable check access.

Public reads may work without login. For private access or posting with the CLI, check `gh auth status --active --hostname github.com` with output suppressed, then `gh api user --hostname github.com --jq .login`. Use `gh auth login` for OAuth when setup is requested. Never request raw credentials. Distinguish authentication failure, insufficient scopes, organization SSO and a wrong target. A private repository can return 404 for missing access. Browser automation is a last resort only on explicit request.
