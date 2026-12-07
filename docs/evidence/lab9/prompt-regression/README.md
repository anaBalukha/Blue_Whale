# Deliberate golden gate regression

Date: December 8, 2026, Tbilisi time.

Base commit: f059c1f.

The experiment compared the healthy implementation
with a deliberately broken prompt preparation line.

The broken implementation removed numerical
percentages and the word "once" from retrieved
source content before sending it to the model.

The golden questions, scoring implementation,
threshold and ordinary test suite were unchanged.

## Observed results

| Metric | Healthy | Broken |
|---|---:|---:|
| Ordinary tests | 287/287 | 287/287 |
| Golden questions | 10/10 | 6/10 |
| Pass rate | 1.00 | 0.60 |
| Threshold | 0.70 | 0.70 |
| Golden exit code | 0 | 1 |

Failed cases: g2, g6, g8 and g10.

The ordinary test suite did not detect this
information-loss regression, but the golden
evaluation detected it.

## Evidence

- [One-line prompt change](prompt-change.diff)
- [Healthy tests](green-pytest.txt)
- [Broken implementation tests](red-pytest.txt)
- [Healthy golden evaluation](green-golden.txt)
- [Broken golden evaluation](red-golden.txt)
- [Exit codes](exit-codes.txt)

This is a controlled local offline experiment,
not yet a remote GitHub Actions demonstration.

No external model calls were made.

The healthy development branch remained unchanged
throughout the experiment.
