import unittest

from briefs import OWNER_ID, spec_from_issue


def sample(expected="[5, 7, 10]"):
    import json
    values = [[2, 3], [3, 4], [1, 4, 5]]
    cases = [{"values": v, "expected": n} for v, n in zip(values, json.loads(expected), strict=True)]
    body = "```json\n" + json.dumps({"field": "tokens", "cases": cases}) + "\n```"
    return {"title": "Lab brief: billed-tokens", "body": body, "user": {"id": OWNER_ID}, "number": 1}


class BriefTests(unittest.TestCase):
    def test_expected_operation(self):
        self.assertEqual(spec_from_issue(sample())["operation"], "sum")
        self.assertEqual(spec_from_issue(sample("[3,4,5]"))["operation"], "max")
        self.assertEqual(spec_from_issue(sample("[2,2,3]"))["operation"], "count")
        self.assertEqual(spec_from_issue(sample("[2,3,1]"))["operation"], "min")

    def test_rejects_unmatched_and_ambiguous_cases(self):
        for issue in (sample("[9, 9, 9]"), sample()):
            if issue["body"] == sample()["body"]:
                issue["body"] = issue["body"].replace("[2, 3]", "[5]").replace("[3, 4]", "[7]").replace("[1, 4, 5]", "[10]")
            with self.assertRaises(ValueError):
                spec_from_issue(issue)

    def test_only_owner_issues(self):
        self.assertIsNone(spec_from_issue(dict(sample(), user={"id": 0})))
        self.assertIsNone(spec_from_issue(dict(sample(), pull_request={})))
