import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import install_guardrails as ig  # noqa: E402


class MergeGateTest(unittest.TestCase):
    def install(self, files):
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(["git", "init", "-q", repo], check=True)
            workflows = os.path.join(repo, ".github", "workflows")
            os.makedirs(workflows)
            for name, text in files.items():
                with open(os.path.join(workflows, name), "w", encoding="utf-8") as f:
                    f.write(text)
            ig.install_for_repo(repo)
            with open(os.path.join(workflows, "bot-guard.yml"), encoding="utf-8") as f:
                return f.read()

    def test_waits_for_the_repos_ci_workflow(self):
        for name in ("ci.yml", "test.yml"):
            with self.subTest(name):
                out = self.install({name: "name: CI\n"})
                self.assertIn(f"CI_WORKFLOW: {name}\n", out)
                self.assertLess(out.index("Wait for CI to pass"), out.index("gh pr merge"))
                self.assertIn("--match-head-commit", out)
                self.assertNotIn("--squash || true", out)

    def test_replaces_a_guard_that_merges_without_ci(self):
        current = self.install({"ci.yml": "name: CI\n"})
        unsafe = current + "          gh pr merge 1 --squash || true\n"
        self.assertEqual(self.install({"ci.yml": "name: CI\n", "bot-guard.yml": unsafe}), current)

    def test_keeps_an_up_to_date_guard(self):
        current = self.install({"ci.yml": "name: CI\n"}) + "# local note\n"
        self.assertEqual(self.install({"ci.yml": "name: CI\n", "bot-guard.yml": current}), current)


if __name__ == "__main__":
    unittest.main()
