"""Read-only fingerprint checks on local, disposable fixtures."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/review-gate/scripts/fingerprint.py"


class ReviewFingerprintTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "fixture"
        self.root.mkdir()
        self.environment = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.file = self.root / "tracked.txt"
        self.file.write_text("original")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Tester", "-c", "user.email=fixture@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
            cwd=self.root, env=self.environment, capture_output=True, text=True, check=True,
        ).stdout.strip()

    def initialize(self):
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.git("branch", "baseline")

    def check_target(self, *args, code=0, env=None):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--root", str(self.root), *args],
            cwd=self.root.parent, env=env or self.environment, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertEqual(result.stdout, "")
            self.assertIn("INCONCLUSIVE", result.stderr)
        elif "--expect" not in args:
            self.assertRegex(result.stdout, r"^[a-f0-9]{64}\n$")
        else:
            self.assertEqual(result.stdout, "")
        self.assertNotIn("fixture-private-content", result.stderr + result.stdout)
        return result.stdout.strip()

    def test_current_includes_staged_unstaged_and_untracked_without_touching_index(self):
        self.initialize()
        self.file.write_text("staged one")
        self.git("add", "tracked.txt")
        self.file.write_text("unstaged")
        loose = self.root / "name\nwith a tab\t.txt"
        loose.write_text("fixture-private-content")
        index = self.root / ".git/index"
        before = index.read_bytes(), index.stat().st_mtime_ns
        identity = self.check_target("current")
        self.check_target("--expect", identity, "current")
        self.assertEqual((index.read_bytes(), index.stat().st_mtime_ns), before)
        for name, value in ((loose, "changed"), (self.file, "another")):
            previous = name.read_bytes()
            name.write_text(value)
            self.check_target("--expect", identity, "current", code=1)
            name.write_bytes(previous)
        self.file.write_text("staged two")
        self.git("add", "tracked.txt")
        self.file.write_text("unstaged")
        self.check_target("--expect", identity, "current", code=1)

    def test_current_rejects_an_alternate_index_instead_of_hashing_the_default(self):
        self.initialize()
        original = self.check_target("current")
        index = self.root / ".git/index"
        env = {**self.environment, "GIT_INDEX_FILE": str(index)}
        self.check_target("--expect", original, "current", env=env)
        alternate = self.root.parent / "alternate"
        alternate.write_bytes(index.read_bytes())
        env["GIT_INDEX_FILE"] = str(alternate)
        self.file.write_text("only staged in alternate index")
        subprocess.run(["git", "add", "tracked.txt"], cwd=self.root, env=env, check=True)
        self.file.write_text("original")
        self.check_target("--expect", original, "current", code=2, env=env)
        self.check_target("--expect", original, "current")

    @unittest.skipUnless(os.name == "posix", "needs POSIX directory permissions")
    def test_current_rejects_partial_untracked_inventory_without_printing_paths(self):
        self.initialize()
        original = self.check_target("current")
        private = self.root / "fixture-private-content"
        private.mkdir()
        (private / "file").touch()
        private.chmod(0)
        try:
            if os.access(private, os.R_OK):
                self.skipTest("test process can read the restricted directory")
            self.check_target("--expect", original, "current", code=2)
        finally:
            private.chmod(0o700)

    def test_ambiguous_ref_requires_an_explicit_selector(self):
        self.initialize()
        self.git("tag", "baseline")
        self.git("config", "core.warnAmbiguousRefs", "false")
        self.check_target("commit", "baseline", code=2)
        self.check_target("range", "baseline", code=2)
        self.check_target("range", "refs/heads/baseline")

    def test_intent_to_add_is_distinct_from_staging_an_empty_file(self):
        self.initialize()
        (self.root / "empty").touch()
        self.git("add", "-N", "empty")
        initial = self.check_target("current")
        self.git("add", "empty")
        self.check_target("--expect", initial, "current", code=1)

    def test_unborn_head_ignored_files_and_deletions(self):
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("output/\n")
        identity = self.check_target("current")
        (self.root / "output").mkdir()
        (self.root / "output/log").write_text("ignored")
        self.check_target("--expect", identity, "current")
        self.git("add", ".")
        self.check_target("--expect", identity, "current", code=1)
        staged = self.check_target("current")
        self.file.unlink()
        self.check_target("--expect", staged, "current", code=1)

    def test_mode_type_and_symlink_target_are_significant_without_following_links(self):
        self.initialize()
        loose = self.root / "entry"
        loose.write_text("original")
        one = self.check_target("current")
        loose.chmod(0o755)
        two = self.check_target("current")
        loose.unlink()
        loose.symlink_to("tracked.txt")
        three = self.check_target("current")
        loose.unlink()
        loose.symlink_to("different.txt")
        four = self.check_target("current")
        self.assertEqual(len({one, two, three, four}), 4)
        link = self.check_target("files", "entry")
        (self.root / "different.txt").write_text("fixture-private-content")
        self.check_target("--expect", link, "files", "entry")

    def test_git_ranges_and_commits_ignore_ambient_changes_and_resolve_moving_refs(self):
        self.initialize()
        first = self.git("rev-parse", "HEAD")
        self.file.write_text("committed")
        self.git("commit", "-qam", "next")
        tip = self.check_target("commit", "HEAD")
        root = self.check_target("commit", first)
        comparison = self.check_target("range", "baseline")
        self.file.write_text("local")
        (self.root / "loose").write_text("fixture-private-content")
        self.check_target("--expect", tip, "commit", "HEAD")
        self.check_target("--expect", comparison, "range", "baseline", "HEAD")
        self.git("branch", "-f", "baseline", "HEAD")
        self.check_target("--expect", comparison, "range", "baseline", code=1)
        self.git("commit", "-qam", "new head")
        self.check_target("--expect", tip, "commit", "HEAD", code=1)
        self.check_target("--expect", root, "commit", first)
        self.check_target("commit", "unknown-ref", code=2)

    def test_file_audit_stable_order_and_no_worktree_or_git_requirement(self):
        (self.root / "other").write_text("fixture-private-content")
        original = self.check_target("files", "tracked.txt", "other")
        self.check_target("--expect", original, "files", "other", "./tracked.txt")
        self.check_target("--expect", original, "files", "other", code=1)
        self.check_target("current", code=2)
        self.check_target("files", "absent", code=2)
        self.check_target("files", "../outside", code=2)
        (self.root / "alias").symlink_to(self.root, target_is_directory=True)
        self.check_target("files", "alias/other", code=2)

    def test_packet_checks_bytes_across_independent_paths_and_rejects_links(self):
        packet = self.root / "a"
        packet.write_text("screened structural marker")
        other = self.root / "b"
        other.write_bytes(packet.read_bytes())
        digest = self.check_target("packet", str(packet))
        self.assertEqual(digest, hashlib.sha256(packet.read_bytes()).hexdigest())
        self.check_target("--expect", digest, "packet", str(other))
        other.write_bytes(b"different")
        self.check_target("--expect", digest, "packet", str(other), code=1)
        other.unlink()
        other.symlink_to(packet)
        self.check_target("packet", str(other), code=2)
        self.check_target("--expect", "invalid", "packet", str(packet), code=2)

    def test_no_external_diff_clean_or_fsmonitor_helper_runs(self):
        self.initialize()
        marker = self.root / "helper-ran"
        hook = self.root / "helper"
        hook.write_text("#!/bin/sh\ntouch helper-ran\n")
        hook.chmod(0o755)
        self.git("config", "core.fsmonitor", str(hook))
        self.git("config", "diff.external", str(hook))
        self.git("config", "filter.fixture.clean", str(hook))
        (self.root / ".gitattributes").write_text("tracked.txt filter=fixture\n")
        self.file.write_text("new bytes")
        self.check_target("current")
        self.assertFalse(marker.exists())

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs POSIX special files")
    def test_special_entry_fails_closed_without_opening_it(self):
        os.mkfifo(self.root / "fifo")
        self.check_target("files", "fifo", code=2)


if __name__ == "__main__":
    unittest.main()
