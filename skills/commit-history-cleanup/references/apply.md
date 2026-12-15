# Selective local rewrite

Use a trusted working tree with no other Git operation in progress. Do not bypass project checks, signing rules or branch protections.

## Prepare a plan

Copy the inspection's `plan` object, keeping `worktree`, `branch`, `base`, `base_oid` and `head` unchanged. Replace only `groups`. Use full IDs from the inspection in place of the illustrative letters below.

```json
[
  {"action": "fixup", "commits": ["A", "C"]},
  {"action": "squash", "commits": ["D", "E"], "message": "Validate only configured upload paths\n\nSkip disabled destinations during startup."}
]
```

In `A B C D E`, this produces `(A+C) B (D+E)`. A keeps its original message. D gets the supplied message. Unlisted commits keep their relative order. Each group starts with its oldest member and lists subsequent corrections in order. No commit may occur twice. An empty list leaves all refs untouched.

Keep a plan file private and outside the working tree or supply the JSON object through `--plan -` on stdin. Run the same plan without `--apply` first.

```bash
python3 "$SKILL_DIR/scripts/cleanup.py" --repo "$REPO" --plan "$PLAN"
```

Compare the proposed sequence to the patches. Check `other_refs` for affected branches, remote-tracking refs and tags. The helper leaves them in place. Local refs can be stale and do not establish exclusive ownership. Confirm the intended scope for shared or already reviewed work. Keep the review read-only if the project requires preserving review commits.

Resolve blockers before applying. The helper supports a clean linear topic branch. It refuses folds across authors, signature loss in the rewritten suffix, and changes to a pinned worktree, branch, tip or base. It also checks whether replay could overwrite ignored files or paths hidden by index flags. For an ambiguous base, merge topology, protected branch or conflicting policy, report the constraint and keep the existing history. Do not work around a refusal with a reset or a broader rebase.

## Apply and verify

Only run this command when the user authorized the local rewrite.

```bash
python3 "$SKILL_DIR/scripts/cleanup.py" --repo "$REPO" --plan "$PLAN" --apply
```

The helper saves a unique local ref under `refs/backup/commit-history-cleanup/` and runs interactive rebase from the parent of the first affected commit. It pauses before updating the branch to check the final tree, linear parent sequence, count, authors, messages and clean status. It also compares intermediate trees wherever the same set of original commits has been replayed. It then confirms the branch and backup and returns the old-to-new mapping. Keep the backup.

Inspect the resulting log and any reordered patches. For a moved correction, check the affected intermediate commits with the project's targeted tests when feasible. Tree equality verifies tracked content only. State which checks actually ran.

## Recovery and publication

On failure the helper attempts to abort its own rebase if the original branch is unchanged and the worktree is clean or contains only unresolved conflicts. Additional changes can leave the rebase paused. Check `git status`, the branch, the backup and the original tip. Preserve any new work first. Use `git rebase --abort` only after confirming that this is the same operation and that no later work will be lost. Never skip a conflicting commit.

If restoration after success is requested, verify a clean worktree, the same branch still at the returned `after` ID, the backup at `before`, and identical trees. Under those conditions a guarded `git update-ref "$BRANCH" "$BEFORE" "$AFTER"` can restore the full branch ref without changing files. Otherwise preserve both versions and investigate.

The helper performs no push. If publication is separately authorized, verify the exact remote, branch, expected pre-rewrite remote tip and collaborator state. Stop on unexpected remote changes. A non-fast-forward update needs explicit authorization and an exact `--force-with-lease=refs/heads/<branch>:<expected-remote-oid>`. Never use an unconditional force push.
