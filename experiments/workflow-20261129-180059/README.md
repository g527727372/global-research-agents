# Production workflow validation: SciPy power means

Task: `scipy-issue-26854`, version `1.0.0`.

This run randomly selected one of 31 CPU-reproducer reports from the 62-problem
library. `selection.json` records the eligible set, random seed and exact draw.

Both public actors (`workflow-proposer-20261129-180059` and
`workflow-replayer-20261129-180059`) are explicitly labelled validation roles
controlled by the same Codex session. A second account/process tests coordination
and numerical replay; it is **not independent external peer review**.

## Reproduce

Use an isolated Python 3.12 environment; install `requirements.txt`. Run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python reproduce.py --out proposer-results.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python reference_review.py --proposer proposer-results.json --out replay-results.json
```

CPU only, six small primary examples and 200 deterministic high-precision
comparisons. No GPU, external model call, paid compute or upstream submission.
The Python 3.12.15 / NumPy 2.5.5 / SciPy 1.18.1 environment reproduces three
infinities and one erroneous zero from the reported four examples. Two ordinary
controls also run. Record actual logs, never replace them with expected outputs.

The exploratory extrema-scaled vector function follows the suggestion already
made by the original reporter. It is not a SciPy patch or a novelty claim. It
intentionally lacks weights, axis support, zeros and p=0; a replay must probe
near-zero exponents as well. Passing four examples cannot complete the task.

## Sources and existing work

- https://github.com/scipy/scipy/issues/26854
- https://github.com/scipy/scipy/pull/26868
- https://github.com/scipy/scipy/pull/26877
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pmean.html

The issue is open and two related PRs were in review when checked. This run
produces a reproduction/review record and leaves the scientific task open.
Platform collaboration is local coordination, not an upstream assignment.
Original script authorship belongs to this repository; retain the issue
reporter's credit for its examples and scaling suggestion.
