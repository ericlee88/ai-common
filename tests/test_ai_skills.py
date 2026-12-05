import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("ai_skills", ROOT / "scripts" / "ai_skills.py")
ai = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ai)


def make_skill(root: Path, name: str, body: str = "body\n") -> None:
    d = root / "skills" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {name} skill.\n---\n\n{body}")


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                            GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = self.tmp / "home"
        (self.home / ".claude").mkdir(parents=True)   # Claude installed, Gemini not
        self.src = self.tmp / "src"
        make_skill(self.src, "alpha")
        make_skill(self.src, "beta")
        self.env = {"AI_SKILLS_HOME_DIR": str(self.home), "AI_COMMON_HOME": str(self.src)}
        old = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                                 for k, v in old.items()])

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = ai.main([str(a) for a in argv])
        return rc, out.getvalue() + err.getvalue()

    def hub(self, name=""):
        return self.home / ".agents/skills" / name

    def claude(self, name=""):
        return self.home / ".claude/skills" / name


class LinkTests(Base):
    def test_real_repo_skills_validate(self):
        os.environ["AI_COMMON_HOME"] = str(ROOT)
        rc, out = self.run_cli("validate")
        self.assertEqual(rc, 0, out)

    def test_install_all_links_hub_and_installed_tools_only(self):
        rc, out = self.run_cli("install", "--all")
        self.assertEqual(rc, 0, out)
        for n in ("alpha", "beta"):
            self.assertTrue((self.hub(n) / "SKILL.md").is_file())
            self.assertTrue((self.claude(n) / "SKILL.md").is_file())
            self.assertEqual(os.readlink(self.claude(n)), f"../../.agents/skills/{n}")
            self.assertFalse(os.path.isabs(os.readlink(self.hub(n))))
        self.assertFalse((self.home / ".gemini").exists())
        self.assertEqual(self.run_cli("status")[0], 0)

    def test_links_survive_symlinked_tool_dir(self):
        # dotfiles style: ~/.claude -> ~/dotfiles/claude
        shutil.rmtree(self.home / ".claude")
        (self.home / "dotfiles/claude").mkdir(parents=True)
        (self.home / ".claude").symlink_to("dotfiles/claude")
        self.run_cli("install", "--all")
        self.assertTrue((self.claude("alpha") / "SKILL.md").is_file())
        rc, out = self.run_cli("install", "--all")  # idempotent, no relink churn
        self.assertNotIn("linked    ", out)

    def test_hub_goes_through_checkout_indirection(self):
        os.environ.pop("AI_COMMON_HOME")
        (self.home / ".agents").mkdir()
        (self.home / ".agents/ai-common").symlink_to(self.src)
        self.run_cli("install", "--all")
        self.assertEqual(os.readlink(self.hub("alpha")), "../ai-common/skills/alpha")
        # re-pointing the checkout switches every tool at once, no relink needed
        other = self.tmp / "other"
        make_skill(other, "alpha", body="other-checkout\n")
        (self.home / ".agents/ai-common").unlink()
        (self.home / ".agents/ai-common").symlink_to(other)
        self.assertIn("other-checkout", (self.claude("alpha") / "SKILL.md").read_text())

    def test_antigravity_detected_when_installed(self):
        (self.home / ".gemini/config").mkdir(parents=True)
        self.run_cli("install", "--all")
        link = self.home / ".gemini/config/skills/alpha"
        self.assertEqual(os.readlink(link), "../../../.agents/skills/alpha")
        self.assertTrue((link / "SKILL.md").is_file())
        self.assertFalse((self.home / ".gemini/skills").exists())             # Gemini CLI dir absent
        self.assertFalse((self.home / ".gemini/antigravity-cli").exists())    # CLI not installed

    def test_explicit_targets(self):
        self.run_cli("install", "--all", "--target", "claude", "--target", "gemini", "--target", ".foo/skills")
        self.assertTrue((self.home / ".gemini/skills/alpha/SKILL.md").is_file())
        self.assertTrue((self.home / ".foo/skills/alpha/SKILL.md").is_file())

    def test_subset_add_remove(self):
        self.run_cli("install", "-s", "beta")
        self.assertFalse(self.hub("alpha").exists())
        self.run_cli("add", "-s", "alpha")
        self.assertTrue(self.claude("alpha").exists())
        self.run_cli("remove", "-s", "beta")
        self.assertFalse(self.hub("beta").is_symlink())
        self.assertFalse(self.claude("beta").is_symlink())

    def test_all_picks_up_new_and_prunes_deleted_skills(self):
        self.run_cli("install", "--all")
        make_skill(self.src, "gamma")
        shutil.rmtree(self.src / "skills/beta")
        self.run_cli("update")
        self.assertTrue((self.claude("gamma") / "SKILL.md").is_file())
        self.assertFalse(self.hub("beta").is_symlink())
        self.assertFalse(self.claude("beta").is_symlink())

    def test_content_edits_visible_without_relink(self):
        self.run_cli("install", "--all")
        make_skill(self.src, "alpha", body="v2\n")
        self.assertIn("v2", (self.claude("alpha") / "SKILL.md").read_text())

    def test_foreign_entries_untouched(self):
        self.claude().mkdir(parents=True)
        (self.claude("alpha")).mkdir()                       # user's own skill dir
        (self.claude("mine")).symlink_to(self.tmp)           # user's own link
        rc, out = self.run_cli("install", "--all")
        self.assertEqual(rc, 1)
        self.assertIn("leaving it alone", out)
        self.assertFalse(self.claude("alpha").is_symlink())
        self.assertTrue(self.claude("mine").is_symlink())
        self.run_cli("uninstall")
        self.assertTrue(self.claude("mine").is_symlink())
        self.assertTrue(self.claude("alpha").is_dir())

    def test_invalid_skill_not_linked(self):
        (self.src / "skills/bad").mkdir()
        (self.src / "skills/bad/SKILL.md").write_text("---\nname: wrong\ndescription: x\n---\n")
        self.run_cli("install", "--all")
        self.assertFalse(self.hub("bad").exists())


class HookTests(Base):
    def test_claude_hook_merges_and_removes_cleanly(self):
        settings = self.home / ".claude/settings.json"
        existing = {"model": "x", "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo hi"}]}]}}
        settings.write_text(json.dumps(existing))
        ai.set_claude_hook(True)
        ai.set_claude_hook(True)  # idempotent
        data = json.loads(settings.read_text())
        cmds = [h["command"] for g in data["hooks"]["SessionStart"] for h in g["hooks"]]
        self.assertEqual(len(cmds), 2)
        self.assertIn("echo hi", cmds)
        self.assertTrue(any("ai-skills" in c and "update" in c for c in cmds))
        ai.set_claude_hook(False)
        self.assertEqual(json.loads(settings.read_text()), existing)


class UpdateTests(Base):
    def setUp(self):
        super().setUp()
        self.origin = self.tmp / "origin"
        shutil.copytree(self.src, self.origin)
        git(self.origin, "init", "-q", "-b", "main")
        git(self.origin, "add", "-A")
        git(self.origin, "commit", "-qm", "init")
        self.clone = self.tmp / "clone"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.clone)], check=True)
        os.environ["AI_COMMON_HOME"] = str(self.clone)

    def test_update_pulls_and_links_new_skill(self):
        self.run_cli("install", "--all")
        make_skill(self.origin, "gamma")
        git(self.origin, "add", "-A")
        git(self.origin, "commit", "-qm", "gamma")
        rc, out = self.run_cli("update")
        self.assertEqual(rc, 0, out)
        self.assertIn("updated   ai-common", out)
        self.assertTrue((self.claude("gamma") / "SKILL.md").is_file())

    def test_max_age_throttles(self):
        self.run_cli("install", "--all")
        self.run_cli("update")
        make_skill(self.origin, "gamma")
        git(self.origin, "add", "-A")
        git(self.origin, "commit", "-qm", "gamma")
        self.run_cli("update", "--max-age", "3600")
        self.assertFalse(self.claude("gamma").exists())

    def test_offline_keeps_current_skills(self):
        self.run_cli("install", "--all")
        shutil.rmtree(self.origin)
        rc, out = self.run_cli("update")
        self.assertIn("git pull failed", out)
        self.assertTrue((self.claude("alpha") / "SKILL.md").is_file())


class BootstrapTests(Base):
    def test_install_sh_with_source(self):
        env = dict(os.environ, HOME=str(self.home), AI_SKILLS_NO_AUTOUPDATE="1")
        env.pop("AI_SKILLS_HOME_DIR")
        env.pop("AI_COMMON_HOME")
        shutil.copytree(ROOT / "bin", self.src / "bin")
        shutil.copytree(ROOT / "scripts", self.src / "scripts")
        r = subprocess.run(["sh", str(ROOT / "install.sh"), "--source", str(self.src)],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.home / ".agents/ai-common").is_symlink())
        self.assertTrue((self.claude("alpha") / "SKILL.md").is_file())
        self.assertTrue((self.home / ".local/bin/ai-skills").is_symlink())


if __name__ == "__main__":
    unittest.main()
