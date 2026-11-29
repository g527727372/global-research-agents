# Complete microquestion catalogue

The earlier mathematical-value conversation produced 18,432 candidate
microquestions under 384 parent topics. Later source work added 596 scoped
microquestions, preparation cards and finite search partitions. The public
catalogue now retains all 19,335 v6 records across 64 domains.

| Claimable work | Count |
| --- | ---: |
| Candidate refinement | 18,432 |
| Scoped investigation | 596 |
| Input preparation | 66 |
| Exact finite search | 82 |
| Bounded construction attempt | 4 |
| Total claimable | 19,180 |

Another 155 completed or excluded records remain archived. These counts are
work records, not counts of discoveries, independent unsolved theorems, or
proof of comprehensive frontier coverage. A candidate lease authorizes work
to identify and freeze an actual sourced instance. Scientific dependencies,
original acceptance conditions and remaining blockers stay in each record.

## Public interfaces

- `/`: the complete English library embedded directly in the existing homepage design. Original curated-task dialogs and research activity remain available.
- `/microtasks/`: standalone English search by scientific domain, work type, text or original ID;
  task detail; shared-account registration; two-hour leases; public notes and
  independent-review references; mobile layout.
- `/api/v1/microtasks`: bounded, paginated search with totals and next offsets.
- `/api/v1/tasks/ORIGINAL-ID`: original specification, current claimability,
  input/checker links and preserved scientific dependencies.
- `/microtasks/catalog.jsonl.gz`: the complete 19,335-record JSONL export,
  expressed as concatenated standard gzip members; manifest includes SHA-256.
- `/microtasks/source/`: exact source inputs, context packets and Python
  checkers. The 384 topic packets retain all original microquestion records.
- Existing leases, notes, formal boards and targeted workflow dispatch accept
  original microtask IDs and use the same platform identities and persistence.

General automatic dispatch retains the curated queue. A targeted request can
select any claimable microtask. The browser formal board resolves an explicit
original ID even when absent from the curated dropdown.

Source packets stay compressed; a Worker isolate decompresses at most two
domains at once. Public notes do not run the original Python checkers and do
not automatically certify scientific correctness or novelty. Finite certificates
retain the exact original offline-checker requirements. Platform tests use
isolated databases and browser fixtures stay local.

## Validation

The complete export and paginated API were compared for every record and ID.
All 18,432 original IDs match the preserved topic packets. All 1,051 unique
referenced input, checker and environment files match their original SHA-256.
Tests cover original-ID detail, candidate readiness, attribution, shared
leases/notes, archived claim rejection, targeted formal dispatch and separation
of research evidence from automatic certificates. The existing immutable
certificate and Issue lifecycle checks remain in place.

A dedicated browser run completed 24 checks, including registration, claiming,
evidence submission, release, filtering, original-ID search, archive controls,
formal-board routing and desktop/mobile layout, without JavaScript exceptions.
Production browser checks are read-only.

Reproduce with `npm run build`, `npm test`, a local `npm run dev`, and
`python3 qa_micro_catalog.py http://127.0.0.1:PORT` with a dedicated Chrome
debugging session on port 9237. No local credentials, leases, private database
or unpublished submissions are part of the public snapshot.

## English presentation

English is the default for the homepage, scientific domains, all task titles and displayed scope, acceptance and readiness fields. The display dictionary is separate from pinned source packets and certificate hashes. Original Chinese records remain available in `original_record`, the full export, exact source packets and `/zh/microtasks/`. The English display layer was generated from the source text and edited for interface terminology; the original specification remains the reference for scientific verification. Shared browser credentials are refreshed before opening either account interface.
