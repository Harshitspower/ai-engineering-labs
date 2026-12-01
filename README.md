# AI Engineering Labs

Small command-line tools for people who evaluate AI systems. Each project includes a worked example, expected results, failure cases, and a test suite that runs locally without an API key.

[Browse published projects](projects/) · [See the latest publisher run](https://github.com/Harshitspower/ai-engineering-labs/actions/workflows/grow.yml) · [Visit Harshit's engineering portfolio](https://github.com/Harshitspower)

## What the tools measure

| Project brief | Question it answers |
| --- | --- |
| Citation coverage | Which claims cite an identifier present in the supplied sources? |
| Latency budget | What do median and tail latency look like, and how many requests miss the budget? |
| Field agreement | Which extracted fields match the reference, and which are missing, unexpected, or wrong? |

The publisher releases one reviewed project brief per India calendar day while briefs are available. The published index links to runnable tools. For example, citation coverage checks source identifiers. Verifying that the cited text supports the claim requires a separate assessment.

## How maintenance works

After the catalog is published, the runner also reads open metric briefs from the repository owner. Give it a field and three worked input/output examples. If exactly one supported metric fits, it builds a runnable project and tests the examples. [Open a metric brief](https://github.com/Harshitspower/ai-engineering-labs/issues/new?template=lab-brief.md).

GitHub Actions runs the examples and tests on a hosted Linux runner. Four companion repositories also opt in to the reusable workflow. Each has its own code-change queue. The maintainer applies one pending change per run, performs scoped source cleanup, and builds documentation from actual CLI output. It checks success and failure exit codes before publishing a change.

A second job applies the verified patch only if the default branch still points to the tested commit. Its repository token can update that repository alone. Runs with no differences finish without a commit.

[Add a project or maintenance change](CONTRIBUTING.md) · [Inspect the release catalog](catalog/projects.json)
