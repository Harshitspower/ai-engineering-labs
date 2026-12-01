---
name: Metric lab brief
about: Have the hosted publisher build a metrics CLI from synthetic examples
title: 'Lab brief: '
---

Append a lowercase project slug to the title. The publisher accepts briefs opened by the repository owner. Use at least three distinct, synthetic integer examples. The expected answers must uniquely select a total, minimum, maximum, or count. Each accepted brief gets its own runnable CLI, tests, and guide.

```json
{
  "field": "output_tokens",
  "cases": [
    {"values": [4, 7], "expected": 11},
    {"values": [2, 3, 5], "expected": 10},
    {"values": [0, 9], "expected": 9}
  ]
}
```
