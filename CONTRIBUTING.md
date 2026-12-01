# Extending the engineering labs

## Add a project

Automatic client discovery runs after the catalog is complete. The planner in `maintainer/client_projects.py` selects documented workflow requests, table transformations inferred by `community_plans.py`, and regression models fitted by `engineering_data.py`. Each published project stores its sources and frozen plan or model in `projects/<slug>/source.json`. Reverification uses the published records and tests actual file exports. The original interface checker preview is available with `python maintainer/preview.py --interfaces`.

To reproduce the discovery preview in a checkout, install `maintainer/requirements.txt` and run `python maintainer/preview.py`. The preview builds tools in a temporary directory. To add a hand-designed catalog project, follow the steps below.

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
