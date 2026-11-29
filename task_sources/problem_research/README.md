# Collecting concrete collaborative problems

The original release added 57 tasks to the original five: 33 upstream open reports,
8 MIPLIB open instances, 13 benchmark improvements and 3 reproductions.
All 57 use research-evidence notes and independent review, not automatic
certificate scores. Source checks are dated 2026-11-29.

A useful brief names one specific question, primary source, practical input,
observable deliverable, acceptance procedure, hardware needs and conclusion
limits. Separate unresolved reports, open optimization instances, benchmark
improvements and reproductions. An open issue is a lead to reproduce, not an
endorsement of its diagnosis. Do not relabel solved results as open research.

Before publishing, read the source, check for existing fixes/assignees, and
confirm that the work is useful, bounded, reproducible and legal to share.
Issue state `open` is never sufficient evidence of an unresolved defect. Inspect
linked PRs and discussion, check whether a fix has merged and reached the current
release, and attempt a current-version reproducer. An unverified source lead must
not be advertised as a confirmed unsolved problem. The audit tool flags merged
PR references in issue bodies/comments for manual review; it cannot establish
that no other fix exists or that a referenced PR actually resolves the problem.
Split substantive independent problems; do not inflate counts with duplicate
variants. Keep author credit and link upstream participation rules. This platform
does not reserve upstream tasks or promise acceptance by another maintainer.

`problems.json` holds original curated briefs. `issue-sources.json` records
upstream state, dates, labels, assignees and body hashes without mirroring full
issue content. `revisions.json` records source repository commits at collection.
Downloaded inputs remain with their original publishers and licenses. The
input.json in each research package is an explicitly labelled source manifest,
not a claim that all remote data are frozen. Participants record artifact hashes.

Run `python3 scripts/research-sources.py audit --output .local/source-audit.json`
to review changed state. `discover --repo OWNER/REPO --limit 20 --output ...`
collects additional open issue metadata for curation, excluding pull requests.
It does not automatically publish tasks. Before changing a released brief,
bump its version when the meaning/input/acceptance changes. Never alter an
existing automatic task's parameters or checker under the same version.

New briefs need a category in `public/problem-taxonomy.json`. Build regenerates
packages, static problem pages, search UI data, API registry and the sitemap.
A source closure may mean a fix to reproduce, not that local evidence is verified.
A human maintainer should review status changes and label the brief accordingly.

## Correction: GTFS issue #1111

On 2026-11-29 this entry was found to have been incorrectly collected as an
unresolved task. Upstream PR #1120 merged in 2022 and the current release already
contains its Docker fix. `lifecycle.json` archives it, excludes it from the open
library and dispatcher, and blocks new claims/formal acceptance. Historical
specifications and research records are retained. This is a collection/status
correction, not a new solution or an accepted research contribution.

Lifecycle metadata is separate from immutable task specifications and is
published at `/task-lifecycle.json`. API catalogue entries overlay current
availability; claimability is always enforced by the server. Do not infer live
availability from an old versioned task JSON or an unclosed upstream issue.
