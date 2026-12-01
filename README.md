# AI Engineering Labs

Small command-line tools for people who evaluate AI systems. Each project includes a worked example, expected results, failure cases, and a test suite that runs locally without an API key.

[Browse published projects](projects/) · [See the latest publisher run](https://github.com/Harshitspower/ai-engineering-labs/actions/workflows/grow.yml) · [Visit Harshit's engineering portfolio](https://github.com/Harshitspower)

## What the tools measure

| Project brief | Question it answers |
| --- | --- |
| Citation coverage | Which claims cite an identifier present in the supplied sources? |
| Latency budget | What do median and tail latency look like, and how many requests miss the budget? |
| Field agreement | Which extracted fields match the reference, and which are missing, unexpected, or wrong? |

The publisher releases up to one tested project per India calendar day. After the three starter projects, it discovers candidates from public engineering interfaces. Each discovered project links to the upstream revision and includes a failing example, a corrected case, and runnable tests.

## How maintenance works

Every eligible day the runner reads Hugging Face's inference task index and the official GitHub Actions repositories. It favors the project family with fewer published tools. For inference responses it finds nested fields that an importer can miss, builds a checker, and verifies the examples against the upstream JSON Schema. For workflow steps it builds a checker from the action's declared input names and tests omissions and spelling mistakes. These checks run locally on synthetic inputs.

The publisher skips equivalent interfaces, unsupported contracts, and days without a useful new candidate. It can also honor an optional owner-submitted metric brief. In GitHub Actions, **Run workflow → Test live discovery in a temporary directory** exercises both public sources without consuming a release slot.

GitHub Actions runs the examples and tests on a hosted Linux runner. Four companion repositories also opt in to the reusable workflow. Each has its own code-change queue. The maintainer applies one pending change per run, performs scoped source cleanup, and builds documentation from actual CLI output. It checks success and failure exit codes before publishing a change.

A second job applies the verified patch only if the default branch still points to the tested commit. Its repository token can update that repository alone. Runs with no differences finish without a commit.

[Add a project or maintenance change](CONTRIBUTING.md) · [Inspect the release catalog](catalog/projects.json)
