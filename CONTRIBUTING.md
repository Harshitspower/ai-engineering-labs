# Extending the engineering labs

## Add a project

1. Add a pure Python evaluator to `catalog/methods`. Its public entry point is `evaluate(case)`. Use synthetic examples and the Python standard library.
2. Append a unique slug and method to `catalog/projects.json`. Include the practical question, a limitation, expected JSON for at least two cases, and invalid inputs.
3. Review the implementation and expected answers together. Once merged, the hosted publisher picks the first unpublished brief on the next eligible run. A second run on the same India calendar date rechecks the released projects.
4. For changes to a released algorithm, edit the published project and its reference vectors together. The daily job also compares the documented example against the catalog.

## Improve a companion repository

Add a reviewed recipe named `catalog/changes/<repository>--<sequence>.json`. Use a distinct ID, the allowlisted source path, and exact before/after edits. Put regression coverage in `maintainer/contracts.py`. An edit that no longer matches its source fails before publication. Update the companion workflow's two pinned revisions to the reviewed hub commit.

## Verify a proposed patch

In a disposable clean checkout of a destination repository, install the dependencies used by the workflow. Run the planner from a separate checkout of this hub:

```sh
python /path/to/ai-engineering-labs/maintainer/work.py --repo retrieval-eval-lab --root . --out /tmp/proposal.patch
git diff --cached
```

The planner stages the proposed files in the disposable checkout. GitHub separates building and testing from publication. Production data, credentials, and paid model calls are unnecessary.
