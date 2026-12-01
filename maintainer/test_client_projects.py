import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from client_projects import find_client_project, issue_project, matches_examples, qualifies
from community_plans import infer, oracle
from engineering_data import train
from labs import generate


class ClientProjectTests(unittest.TestCase):
    def test_issue_specificity_and_golden_outputs(self):
        self.assertFalse(qualifies("export", "Dataset export failure for images", "convert to CSV"))
        self.assertFalse(qualifies("retrieval", "Server downtime", "reciprocal rank fusion"))
        self.assertFalse(qualifies("training", "New training API", ""))
        for family in ("export", "training", "retrieval"):
            with self.subTest(family=family):
                self.assertIsNone(issue_project(family, []))
                self.assertTrue(matches_examples(issue_project(family, ["https://github.com/example/repo/issues/1"])))

    def test_distinguishes_new_and_ambiguous_programs(self):
        rows = [{"label": group, "score": value} for group, value in [("a", "4"), ("a", "8"), ("b", "2"), ("b", "4"), ("b", "6")]]
        result = [{"label": "a", "score": "6"}, {"label": "b", "score": "4"}]
        plan = infer(rows, result, "average of score")
        self.assertEqual(plan["measures"][0]["op"], "mean")
        self.assertEqual(oracle(rows[::-1], plan), [{"label": "a", "score": 6}, {"label": "b", "score": 4}])
        for r in rows:
            r["score"] = "1"
        tied = [{"label": "a", "score": "1"}, {"label": "b", "score": "1"}]
        self.assertIsNone(infer(rows, tied, "group summary"))

    def test_fixed_holdout_and_no_duplicate_leakage(self):
        lines = ["x,x2,y"] + [f"{i},{i % 3},{(i % 3) * 100}" for i in range(240)]
        data = ("\n".join(lines) + "\n").encode()
        model, bench, _ = train(data, ["x", "x2"], "y")
        self.assertEqual(bench["test_rows"], 48)
        self.assertLess(bench["model_mae"], .85 * bench["baseline_mae"])
        self.assertNotIn("y", model["features"])
        repeated = "\n".join(["x,y"] + [f"{i % 20},{i % 2}" for i in range(240)]).encode()
        self.assertIsNone(train(repeated, ["x"], "y"))
        flat = "\n".join(["x,y"] + [f"{i},100" for i in range(240)]).encode()
        self.assertIsNone(train(flat, ["x"], "y"))

    def test_release_is_self_contained_and_replay_preserves_files(self):
        root_dir = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(root_dir / "catalog", root / "catalog")
            (root / "catalog/projects.json").write_text("[]", encoding="utf-8")
            state = {}
            with patch("client_projects.evidence", return_value=["https://github.com/example/repo/issues/1"]):
                generate(root, state, "2030-01-01", autonomous=find_client_project)
            path = root / "projects/hybrid-search-rank-fusion"
            self.assertTrue((path / "source.json").is_file())
            initial = {f.name: f.read_bytes() for f in path.iterdir() if f.is_file()}
            generate(root, state, "2030-01-01", autonomous=lambda *_: self.fail("release slot consumed"))
            self.assertEqual(initial, {f.name: f.read_bytes() for f in path.iterdir() if f.is_file()})
            # A duplicate issue in a second repository must not create a cloned project.
            self.assertIsNone(find_client_project({path.name}, [json.loads((path / "source.json").read_text(encoding="utf-8"))], ["retrieval"]))
