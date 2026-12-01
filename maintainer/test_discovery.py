import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock

from discovery import Unsupported, action_project, discover, response_project
from labs import generate

SCHEMA = {"type": "array", "items": {"type": "object", "properties": {
    "label": {"type": "string"}, "score": {"type": "number"}, "position": {"$ref": "#/$defs/position"}},
    "required": ["label", "position"]}, "$defs": {"position": {"type": "object", "properties": {
        "index": {"type": "integer"}}, "required": ["index"]}}}
ACTION = {"path": {"required": True}, "retain": {}, "log": {"required": True, "default": "false"}}
ORIGIN = "https://github.com/example/example/blob/000/example.json"


class DiscoveryTests(unittest.TestCase):
    def test_queue_restart_and_two_autonomous_releases(self):
        root_dir = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(root_dir / "catalog", root / "catalog")
            state = {}
            feeds = {"response_contract": (lambda _: [("example", ORIGIN, SCHEMA)], response_project),
                     "action_inputs": (lambda _: [("prepare", ORIGIN, ACTION)], action_project)}
            picker = Mock(side_effect=lambda excluded, prior: discover(excluded, prior, feeds))
            seeds = json.loads((root / "catalog/projects.json").read_text(encoding="utf-8"))
            for n, spec in enumerate(seeds, 1):
                generate(root, state, f"2031-01-{n:02}", autonomous=picker)
                self.assertTrue((root / "projects" / spec["slug"]).is_dir())
            picker.assert_not_called()
            generate(root, state, "2031-02-01", lambda _: None, picker)
            generate(root, state, "2031-02-01", lambda _: None, picker)
            self.assertEqual(picker.call_count, 1)
            # Persisted source and vectors must survive loss of the live feed on a later run.
            generate(root, dict(state), "2031-02-02", autonomous=picker)
            index = (root / "projects/README.md").read_text(encoding="utf-8")
            self.assertIn("prepare-input-preflight", index)
            self.assertIn("example-response-check", index)
            self.assertIn("latency-budget", index)
            old = response_project("other-name", ORIGIN, SCHEMA)
            self.assertIsNone(discover(set(), [old], {"response_contract": feeds["response_contract"]}))

    def test_unsupported_contracts(self):
        for bad in ({"$ref": "https://example.invalid/a"}, {"type": "string", "pattern": "a"},
                    {"type": "object", "properties": {"a/b": {"type": "string"}}},
                    {"$defs": {"x": {"$ref": "#/$defs/x"}}, "$ref": "#/$defs/x"}):
            with self.subTest(bad=bad), self.assertRaises(Unsupported):
                response_project("example", ORIGIN, bad)

    def test_feed_outage_falls_back_and_total_outage_is_visible(self):
        def down(_):
            raise TimeoutError("simulated source outage")

        feeds = {"response_contract": (down, response_project), "action_inputs": (lambda _: [("ci", ORIGIN, ACTION)], action_project)}
        self.assertEqual(discover(set(), [], feeds)["slug"], "ci-input-preflight")
        with self.assertRaises(RuntimeError):
            discover(set(), [], {"response_contract": (down, response_project)})

    def test_failed_candidate_does_not_block_the_next_project(self):
        def build(name, url, raw):
            spec = action_project(name, url, raw)
            if name == "broken":
                spec["cases"][0]["output"] = {}
            return spec

        feed = lambda _: [("broken", ORIGIN, ACTION), ("working", ORIGIN, ACTION)]
        self.assertEqual(discover(set(), [], {"action_inputs": (feed, build)})["slug"], "working-input-preflight")

    def test_published_structural_checker_respects_json_number_semantics(self):
        from importlib.util import module_from_spec, spec_from_file_location
        loader = spec_from_file_location("generated", Path(__file__).resolve().parents[1] / "catalog/methods/response_contract.py")
        module = module_from_spec(loader)
        loader.loader.exec_module(module)
        module.CONTRACT = {"type": "integer"}
        for value, valid in [(1, True), (2.0, True), (True, False), (2.25, False), ("2", False)]:
            self.assertEqual(module.evaluate({"response": value})["valid_shape"], valid)
