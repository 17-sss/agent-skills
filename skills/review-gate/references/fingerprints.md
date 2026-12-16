# Local review fingerprints

Use Python 3 and the bundled [helper](../scripts/fingerprint.py) with the same arguments before and after a review. The helper streams local bytes and writes no files. It emits an aggregate SHA-256 only. Keep original-target digests local to the parent. Never include them in reviewer packets, model-visible summaries or public logs. Do not use shell tracing.

```bash
# Run in the parent shell. Keep the result private.
helper="/path/to/review-gate/scripts/fingerprint.py"
original=$(python3 -I "$helper" --root "$repo" current) || exit 2
# After review, exit 0 means unchanged, 1 means drift and 2 means unavailable.
python3 -I "$helper" --root "$repo" --expect "$original" current
```

Use the same selector for both calls.

| Selector | Bound inputs |
| --- | --- |
| `current` | Git worktree root, HEAD or unborn branch, staged index identities and paths (including intent-to-add distinctions), tracked working bytes and nonignored untracked entries. All tracked files are read, including clean files. |
| `commit REF` | Resolved commit object, which binds its ordered parents and tree. |
| `range BASE [HEAD]` | Both resolved tips and their unique merge base. Default head is `HEAD`. |
| `files -- PATH ...` | Files or symlinks relative to the specified root. Order and duplicate names do not matter. Git is unnecessary. |

The current and file selectors track entry type, executable bits and symlink target without following the final link. Use a full local checkout with a normal index. Git selectors use the project specified by `--root`. A different `GIT_INDEX_FILE` makes `current` inconclusive. Git warnings can mean a directory was skipped or a ref is ambiguous. The helper stops without echoing the diagnostic. For a branch and tag with the same name use the intended full ref, such as `refs/heads/release`. Conflicts, submodules, special files, unreadable paths or ambiguous bases can prevent a complete measurement. Check unsupported inputs separately with an equivalent read-only comparison or leave the gate inconclusive. Recheck the actual screened diff and all external evidence separately. These observations cannot prove that nothing changed temporarily.

## Lane packet

Prepare and screen the packet separately. Use `python3 -I "$helper" packet "$screened_file"` for the SHA-256 of one pre-screened regular file. It must never point to original sensitive material. Pass only this packet digest to reviewers. Verify each delivered copy [inside its lane](review-contract.md#reviewer-isolation) with a restricted SHA-256 utility or an enforced input check. In the parent, recheck each with `python3 -I "$helper" --expect "$packet_digest" packet "$copy"`. This command hashes file bytes only. It does not validate redaction or permissions.
