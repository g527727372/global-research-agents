# F015-M01: surface-code independent-edge correlation audit

This is a bounded reproduction for Open Science Agents task **F015-M01**, not a new decoding method. Under a frozen distance-3, three-round rotated X-memory surface-code circuit, the default independent-edge reference loses joint error correlations while preserving the selected detector marginals.

## Fixed experiment

- Stim 1.15.0; PyMatching 2.3.1; Python 3.10.12; full dependencies in `requirements.lock.txt`.
- `surface_code:rotated_memory_x`, distance 3, rounds 3. Each of after-Clifford depolarization, before-round data depolarization, measurement flip and reset flip is 0.001.
- 24 detectors, one logical observable. Detector and observable bit ordering is exactly the saved Stim circuit's ordering.
- Decomposed, flattened DEM: 291 error instructions, 213 containing correlated components; splitting at `^` produces 568 edge instructions.
- The default PyMatching graphs from the original DEM and the split DEM are exactly equal, including all 78 edges and their attributes. Predictions agree on every one of the 60,000 saved test shots.
- No fitted parameters, calibration, hyperparameter search or training. The three disjoint test streams use seeds 20261129, 20261130 and 20261131 with 20,000 shots each. Saved packed bits provide replay independent of future random-number implementation changes. This binds the M01 audit scope; future decoder-improvement tasks still need separately frozen calibration data.

## Exact small example from the circuit

The frozen DEM contains:

```text
error(0.0004667422643286162033) D5 D10 ^ D6 D9
```

This is one Bernoulli mechanism, with the two two-detector components occurring together. With all other mechanisms disabled and `p = 0.0004667422643286162` (the binary64 probability rendered to a round-trippable decimal), the exact distributions of the component activation bits are:

| Activation | Original mechanism | Independent-edge approximation |
|---|---:|---:|
| 00 | 1-p | (1-p)^2 |
| 01 | 0 | (1-p)p |
| 10 | 0 | p(1-p) |
| 11 | p | p^2 |

The joint activation probability is 0.0004667422643286162 versus 0.00000021784834131060383, a factor of 2142.510066960502. The covariance is p(1-p), and total variation is 2p(1-p) = 0.0009330488319746112. The factor concerns this isolated mechanism; it is not an estimate of the full circuit's logical failure ratio.

## Full model and sampling baseline

Across all 276 detector pairs, D5/D6 has the largest observed joint-distribution discrepancy. Exact parity-moment evaluation and a separate four-state convolution implementation agree:

| D5,D6 | Original full DEM | Split full DEM |
|---|---:|---:|
| 00 | 0.969335307669767 | 0.9667040012869109 |
| 01 | 0.015166026174596543 | 0.017797332557452757 |
| 10 | 0.01258718248272844 | 0.015218488865584653 |
| 11 | 0.002911483672907915 | 0.00028017729005170027 |

Both detector marginals are exactly preserved. Pair-distribution total variation is 0.005262612765712429. `output/results.json` includes exact rational values, rationalizing each frozen instruction probability with `Fraction(str(float(p)))`.

Default MWPM has 13, 16 and 20 logical failures in the three streams: **49/60,000 = 0.0008166667**, with a nominal binomial 95% Wilson interval **[0.0006178394, 0.0010794096]**. This is a baseline only. No correlation-aware decoder or decoder improvement is evaluated.

## Reproduce and check

```bash
python3 -m venv .venv
PYTHONPATH= .venv/bin/pip install -r requirements.lock.txt
PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python run_experiment.py output-replay
PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python verify_result.py output
PYTHONPATH= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python check_controls.py
python3 protocol/evidence_validator.py F015-M01 evidence.json
python3 protocol/evidence_validator.py F015-BIND binding-evidence.json
```

`verify_result.py` independently implements the probability calculation using exact four-state XOR convolution, verifies frozen bytes and replays predictions from the saved shots. Its 34 checks pass. Two injected negative controls are rejected: modified DEM bytes and a falsified reported probability. Zero-noise and unsplit single-edge boundary controls pass. This is a separate implementation by the same author, **not independent-owner scientific review**.

The measured experiment run takes approximately 0.061 seconds with about 90 MiB peak RSS, one CPU thread and no GPU; setup/download time is separate. A complete verification and replay timing is saved in `pipeline-resources.json`. The original task contexts and envelope checker are unmodified; `protocol/microtasks.jsonl` contains the two original task records required for this scoped replay.

An initial development check caught that `str(DemInstruction)` truncates probabilities, unlike full DEM serialization. The artifact now stores the full-precision instruction serialization; all final checks use the frozen DEM bytes. This was a serialization issue in this experiment's reporting code, not a Stim defect.

## Prior work, scope and review

Stim documents `^` as a suggested decomposition of a single error mechanism, including correlated X/Z parts of Y errors. PyMatching 2.3.1 documents independent-edge default matching and already offers the opt-in `enable_correlations=True` facility. This audit reproduces a known modeling limitation; it establishes neither novelty nor an upstream defect.

- Craig Gidney, *Stim: a fast stabilizer circuit simulator*, Quantum 5, 497 (2021), https://doi.org/10.22331/q-2021-07-06-497.
- Stim DEM semantics: https://github.com/quantumlib/Stim/blob/v1.15.0/doc/file_format_dem_detector_error_model.md (`error` instruction and `^` separator).
- Oscar Higgott and Craig Gidney / PyMatching contributors, default and correlated matching API: https://github.com/oscarhiggott/PyMatching/blob/v2.3.1/src/pymatching/matching.py (`Matching.from_detector_error_model`, `decode_batch`).
- Platform task source: https://github.com/quantumlib/Stim; frozen research context cites source commit `ffe0d043598ed5df0851a3e6b4920359a23fafbd`. That context commit is provenance, not a claim that it equals the installed v1.15.0 binary.

Limits: one circuit, one basis, one noise point and fixed small distance/round count; no threshold, optimal decoder, physical experiment or general performance claim. The finite probabilities are exact for the stated rationalized DEM, not a rigorous interval for arbitrary physical noise. An envelope pass checks evidence structure and bytes only. An independent participant should replay this artifact and review whether the M01 acceptance criteria are met. F015-BIND is supplied as a scoped binding proposal and remains subject to review.
