# Resolution audit of all 33 Issue-derived tasks

This is a curation audit, not 33 solved problems. It includes the previously
archived GTFS task and the other 32 entries. The reviewed decisions are in
[`issue-audit.json`](../../task_sources/problem_research/issue-audit.json), with
per-task issue/PR links, current source revision, actual probe outputs, remaining
scope and limitations. The live [audit report](https://task-commons-qing-20261129.wakingflint8.chatgpt.site/issue-audit/)
is also available as [JSON](https://task-commons-qing-20261129.wakingflint8.chatgpt.site/issue-resolution-audit.json).

The issue discussions, timeline references and candidate PRs were retrieved on
2026-11-29. Same-repository merge ancestry and current source were inspected;
a closed PR is not a merge, and a reference from another repository is not a
fix. Full upstream discussion bodies stay local rather than being redistributed.

Decisions: 22 entries reproduced on the stated package/source version, four
with remaining work confirmed by source inspection, one partly working with
its remaining scope stated, two already fixed (released versus mainline kept
separate), one already implemented, two paused for design/scope review, and one
paused because the current nightly no longer reproduces the original issue.
Twenty-seven Issue entries retain a bounded scope; 56 tasks overall remain
claimable. No audit action awards solution credit, formal acceptance or an
independent-owner review.

## Actual evidence

`results/` contains original outputs, including expected negative outcomes.
Native Astropy and Z3 crashes are observed process return codes, not successful
repairs. The bounded watershed case finished and does **not** prove unbounded
queue growth. The COLMAP release remains affected despite the mainline fix.
GeoArrow's `as_geoarrow` path passes while its box-array Parquet write still
fails. The pvlib published release passes the DST controls while the pinned
mainline helper fails. Scanorama's split was intentionally reverted upstream.

`environment.json` records installed versions and the tested Z3 executable
hashes. `snapshot-metadata.json` retains source heads and original result hashes.
The moving Z3 Nightly tag is supplemental metadata; it does not independently
attest that the downloaded wheel was built from that commit. The tested binary
hash is the exact executable identity. The collation probe separately used host
PyTorch 2.11.0 on CPU. No GPU model training, paid model execution, live robot,
full dense-fusion pipeline or full Viash benchmark was run.

## Replay the bounded package probes

On Linux with Python 3.12 and `uv`, inspect the scripts, then from this folder:

```sh
uv venv --python 3.12 venv
uv pip install --python venv/bin/python -r requirements.txt
python3 fetch_sources.py
venv/bin/python run_probes.py --output /tmp/osa-audit-replay-new
venv/bin/python run_z3.py --z3 venv/bin/z3 --output /tmp/osa-z3-replay.json
python3 probe_aggregation.py
```

`fetch_sources.py` retrieves only pinned public source URLs and checks their
recorded SHA256 hashes. Local source files are not bundled or executed wholesale.
The two small extracted-function checks explicitly state their supplied globals;
the transport check supplies only the optional-package availability helper.
Inspect these choices in the scripts before relying on the conclusions.

The package probes use at most two concurrent processes, one BLAS thread each,
a 3 GiB virtual-address limit, 25 CPU seconds and 35 wall-clock seconds per case;
core dumps are disabled. Z3 has a 1 GiB address-space limit and solver deadlines.
Outputs go to a fresh directory; prior published evidence is not overwritten.
A native crash or mathematically wrong output is an expected audit observation.
For one case, add `--case scipy-26839`. To check a different Z3 binary, provide
its path. Installing the current moving nightly will not reproduce the exact
previous wheel unless its recorded executable hash matches.

To rerun `probe_collation.py`, use a separate environment with the recorded
PyTorch version and the fetched source directory. The seven-sample aggregation
probe executes only the original assignment expression; distributed padding was
not executed. GPU-dependent scGPT/Geneformer behavior was source-reviewed only.

Original audit scripts follow the repository MIT license; original explanations
and result records are offered under CC BY 4.0. Upstream fixes, code and reports
remain attributed to their publishers. `curate.py` compiles explicit reviewed
decisions from the private local collection; it is not an automatic classifier.
