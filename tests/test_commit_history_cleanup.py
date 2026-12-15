"""Exercise selective history cleanup only in disposable, offline Git repositories."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "commit-history-cleanup"


def fixup(*ids):
    return {"action": "fixup", "commits": list(ids)}


def squash(message, *ids):
    return {"action": "squash", "commits": list(ids), "message": message}


class HistoryCleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="history test '")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=str(self.root), XDG_CONFIG_HOME=str(self.root),
                        TMPDIR=str(self.root), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        self.script = shutil.copytree(SKILL, self.root / "skill") / "scripts" / "cleanup.py"
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.base = self.commit("Initial", "base")
        self.git("switch", "-qc", "topic")

    def git(self, *args, data=None):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, text=True,
                              input=data, capture_output=True, check=True).stdout.strip()

    def commit(self, message, path, text=None):
        (self.repo / path).write_text(text if text is not None else message + "\n")
        self.git("add", "--", path)
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def invoke(self, *args, plan=None, error=None):
        command = [sys.executable, str(self.script), "--repo", str(self.repo), *args]
        if plan is not None:
            command.extend(["--plan", "-"])
        result = subprocess.run(command, cwd=self.root, env=self.env, text=True,
                                input=json.dumps(plan), capture_output=True, timeout=20)
        if error is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def plan(self, *groups):
        return dict(self.invoke("--base", "main")["plan"], groups=list(groups))

    def snapshot(self):
        return (self.git("show-ref"), self.git("reflog", "--all"),
                (self.repo / ".git/index").read_bytes(),
                self.git("--no-optional-locks", "status", "--porcelain"))

    def test_inspection_preview_and_empty_plan_leave_repository_untouched(self):
        a = self.commit("New feature", "file")
        b = self.commit("Correction", "file")
        before = self.snapshot()
        report = self.invoke("--base", "main")
        self.assertEqual(report["fork"], self.base)
        self.assertEqual([c["oid"] for c in report["commits"]], [a, b])
        self.assertEqual(report["blockers"], [])
        self.assertEqual(self.invoke("--apply", plan=report["plan"])["status"], "unchanged")
        preview = self.invoke(plan=self.plan(fixup(a, b)))
        self.assertEqual(preview["status"], "preview")
        self.assertEqual(preview["sequence"][0]["commits"], [a, b])
        self.invoke("--base", "main", "--apply", error="--plan")
        self.assertEqual(before, self.snapshot())

    def test_reorder_and_squash_preserve_prefix_other_refs_and_original_fork(self):
        prefix = self.commit("Existing independent work", "first")
        a = self.commit("Check inputs", "a")
        b = self.commit("Display another value", "b")
        c = self.commit("Handle blanks", "a")
        d = self.commit("Draft", "d")
        e = self.commit("Improve", "d")
        f = self.commit("fixup! Check inputs", "other")
        self.git("branch", "dependent", b)
        self.git("tag", "release-test", e)
        self.git("update-ref", "refs/remotes/origin/topic", f)
        self.git("switch", "-q", "main")
        ahead = self.commit("Later upstream work", "new")
        self.git("switch", "-q", "topic")
        for option in ("rebase.updateRefs", "rebase.autoSquash", "rebase.autoStash",
                       "rebase.abbreviateCommands", "rebase.rebaseMerges"):
            self.git("config", option, "true")
        message = "계산 검증\n\nPreserve literal $(touch UNWANTED) and $HOME."
        plan = self.plan(squash(message, d, e), fixup(a, c))
        preview = self.invoke(plan=plan)
        self.assertEqual(set(preview["other_refs"]),
                         {"refs/heads/dependent", "refs/remotes/origin/topic", "refs/tags/release-test"})
        path = self.root / "plan.json"
        path.write_text(json.dumps(plan))
        result = self.invoke("--plan", str(path), "--apply")
        self.assertEqual(result["count"], 5)
        self.assertEqual(self.git("merge-base", "main", "HEAD"), self.base)
        self.assertEqual(self.git("rev-parse", "main"), ahead)
        self.assertEqual(self.git("rev-parse", result["backup"]), f)
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), self.git("rev-parse", f + "^{tree}"))
        self.assertEqual(self.git("rev-parse", "dependent"), b)
        self.assertEqual(self.git("rev-parse", "release-test"), e)
        self.assertEqual(self.git("rev-parse", "origin/topic"), f)
        mapping = result["old_to_new"]
        self.assertEqual(mapping[prefix], prefix)
        self.assertEqual(mapping[a], mapping[c])
        self.assertEqual(mapping[d], mapping[e])
        self.assertEqual(self.git("show", "-s", "--format=%B", mapping[d]), message)
        self.assertEqual(self.git("rev-list", "--reverse", "main..HEAD").splitlines(),
                         [mapping[x] for x in (prefix, a, b, d, f)])
        self.assertEqual(self.git("show", "--format=", "--name-only", mapping[a]), "a")
        self.assertEqual(self.git("show", "--format=", "--name-only", mapping[b]), "b")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertFalse((self.repo / "UNWANTED").exists())
        self.assertFalse((self.repo / "new").exists())
        self.git("update-ref", result["branch"], result["before"], result["after"])
        self.assertEqual(self.git("rev-parse", "HEAD"), f)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_reject_invalid_or_overlapping_plan_without_writing_a_backup(self):
        a = self.commit("A", "file")
        b = self.commit("B", "file")
        c = self.commit("C", "more")
        start = self.snapshot()
        invalid = [
            ([fixup(a)], "at least two"), ([fixup(a[:7], b)], "full commit ID"),
            ([fixup(self.base, a)], "in-range"), ([fixup(b, a)], "oldest first"),
            ([fixup(a, b), fixup(b, c)], "only one group"),
            ([{"action": "exec", "commits": [a, b]}], "Only fixup"),
            ([dict(fixup(a, b), message="ignored")], "Expected fields"),
            ([squash(" ", b, c)], "complete commit message"),
        ]
        for groups, error in invalid:
            with self.subTest(groups=groups):
                self.invoke("--apply", plan=self.plan(*groups), error=error)
        self.assertEqual(self.snapshot(), start)

    def test_stale_branch_tip_or_base(self):
        a = self.commit("Initial check", "a")
        b = self.commit("Refine", "a")
        plan = self.plan(fixup(a, b))
        self.git("switch", "-qc", "other")
        self.invoke("--apply", plan=plan, error="Stale")
        self.git("switch", "-q", "topic")
        self.git("update-ref", "refs/heads/main", a)
        self.invoke("--apply", plan=plan, error="Stale")
        self.git("update-ref", "refs/heads/main", self.base)
        tip = self.commit("Additional work", "b")
        self.invoke("--apply", plan=plan, error="Stale")
        self.assertEqual(self.git("rev-parse", "HEAD"), tip)
        self.assertFalse(self.git("for-each-ref", "refs/backup"))

    def test_dirty_staged_untracked_and_in_progress_work_survive(self):
        a = self.commit("Initial check", "a")
        b = self.commit("Refine", "a")
        plan = self.plan(fixup(a, b))
        progress = self.repo / ".git/rebase-merge"
        progress.mkdir()
        self.invoke("--apply", plan=plan, error="Operation in progress")
        self.assertTrue(progress.exists())
        progress.rmdir()
        self.git("config", "rebase.autoStash", "true")
        for path, stage in (("scratch", False), ("a", False), ("a", True)):
            with self.subTest(path=path, stage=stage):
                file = self.repo / path
                file.write_text("keep this edit")
                if stage:
                    self.git("add", "--", path)
                before = self.snapshot()
                self.invoke("--apply", plan=plan, error="Dirty worktree")
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(file.read_text(), "keep this edit")
                if path == "scratch":
                    file.unlink()
        self.assertFalse(self.git("stash", "list"))
        self.assertFalse(self.git("for-each-ref", "refs/backup"))

    def test_refuse_default_detached_and_merge_history(self):
        a = self.commit("Add", "a")
        b = self.commit("Refine", "a")
        self.git("update-ref", "refs/remotes/origin/topic", b)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/topic")
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="default branch")
        self.git("switch", "--detach", "-q")
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="Detached HEAD")
        self.git("switch", "-qc", "work")
        self.git("switch", "-qc", "side")
        self.commit("Side work", "separate")
        self.git("switch", "-q", "work")
        self.git("merge", "--no-ff", "-qm", "Merge side", "side")
        before = self.snapshot()
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="Non-linear")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.git("for-each-ref", "refs/backup"))

    def test_preserve_author_attribution_and_review_trailers(self):
        a = self.commit("Add", "a")
        trailer = "Co-authored-by: Collaborator <co@example.invalid>"
        b = self.commit("Follow up\n\n" + trailer, "a")
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="trailer")
        self.git("config", "user.name", "Other")
        c = self.commit("Other correction", "a")
        self.invoke("--apply", plan=self.plan(fixup(a, c)), error="different authors")
        self.assertFalse(self.git("for-each-ref", "refs/backup"))
        result = self.invoke("--apply", plan=self.plan(squash("Tighten check\n\n" + trailer, a, b)))
        self.assertIn(trailer, self.git("show", "-s", "--format=%B", result["old_to_new"][a]))
        self.assertEqual(self.git("log", "-2", "--format=%an").splitlines(), ["Other", "Fixture"])

    def test_signed_commit_in_rewritten_suffix_blocks_even_when_not_folded(self):
        a = self.commit("Add", "a")
        b = self.commit("Refine", "a")
        self.commit("Signed milestone", "b")
        raw = self.git("cat-file", "commit", "HEAD")
        signed = raw.replace("\n\n", "\ngpgsig fake signature for fixture\n\n", 1)
        oid = self.git("hash-object", "-t", "commit", "-w", "--stdin", data=signed)
        self.git("update-ref", "HEAD", oid)
        plan = self.plan(fixup(a, b))
        self.assertTrue(self.invoke(plan=plan)["blockers"])
        self.invoke("--apply", plan=plan, error="signature")
        self.assertEqual(self.git("rev-parse", "HEAD"), oid)
        self.assertFalse(self.git("for-each-ref", "refs/backup"))

    def test_intervening_dependency_conflict_aborts_and_keeps_backup(self):
        a = self.commit("Add", "value", "v1\n")
        self.commit("Replace", "value", "v2\n")
        c = self.commit("Correct v2", "value", "v3\n")
        self.invoke("--apply", plan=self.plan(fixup(a, c)), error="Rebase aborted")
        self.assertEqual(self.git("symbolic-ref", "HEAD"), "refs/heads/topic")
        self.assertEqual(self.git("rev-parse", "HEAD"), c)
        self.assertEqual(self.git("for-each-ref", "--format=%(objectname)", "refs/backup"), c)
        self.assertFalse((self.repo / ".git/rebase-merge").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual((self.repo / "value").read_text(), "v3\n")

    def test_project_message_change_is_caught_before_branch_moves(self):
        a = self.commit("Add", "a")
        b = self.commit("Correct", "a")
        hook = self.repo / ".git/hooks/prepare-commit-msg"
        hook.write_text('#!/bin/sh\nprintf "\\nUnexpected addition\\n" >> "$1"\n')
        hook.chmod(0o755)
        error = self.invoke("--apply", plan=self.plan(fixup(a, b)), error="Rebase aborted")
        self.assertIn("Unexpected author or message", error)
        self.assertEqual(self.git("rev-parse", "HEAD"), b)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_previously_tracked_ignored_data_is_protected(self):
        a = self.commit("Initial", "settings")
        b = self.commit("Correct", "settings")
        file = self.repo / "settings"
        file.unlink()
        self.git("add", "-u")
        self.commit("Keep settings local", ".gitignore", "settings\nbuild/\n")
        plan = self.plan(fixup(a, b))
        file.write_text("keep private local data")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("ignored", self.invoke(plan=plan)["blockers"][0])
        self.invoke("--apply", plan=plan, error="ignored")
        self.assertEqual(file.read_text(), "keep private local data")
        self.assertFalse(self.git("for-each-ref", "refs/backup"))
        (self.repo / "build").mkdir()
        destination = self.repo / "build/settings"
        file.rename(destination)
        self.assertEqual(self.invoke("--apply", plan=plan)["status"], "applied")
        self.assertEqual(destination.read_text(), "keep private local data")

    def test_hidden_index_edits_cannot_be_discarded(self):
        a = self.commit("Initial", "tracked")
        b = self.commit("Refine", "tracked")
        self.git("update-index", "--assume-unchanged", "tracked")
        (self.repo / "tracked").write_text("preserve this")
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="hidden")
        self.assertEqual((self.repo / "tracked").read_text(), "preserve this")
        self.assertFalse(self.git("for-each-ref", "refs/backup"))

    def test_ambiguous_base_requires_qualified_ref_even_if_git_warnings_disabled(self):
        a = self.commit("Implementation", "a")
        self.git("tag", "main", a)
        self.git("config", "core.warnAmbiguousRefs", "false")
        self.invoke("--base", "main", error="ambiguous")
        report = self.invoke("--base", "refs/heads/main")
        self.assertEqual(report["fork"], self.base)
        self.assertEqual(report["plan"]["base"], "refs/heads/main")

    def test_multiple_squashes_with_relative_base_and_issue_prefixes(self):
        a = self.commit("Check", "a")
        b = self.commit("Check again", "a")
        c = self.commit("Improve", "a")
        d = self.commit("Price", "price")
        e = self.commit("Price iteration", "price")
        plan = self.invoke("--base", "HEAD~5")["plan"]
        self.assertEqual(plan["base"], self.base)
        message = "#12 입력 값 검증\n\n#123"
        plan["groups"] = [squash("Show price", d, e), squash(message, a, b, c)]
        result = self.invoke("--apply", plan=plan)
        self.assertEqual(result["count"], 2)
        self.assertEqual(self.git("show", "-s", "--format=%B", "HEAD^"), message)
        self.assertEqual(self.git("show", "-s", "--format=%B", "HEAD"), "Show price")

    def test_plan_does_not_follow_another_checkout_with_identical_refs(self):
        a = self.commit("Implementation", "a")
        b = self.commit("Correction", "a")
        plan = self.plan(fixup(a, b))
        self.repo = shutil.copytree(self.repo, self.root / "different")
        before = self.snapshot()
        self.invoke("--apply", plan=plan, error="Stale")
        self.assertEqual(before, self.snapshot())

    def test_silent_merge_changes_are_detected_even_when_git_reports_no_conflict(self):
        self.commit("Use built-in union driver", ".gitattributes", "value merge=union\n")
        a = self.commit("Initial", "value", "v1\n")
        self.commit("Revise", "value", "v2\n")
        c = self.commit("Correct", "value", "v3\n")
        error = self.invoke("--apply", plan=self.plan(fixup(a, c)), error="Final tree differs")
        self.assertIn("Rebase aborted", error)
        self.assertEqual(self.git("rev-parse", "HEAD"), c)
        self.assertEqual((self.repo / "value").read_text(), "v3\n")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_identical_final_tree_cannot_hide_a_wrong_intermediate_commit(self):
        self.git("config", "merge.take-next.driver", "cp %B %A")
        self.commit("Choose incoming value", ".gitattributes", "value merge=take-next\n")
        a = self.commit("Initial", "value", "v1\n")
        self.commit("Revise", "value", "v2\n")
        c = self.commit("Correct", "value", "v3\n")
        tip = self.commit("Final version", "value", "v4\n")
        error = self.invoke("--apply", plan=self.plan(fixup(a, c)), error="Intermediate tree differs")
        self.assertIn("Rebase aborted", error)
        self.assertEqual(self.git("rev-parse", "HEAD"), tip)
        self.assertEqual((self.repo / "value").read_text(), "v4\n")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_extra_changes_during_rebase_are_preserved_for_manual_recovery(self):
        a = self.commit("Initial", "value")
        b = self.commit("Correction", "value")
        hook = self.repo / ".git/hooks/post-commit"
        hook.write_text('#!/bin/sh\nprintf "keep extra data" >base\n')
        hook.chmod(0o755)
        self.invoke("--apply", plan=self.plan(fixup(a, b)), error="Rebase paused")
        self.assertEqual(self.git("rev-parse", "refs/heads/topic"), b)
        self.assertEqual(self.git("for-each-ref", "--format=%(objectname)", "refs/backup"), b)
        self.assertTrue((self.repo / ".git/rebase-merge").is_dir())
        self.assertEqual((self.repo / "base").read_text(), "keep extra data")
