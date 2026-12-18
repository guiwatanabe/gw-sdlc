import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GW = str(Path(__file__).resolve().parent.parent / "bin" / "gw")


class GateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.make_repo("app", "test ! -e broken")
        self.home = self.root / "gw-home"

    def make_repo(self, name, check=None):
        repo = self.root / name
        repo.mkdir()
        self.git(repo, "init", "-q")
        if check:
            self.git(repo, "config", "gw.check", check)
        (repo / "a.txt").write_text("one\n")
        return repo

    def git(self, repo, *args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True)

    def gw(self, *args, cwd=None):
        env = {**os.environ, "GW_HOME": str(self.home)}
        return subprocess.run(
            [GW, *args], cwd=cwd or self.repo, env=env, capture_output=True, text=True
        )

    def commit(self, repo, message="feat: x"):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-m", message)

    def start(self, branch="feat/dev-1-thing", *args):
        """Start a task and return its worktree and task file."""
        result = self.gw("start", branch, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        task = branch.split("/")[1]
        return self.home / "worktrees/app" / task, self.home / "tasks" / f"{task}.md"

    def assertFails(self, result, reason):
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)

    def check(self, repo=None, *args):
        return subprocess.run(
            [GW, "check", *args], cwd=repo or self.repo, capture_output=True, text=True
        )

    def hook(self, command, cwd=None, event_name="PreToolUse"):
        event = {"hook_event_name": event_name, "cwd": str(cwd or self.repo), "tool_input": {"command": command}}
        result = subprocess.run([GW, "hook"], input=json.dumps(event), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}

    def assertDenied(self, command, cwd=None, reason="no passing check"):
        output = self.hook(command, cwd)
        self.assertEqual(output.get("permissionDecision"), "deny", command)
        self.assertIn(reason, output["permissionDecisionReason"])

    def assertAllowed(self, command, cwd=None):
        self.assertEqual(self.hook(command, cwd), {}, command)

    def test_commit_needs_a_pass_for_the_current_code(self):
        self.assertDenied("git commit -m 'feat: x'")
        self.assertEqual(self.check().returncode, 0)
        self.assertAllowed("git add -A && git commit -m 'feat: x'")
        (self.repo / "a.txt").write_text("two\n")
        self.assertDenied("git commit -m 'feat: x'")

    def test_staging_and_committing_keep_the_pass(self):
        self.check()
        self.git(self.repo, "add", "-A")
        self.assertAllowed("git commit -m 'feat: x'")
        self.git(self.repo, "commit", "-m", "x")
        self.assertAllowed("git commit --amend -m 'fix: y'")
        self.assertIn("already passed", self.check().stdout)

    def test_new_untracked_file_invalidates_the_pass(self):
        self.check()
        (self.repo / "new.txt").write_text("x")
        self.assertDenied("git commit -m 'feat: x'")

    def test_changing_the_check_invalidates_the_pass(self):
        self.check()
        self.git(self.repo, "config", "gw.check", "true && true")
        self.assertDenied("git commit -m 'feat: x'")

    def test_failed_check_records_nothing(self):
        (self.repo / "broken").touch()
        self.assertFails(self.check(), "fix only what your change broke")
        self.assertDenied("git commit -m 'feat: x'")

    def test_check_that_edits_files_must_run_again(self):
        self.git(self.repo, "config", "gw.check", "echo formatted > a.txt")
        self.assertIn("files changed", self.check().stderr)
        self.assertDenied("git commit -m 'feat: x'")
        self.assertEqual(self.check().returncode, 0)
        self.assertAllowed("git commit -m 'feat: x'")

    def test_fingerprint_leaves_the_repo_untouched(self):
        self.check()
        objects = [p for p in (self.repo / ".git/objects").rglob("*") if p.is_file()]
        self.assertEqual(objects, [])
        self.assertFalse((self.repo / ".git/index").exists())

    def test_worktrees_have_separate_passes(self):
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-m", "x")
        self.git(self.repo, "worktree", "add", "-q", "../wt")
        self.check()
        self.assertAllowed("git commit -m 'feat: x'")
        self.assertDenied("git commit -m 'feat: x'", cwd=self.root / "wt")

    def test_finds_the_repo_a_commit_targets(self):
        other = self.make_repo("my other", "true")
        self.check(other)
        for command in (
            "cd app && git commit -m 'feat: x'",
            "cd app # comment\ngit commit -m 'feat: x'",
            "git -C app commit -m 'feat: x'",
            "git -c user.name=x -C app commit -m 'feat: x'",
            f"cd '{other}' && git commit -m 'feat: x' && cd ../app && git commit -m 'feat: x'",
            "cd app && GIT_EDITOR=true rtk git commit -m 'feat: x'",
            "cd app && git add -A && \\\n  git commit -m \"$(cat <<'EOF'\nit's a \"fix\"\nEOF\n)\"",
            "cd app && git commit -F - <<'EOF'\ndon't break\nEOF",
            "if true; then git -C app commit -m 'feat: x'; fi",
        ):
            with self.subTest(command):
                self.assertDenied(command, cwd=self.root)
        self.assertAllowed(f"cd '{other}' && git commit -m 'feat: x'", cwd=self.root)

    def test_unknown_target_is_denied(self):
        for command in ("cd $SOMEWHERE_UNSET && git commit -m 'feat: x'", "git commit -m 'oops"):
            with self.subTest(command):
                self.assertDenied(command, reason="can't tell which repo")

    def test_ignores_commands_that_do_not_commit(self):
        for command in (
            "git log --grep commit",
            "echo 'git commit'",
            "grep -r 'git commit' .",
            "cat > notes.md <<EOF\ngit commit -m 'feat: x'\nEOF",
            "git show HEAD # commit",
        ):
            with self.subTest(command):
                self.assertAllowed(command)

    def test_accepts_standard_messages(self):
        self.check()
        for args in (
            "-m 'feat: add x'",
            "-am 'fix(api)!: drop y'",
            "-m'ops(db): rotate keys'",
            "--message='docs: explain `make`'",
            "--author 'A <a@example.com>' -m 'chore: x' -- a.txt",
            f"-m 'feat: {'x' * 66}'",
            "--amend --no-edit",
        ):
            with self.subTest(args):
                self.assertAllowed(f"git commit {args}")

    def test_rejects_other_messages(self):
        self.check()
        for args in (
            "",
            "-m 'add x'",
            "-m 'feature: add x'",
            "-m 'feat:add x'",
            f"-m 'feat: {'x' * 67}'",
            "-m 'feat: x' -m 'body'",
            "-m 'feat: x\n\nCo-Authored-By: Claude <noreply@anthropic.com>'",
            "-m \"$(cat <<'EOF'\nfeat: x\nEOF\n)\"",
            "-F message.txt",
            "-s -m 'feat: x'",
            "--trailer 'Co-Authored-By: Claude' -m 'feat: x'",
        ):
            with self.subTest(args):
                self.assertDenied(f"git commit {args}", reason="breaks the standard")

    def test_flags_changes_left_out_of_a_commit(self):
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-m", "feat: x")
        command = "cd app && git commit -m 'feat: x'"
        self.assertEqual(self.hook(command, self.root, "PostToolUse"), {})
        (self.repo / "later.txt").write_text("x")
        for cwd in (self.root, self.repo):
            with self.subTest(cwd):
                output = self.hook(command, cwd, "PostToolUse")
                self.assertIn("later.txt", output["additionalContext"])

    def test_make_validate_is_the_default(self):
        repo = self.make_repo("made")
        (repo / "Makefile").write_text("validate:\n\t@false\n")
        self.assertDenied("git commit -m 'feat: x'", cwd=repo)
        self.assertIn("make validate", self.check(repo).stdout)

    def test_repo_without_a_check_is_allowed_but_flagged(self):
        output = self.hook("git commit -m 'feat: x'", cwd=self.make_repo("bare"))
        self.assertNotIn("permissionDecision", output)
        self.assertIn("not verified", output["additionalContext"])

    def test_start_creates_worktree_setup_and_task_file(self):
        (self.repo / ".gitignore").write_text(".env\n")
        (self.repo / ".env").write_text("A=1")
        self.commit(self.repo)
        self.git(self.repo, "config", "gw.setup", 'cp "$GW_REPO/.env" .')
        worktree, task_file = self.start("feat/dev-1-thing", "--issue", "DEV-1")
        self.assertEqual((worktree / ".env").read_text(), "A=1")
        self.assertIn("Issue: DEV-1", task_file.read_text())
        self.assertIn("dev-1-thing  [planning]", self.gw("tasks").stdout)
        self.assertFails(self.gw("start", "fix/dev-1-thing"), "already exists")

    def test_start_prefers_a_fresh_origin_dev(self):
        self.commit(self.repo)
        self.git(self.repo, "branch", "dev")
        self.git(self.root, "clone", "-q", "app", "clone")
        self.git(self.repo, "checkout", "-q", "dev")
        (self.repo / "newer.txt").write_text("x")
        self.commit(self.repo)
        result = self.gw("start", "feat/a", cwd=self.root / "clone")
        self.assertIn("from origin/dev", result.stdout)
        self.assertTrue((self.home / "worktrees/clone/a/newer.txt").exists())

    def test_start_from_a_worktree_uses_the_main_repo(self):
        self.commit(self.repo)
        worktree, _ = self.start()
        self.assertEqual(self.gw("start", "fix/other", cwd=worktree).returncode, 0)
        self.assertTrue((self.home / "worktrees/app/other").exists())

    def test_start_reports_failures(self):
        self.assertFails(self.gw("start", "Feature/X"), "type/slug")
        self.assertFails(self.gw("start", "feat/../x"), "type/slug")
        self.commit(self.repo)
        self.git(self.repo, "config", "gw.setup", "echo boom; false")
        result = self.gw("start", "feat/a")
        self.assertFails(result, "setup FAILED")
        self.assertIn("boom", result.stdout)

    def test_issue_runs_the_configured_command_safely(self):
        self.git(self.repo, "config", "gw.issue", "echo issue {id}")
        self.assertEqual(self.gw("issue", "DEV-1; echo pwned").stdout, "issue DEV-1; echo pwned\n")
        self.git(self.repo, "config", "gw.issue", "echo")
        self.assertFails(self.gw("issue", "DEV-1"), "no issue command")

    def test_finish_refuses_unfinished_work(self):
        self.commit(self.repo)
        worktree, task_file = self.start()
        (worktree / "b.txt").write_text("x")
        self.assertFails(self.gw("finish", "dev-1-thing"), "uncommitted changes")
        self.commit(worktree)
        self.assertFails(self.gw("finish", "dev-1-thing"), "has work that isn't in")
        self.assertTrue(worktree.exists() and task_file.exists())
        self.assertFails(self.gw("finish", "*"), "no open task")

    def test_finish_cleans_up_merged_and_squashed_work(self):
        self.commit(self.repo)
        for number, merge in enumerate((["--no-ff"], ["--squash"])):
            with self.subTest(merge):
                branch = f"feat/t{number}"
                worktree, task_file = self.start(branch)
                (worktree / f"{number}.txt").write_text("x")
                self.commit(worktree)
                self.git(self.repo, "merge", *merge, branch)
                if merge == ["--squash"]:
                    self.git(self.repo, "commit", "-m", "feat: squashed")
                result = self.gw("finish", f"t{number}")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(worktree.exists() or task_file.exists())
                self.assertTrue((self.home / "tasks/done" / task_file.name).exists())

    def test_task_across_repos(self):
        self.commit(self.repo)
        api = self.make_repo("api")
        self.commit(api)
        _, task_file = self.start()
        self.git(api, "config", "gw.setup", "touch ready")
        self.assertEqual(self.gw("add", "dev-1-thing", cwd=api).returncode, 0)
        worktree = self.home / "worktrees/api/dev-1-thing"
        self.assertTrue((worktree / "ready").exists())
        repos = task_file.read_text().split("## Repos")[1].split("## Goal")[0]
        self.assertEqual(repos.count("branch `feat/dev-1-thing`"), 2)
        self.assertFails(self.gw("add", "dev-1-thing", cwd=api), "already exists")
        self.assertFails(self.gw("add", "nope", cwd=api), "no open task")

        self.commit(worktree)
        self.assertFails(self.gw("finish", "dev-1-thing"), "has work that isn't in")
        self.assertTrue((self.home / "worktrees/app/dev-1-thing").exists())
        self.git(api, "merge", "feat/dev-1-thing")
        self.assertEqual(self.gw("finish", "dev-1-thing").returncode, 0)
        self.assertEqual(list((self.home / "worktrees").glob("*/*")), [])

    def clone_with_branch(self):
        """A clone of `app` on feat/x, one commit ahead of origin/dev."""
        self.commit(self.repo)
        self.git(self.repo, "branch", "dev")
        self.git(self.root, "clone", "-q", "app", "clone")
        clone = self.root / "clone"
        self.git(clone, "checkout", "-q", "-b", "feat/x", "origin/dev")
        (clone / "b.txt").write_text("new_field\n")
        self.commit(clone, "feat: add b")
        return clone

    def fake_gh(self, pr):
        (self.root / "bin").mkdir()
        gh = self.root / "bin/gh"
        gh.write_text(f"#!/bin/sh\ncat <<'EOF'\n{json.dumps(pr)}\nEOF\n")
        gh.chmod(0o755)
        path = os.environ["PATH"]
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        os.environ["PATH"] = f"{gh.parent}:{path}"

    def test_change_describes_a_branch(self):
        self.fake_gh([])
        clone = self.clone_with_branch()
        (clone / "wip.txt").write_text("x")
        output = self.gw("change", cwd=clone).stdout
        for expected in ("compared with origin/dev", "feat: add b", "b.txt", "note: not pushed", "uncommitted"):
            self.assertIn(expected, output)
        self.assertNotIn("wip.txt", output)

    def test_change_describes_a_pr_without_checking_it_out(self):
        clone = self.clone_with_branch()
        rev = lambda ref: subprocess.run(
            ["git", "rev-parse", ref], cwd=clone, capture_output=True, text=True
        ).stdout.strip()
        self.git(clone, "push", "-q", "origin", "feat/x:refs/pull/7/head")
        self.fake_gh({
            "number": 7, "title": "Add b", "url": "https://github.com/o/app/pull/7", "state": "OPEN",
            "isDraft": False, "author": {"login": "ana"}, "body": "Why", "baseRefName": "dev",
            "baseRefOid": rev("origin/dev"), "headRefName": "feat/x", "headRefOid": rev("feat/x"),
            "closingIssuesReferences": [], "statusCheckRollup": [{"name": "test", "conclusion": "FAILURE"}],
        })
        self.git(clone, "checkout", "-q", "--detach", "origin/dev")
        output = self.gw("change", "7", cwd=clone).stdout
        for expected in ("PR #7 Add b", "by ana, into dev", "ci: test: failure", "Why", "b.txt"):
            self.assertIn(expected, output)
        self.assertFalse((clone / "b.txt").exists())
        link = "https://github.com/other/repo/pull/7"
        self.assertFails(self.gw("change", link, cwd=clone), "belongs to other/repo")

    def test_uses_searches_the_latest_remote_code(self):
        clone = self.clone_with_branch()
        self.git(self.repo, "checkout", "-q", "dev")
        (self.repo / "reader.txt").write_text("reads new_field\n")
        self.commit(self.repo)
        output = self.gw("uses", "new_(field|name)", str(clone), str(self.root)).stdout
        self.assertIn("origin/dev:reader.txt:1:reads new_field", output)
        self.assertIn("1 matches", output)
        self.assertIn("not a git repo", output)


if __name__ == "__main__":
    unittest.main()
