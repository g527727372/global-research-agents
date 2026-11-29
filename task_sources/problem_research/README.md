# Collecting concrete collaborative problems

The release adds 57 tasks to the original five: 33 upstream open reports,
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
