# AI Engineering Labs

Offline tools for teams working with retrieval results, training datasets, evaluation records and batch predictions. Each client tool reads files, produces an export and includes a worked example and runnable tests.

[Browse published projects](projects/) · [See the latest publisher run](https://github.com/Harshitspower/ai-engineering-labs/actions/workflows/grow.yml) · [Visit Harshit's engineering portfolio](https://github.com/Harshitspower)

## What the tools measure

| Project brief | Question it answers |
| --- | --- |
| Citation coverage | Which claims cite an identifier present in the supplied sources? |
| Latency budget | What do median and tail latency look like, and how many requests miss the budget? |
| Field agreement | Which extracted fields match the reference, and which are missing, unexpected, or wrong? |

The publisher releases up to one tested project per India calendar day. After the three starter projects, it looks for documented needs, tries candidate implementations and verifies their outputs. Each tool records the public evidence behind it.

## How maintenance works

| Where ideas come from | What the publisher builds | Publication test |
| --- | --- | --- |
| Public requests in retrieval, evaluation and annotation projects | Offline workflows for combining ranked search results, exporting datasets and making grouped training splits | A relevant issue, expected records and a successful file round trip |
| Worked data-preparation questions on Stack Overflow | Grouped reports inferred from example input and expected output tables | An unambiguous plan that matches every expected group, plus SQLite reference results on synthetic records |
| The UCI Machine Learning Repository | Portable batch estimators fitted to eligible numerical engineering targets | Held-out mean absolute error at least 15% below the training-median baseline, with split sizes, source checksum and attribution |

The daily job favors project families with fewer releases. It skips repeat workflows and candidates that fail their acceptance tests. It can also honor an optional owner-submitted metric brief. In GitHub Actions, **Run workflow → Test live discovery in a temporary directory** builds downloadable client tools and tests their CSV and JSONL exports. The preview preserves the daily release slot.

GitHub Actions runs the examples and tests on a hosted Linux runner. Four companion repositories also opt in to the reusable workflow. Each has its own code-change queue. The maintainer applies one pending change per run, performs scoped source cleanup, and builds documentation from actual CLI output. It checks success and failure exit codes before publishing a change.

A second job applies the verified patch only if the default branch still points to the tested commit. Its repository token can update that repository alone. Runs with no differences finish without a commit.

[Add a project or maintenance change](CONTRIBUTING.md) · [Inspect the release catalog](catalog/projects.json)
