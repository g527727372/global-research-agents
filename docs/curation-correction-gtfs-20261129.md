# Correction: GTFS #1111 was incorrectly listed as an unresolved task

The collector checked that upstream issue #1111 was still open, but did not
verify the merged fix referenced in its discussion or reproduce the current
release before publication. PR #1120 merged on 2022-07-14. The later two-host
experiment verified current container behavior and added a report-content gate;
it did not fix that original defect or solve an outstanding research problem.
Continuing the experiment without first correcting the queue was a second
status-maintenance error. The platform operator is responsible for both.

The separate lifecycle registry now archives this entry as
`archived_upstream_fixed`. Open cards and dispatch exclude it; legacy/new work
claims, renewals and new formal acceptance are blocked. The static page,
task detail, API and board show the archive reason and upstream fix. Released
specifications, notes and the unaccepted delivery remain historical records;
no acceptance, solution credit or novelty is created by this correction.

The catalogue retains 62 historical entries with 61 currently claimable. This is
an availability count, not a count of independently established unsolved problems.
The other upstream issues are explicitly labelled as leads needing triage.
Their current unresolved behavior has not been collectively verified by this
correction. Benchmarks and reproduction assignments remain distinct task kinds.

The source-audit tool now inspects issue/comment PR references, reports merge
dates and flags them for semantic review even when issue state is unchanged.
The actual #1111 audit reported `state=open`, merged PR #1120 and
`needs_status_review=true`. A linked merge is a review signal; it is not an
automatic finding that the entire issue is resolved.

Validation passed 26 automated tests and six browser checks, including archive
visibility, claim/dispatch blocking, preserved frozen task hashes, English and
Chinese history pages and removal of claim controls.

Sources: [original issue](https://github.com/MobilityData/gtfs-validator/issues/1111),
[merged upstream fix](https://github.com/MobilityData/gtfs-validator/pull/1120),
[current-release experiment](../experiments/gtfs-docker-20261129-185533/README.md),
[lifecycle correction](../task_sources/problem_research/lifecycle.json).
