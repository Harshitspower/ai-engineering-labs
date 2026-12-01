from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

from briefs import spec_from_issue
from labs import generate
from test_briefs import sample


class ReleaseCadenceTests(unittest.TestCase):
    def test_queue_repeat_and_issue_release(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(Path(__file__).resolve().parents[1] / "catalog", root / "catalog")
            specs = json.loads((root / "catalog/projects.json").read_text(encoding="utf-8"))
            published = []
            state = {}

            def discover(existing):
                brief = spec_from_issue(sample())
                return brief if brief["slug"] not in existing else None

            for i, spec in enumerate(specs, 1):
                published.append(spec["slug"])
                day = f"2030-01-{i:02}"
                generate(root, state, day, discover)
                generate(root, state, day, discover)
                self.assertEqual(sorted(published), sorted(p.name for p in (root / "projects").iterdir() if p.is_dir()))
            generate(root, state, "2030-01-20", discover)
            lab = root / "projects/billed-tokens"
            self.assertEqual(json.loads(subprocess.check_output(
                [sys.executable, "app.py", "example.json"], cwd=lab)), {"result": 5})
            generate(root, state, "2030-01-21", lambda excluded: None)
            self.assertIn("Billed Tokens", (root / "projects/README.md").read_text(encoding="utf-8"))
