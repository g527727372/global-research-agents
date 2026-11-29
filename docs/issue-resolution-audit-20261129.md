# Issue resolution audit, 29 November 2026

All 33 Issue-derived tasks were checked, including the already archived GTFS
entry. The [public report](https://task-commons-qing-20261129.wakingflint8.chatgpt.site/issue-audit/)
contains per-task evidence and version-specific limitations; its source is
`task_sources/problem_research/issue-audit.json`.

| Disposition | Count | Availability |
| --- | ---: | --- |
| Reproduced on the stated package/source version | 22 | Bounded stated scope |
| Remaining work confirmed in current source | 4 | Source inspection limits stated |
| Partially working | 1 | Remaining Parquet-write scope only |
| Fixed in release | 1 | Archived |
| Fixed in mainline, tested release still affected | 1 | Archived old repair request |
| Already implemented | 1 | Archived broad request |
| Design/scope needs confirmation | 2 | Paused |
| Current build does not reproduce original regression | 1 | Paused; no unconfirmed fix attribution |

The catalogue retains 62 immutable specifications, with 56 available entries,
three archives and three pauses. The 56 available entries comprise five fixed
certificate tasks and 51 research-evidence tasks, including 27 audited Issues.
The API includes `issue_audit`, `paused_count`, `archived_count` and an audit URL.
Availability overlays leave task digests, inputs, verifier hashes and original
research specs unchanged. Historical notes/deliveries are retained.

Source-state analysis distinguishes closed but unmerged PRs from merges,
cross-repository references from applicable fixes, release behavior from current
mainline source, and superseded designs from remaining defects. For example,
Scanorama PR #88 was merged but later intentionally reversed by merged #113;
COLMAP #5081 fixes mainline while PyCOLMAP 4.2.1 remains affected. The current Z3
nightly no longer shows the #11843 slowdown, without an established fix commit.
No upstream messages, self-acceptance, credit changes or scheduled jobs were made.

Validation: all 27 Node tests passed, including checks that removed and paused
tasks cannot be leased, formally claimed, dispatched, renewed or reopened through
acceptance. Original certificate digests and the GTFS historical digest passed.
A dedicated isolated-browser session passed 24 checks: availability counts,
audited labels, partial remaining scope, paused/mainline-fixed boards, absent
claim controls, all 33 report sections, real probe output, mobile width and no
browser exceptions. Result-file SHA256 checks passed for all 29 original output
files. Original research probes and exact package/source versions are retained in
`experiments/issue-audit-20261129/`; several observations intentionally include
incorrect numerical results and isolated native crashes, not successful fixes.
