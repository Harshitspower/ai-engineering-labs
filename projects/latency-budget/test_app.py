import json
from pathlib import Path
import unittest

from app import evaluate

VECTORS = json.loads(Path(__file__).with_name("vectors.json").read_text(encoding="utf-8"))


class ContractTests(unittest.TestCase):
    def test_expected_results(self):
        for case in VECTORS["cases"]:
            with self.subTest(case=case["input"]):
                self.assertEqual(evaluate(case["input"]), case["output"])

    def test_rejected_inputs(self):
        for case in VECTORS["invalid"]:
            with self.subTest(case=case), self.assertRaises((ValueError, KeyError, TypeError)):
                evaluate(case)
