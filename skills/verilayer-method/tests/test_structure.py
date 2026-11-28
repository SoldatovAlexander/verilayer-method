"""Tests package consistency only; do not interpret as policy enforcement."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_skill", ROOT / "scripts/check_skill.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

class SkillPackageTests(unittest.TestCase):
    def test_package_files_metadata_links(self):
        self.assertEqual([], mod.validate(ROOT))

    def test_missing_directory_fails(self):
        self.assertTrue(mod.validate(ROOT / "__does_not_exist__"))

    def test_method_status_and_research_boundary(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("v0.5", skill)
        self.assertIn("NOT ADOPTED", skill)
        self.assertIn("S01", skill)
        self.assertIn("S12", skill)
        self.assertIn("NOT_RUN", skill)

if __name__ == "__main__":
    unittest.main()
