import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("skills_sync", HERE.parent / "scripts" / "skills_sync.py")
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = ss.main([str(a) for a in argv])
    return rc, out.getvalue() + err.getvalue()


class SkillsSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.hosted = self.tmp / "hosted"
        self.target = self.tmp / "repo"
        self.target.mkdir()
        self._make("alpha", "Alpha skill.")
        self._make("beta", "Beta skill.")
        self._orig = ss.SKILLS_DIR
        ss.SKILLS_DIR = self.hosted
        self.addCleanup(setattr, ss, "SKILLS_DIR", self._orig)

    def _make(self, name, desc, body="body\n"):
        d = self.hosted / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n\n{body}")

    def test_real_repo_skills_validate(self):
        ss.SKILLS_DIR = self._orig
        rc, out = run("validate")
        self.assertEqual(rc, 0, out)

    def test_validate_catches_name_mismatch(self):
        (self.hosted / "gamma").mkdir()
        (self.hosted / "gamma" / "SKILL.md").write_text("---\nname: other\ndescription: x\n---\n")
        rc, out = run("validate")
        self.assertEqual(rc, 1)
        self.assertIn("must equal directory name", out)

    def test_install_vendors_links_and_locks(self):
        rc, _ = run("install", self.target)
        self.assertEqual(rc, 0)
        vend = self.target / ".agents/skills/alpha/SKILL.md"
        link = self.target / ".claude/skills/alpha"
        self.assertTrue(vend.is_file())
        self.assertTrue(link.is_symlink())
        self.assertEqual(str(link.readlink()), "../../.agents/skills/alpha")
        lock = json.loads((self.target / ".agents/skills/ai-common.lock.json").read_text())
        self.assertEqual(set(lock["skills"]), {"alpha", "beta"})
        self.assertEqual(run("check", self.target)[0], 0)

    def test_install_subset(self):
        run("install", self.target, "-s", "beta")
        self.assertFalse((self.target / ".agents/skills/alpha").exists())
        self.assertTrue((self.target / ".agents/skills/beta").exists())

    def test_stale_then_sync(self):
        run("install", self.target)
        self._make("alpha", "Alpha skill.", body="v2\n")
        rc, out = run("check", self.target)
        self.assertEqual(rc, 1)
        self.assertIn("STALE     alpha", out)
        rc, out = run("sync", self.target)
        self.assertEqual(rc, 0)
        self.assertIn("updated   alpha", out)
        self.assertIn("v2", (self.target / ".agents/skills/alpha/SKILL.md").read_text())
        self.assertEqual(run("check", self.target)[0], 0)

    def test_local_edits_are_protected(self):
        run("install", self.target)
        (self.target / ".agents/skills/alpha/SKILL.md").write_text("local edit")
        rc, out = run("check", self.target)
        self.assertIn("EDITED    alpha", out)
        rc, out = run("sync", self.target)
        self.assertEqual(rc, 1)
        self.assertEqual((self.target / ".agents/skills/alpha/SKILL.md").read_text(), "local edit")
        rc, _ = run("sync", self.target, "--force")
        self.assertEqual(rc, 0)
        self.assertNotEqual((self.target / ".agents/skills/alpha/SKILL.md").read_text(), "local edit")

    def test_unmanaged_skill_not_clobbered(self):
        own = self.target / ".agents/skills/alpha"
        own.mkdir(parents=True)
        (own / "SKILL.md").write_text("repo-owned")
        rc, out = run("install", self.target, "-s", "alpha")
        self.assertEqual(rc, 1)
        self.assertIn("not managed by ai-common", out)
        self.assertEqual((own / "SKILL.md").read_text(), "repo-owned")

    def test_remove(self):
        run("install", self.target)
        run("remove", self.target, "-s", "alpha")
        self.assertFalse((self.target / ".agents/skills/alpha").exists())
        self.assertFalse((self.target / ".claude/skills/alpha").is_symlink())
        self.assertEqual(run("check", self.target)[0], 0)

    def test_orphaned(self):
        run("install", self.target)
        shutil.rmtree(self.hosted / "beta")
        rc, out = run("check", self.target)
        self.assertEqual(rc, 1)
        self.assertIn("ORPHANED  beta", out)


if __name__ == "__main__":
    unittest.main()
