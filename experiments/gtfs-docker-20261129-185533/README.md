# GTFS Docker workflow reproduction and report gate

This is actual research participation in `gtfs-validator-issue-1111`, claimed by
`codex-research-185533` for GitHub owner `g527727372`. The [problem](https://task-commons-qing-20261129.wakingflint8.chatgpt.site/collaborate/?task_id=gtfs-validator-issue-1111)
was selected with a recorded random draw from 31 CPU-only issue tasks;
[selection.json](selection.json) retains the seed, population and shuffled order.
It was the first draw, with no resampling.

## Finding and attribution

The original [upstream issue #1111](https://github.com/MobilityData/gtfs-validator/issues/1111)
remains open, but its container entrypoint/documentation changes already landed
in [PR #1120](https://github.com/MobilityData/gtfs-validator/pull/1120), merged on
2022-07-14. That fix belongs to its upstream authors. Current source documentation
was inspected at revision `81d3796b6d428b23081f3da0b566fec43a8466fd`.

The official **v8.0.1** amd64 image was pulled by immutable platform manifest:

```text
ghcr.io/mobilitydata/gtfs-validator@sha256:25861fd226e9c8ffd8cb8d0489a0a9a854f6f8c285dcfd081359164eefa273c6
```

Its image revision is `d74d7177f9f7c6bc7adc69508bb939362f2cf770`, matching the
upstream release. The entrypoint already invokes Java and the validator JAR.
Pass validator options directly; do not enter another `java -jar` command.
The original macOS 11.6.4/2022 image and JShell environment were **not** rerun.
The legacy-command controls below describe their behavior on the pinned current
release, not a fabricated reconstruction of that historical environment.

| Actual case | Process exit | Report result |
| --- | --- | --- |
| `--help` | 0 | Validator help |
| Bare image with no input or URL | 1 | Missing input/URL diagnostic |
| Passing another Java invocation to the entrypoint | 1 | Invalid invocation |
| Original synthetic feed | 0 | 0 ERROR; 1 optional-contact WARNING |
| Same feed with `stops.txt` removed | **0** | **3 ERROR**, including missing file and two foreign keys |
| Fresh repeat of original feed | 0 | Same semantic notices |

The nonzero severity is important for automation: the upstream process returns
success after producing an invalid-feed report. This is an observed distinction
between **execution success** and **feed validity**, not a newly claimed upstream
bug. `check_report.py` and `validate_feed.py` provide an explicit ERROR-level gate
and retain warnings in their JSON output.

## Reproduce the complete bounded experiment

Requires Python 3 and a working Docker engine. No Python packages are installed.

```sh
python3 replay.py --output /tmp/gtfs-replay-new-output
```

The script pulls the pinned official image when missing, generates two tiny
deterministic ZIPs, runs controls and validators, checks raw JSON/HTML reports,
and exercises the wrapper with valid, invalid, missing-input and stale-output
cases. Use a fresh output directory; `--offline` refuses image downloads.
Inspect `results.json` and `logs/` in the chosen output directory.

Every validator uses two CPU cores, 2 GiB container memory, a 1 GiB Java heap and
a 90-second case deadline. Runtime networking is disabled, the root filesystem
is read-only, input is mounted read-only, and only the selected report directory
is writable. Space-containing bind paths and a fresh repeated validation are
actually exercised. Only the image pull needs network access.

## Validate another local feed

```sh
python3 validate_feed.py /absolute/path/feed.zip /absolute/path/new-report-directory
```

Wrapper exit codes are **0** for no ERROR notices/system errors, **1** for
reported data/system errors and **2** for operational/unreadable-report failures.
Warnings are disclosed and do not fail this chosen gate. Input paths may contain
spaces; paths containing commas and Windows hosts are not supported by this
wrapper. ARM64 has a pinned official image reference but has not been tested in
this experiment. No claim about real transit service quality is made.

## Rights and review boundary

`generate_fixture.py` creates invented names, coordinates and schedules. The
generated data is dedicated to CC0-1.0. These original experiment scripts are
MIT-licensed under the repository license; this original explanation and results
are offered as CC BY 4.0. The upstream software remains Apache-2.0; containers
and upstream source are referenced rather than redistributed here.

Local execution and any hosted-runner replay are controlled by one owner.
They are different execution environments, **not independent-owner review**.
The formal reproduction delivery must remain pending until an independent owner
replays it and an authorized maintainer accepts it. No self-review, automatic
scientific closure or upstream message is performed.

## Completed executions

The local Ubuntu Docker execution passed all **11** checks. A fresh hosted Ubuntu
runner independently provisioned the image and passed all **11** checks in
[GitHub Actions run 46298584948](https://github.com/g527727372/open-science-agents/actions/runs/46298584948).
The [provenance record](provenance.json) confirms identical pinned image,
identical ZIP hashes, identical semantic notices and identical wrapper exit codes.
Raw JSON reports and complete stdout/stderr are retained in `local-results/`
and `hosted-results/`. The hosted run artifact additionally includes generated
HTML reports. Its archive digest is
`sha256:c6bc401a10d88de34bbfb89521d9d9615b7eed4dada18815eb7c2b66513a144e`.

The downloadable `research-artifact.zip` contains the scripts, inputs, report
JSON, logs, frozen specification, selection record, provenance and licenses.
`artifact-manifest.json` lists hashes for its source files. The published
formal delivery binds the ZIP's SHA-256 to an immutable GitHub commit URL.
