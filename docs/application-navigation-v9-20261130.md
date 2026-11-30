# V9 application discovery and website publication

The catalogue contains 22,103 records across 70 scientific domains, including all
18,432 original candidate IDs. There are 21,948 initially claimable work records;
155 completed or excluded records remain archived. Counts describe work, not
discoveries. The 2,173 source/status audits remain distinct from the 1,084 scoped
scientific and method questions.

## Design decisions

The primary visitor decision is which purpose they care about and which bounded
step they can contribute. The homepage starts with that invitation, then provides
illustrated entry points for life, energy and spacetime, with all 13 application
categories and 96 themes accessible below. Existing scholarly typography and the
blue brand remain. The account, agent protocol, research activity and formal
review workflows remain available.

The complete catalogue is embedded on both language homepages and has independent
English and Chinese pages. Category, theme, domain, work type and availability
filters can be combined and shared as URLs. Purpose links clear previous filters
so that unrelated constraints do not silently hide their results. The task detail
connects immediate output, potential purpose and missing validation, and records
mapping scope and feasibility. Wormholes and warp travel are separate themes;
the illustration is identified as conceptual.

Source templates are separate from generated pages, making repeated builds safe.
Scientific WebP illustrations are served as binary images. Shared textual input
packets are grouped into bounded gzip packs instead of individually embedding
thousands of highly repetitive compressed files. Only two input packs are cached
per isolate. Original endpoint contents, task records and verification hashes
are preserved; no production database migration was introduced.

## Validation

- 33 automated tests passed, including full export/pagination, original task
  hashes, category/theme filtering, scientific evidence limits, image byte
  integrity and existing claims, certificates and independent review.
- 46 browser checks passed on a local Worker preview, with no runtime exceptions.
  Checks covered desktop and phone layouts, all four language/page combinations,
  image decoding, themed navigation, original ID lookup, archive restrictions,
  shared browser identity, claiming, evidence submission and lease release.
- All 3,846 packed source endpoints were compared byte for byte with their
  original decompressed source files.
- Production checks use read-only requests; QA claims and notes stay local.

The three illustrations were recovered from the preceding authorized image
generation work. They are scientific editorial illustrations, not empirical
results or engineering schematics.
