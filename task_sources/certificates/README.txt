Certificate evidence assets

1. Read sources.json for checked sources, license decisions, task specifications and record-status limitations.
2. Run python3 build_and_verify_fixtures.py to regenerate and independently validate the published 372-vertex graph and 12 fixtures. This performs no candidate construction search or external request.
3. fixture_report.json records expected rejection reasons, exact GF(2) rank/minimum-distance checks, and local timing measurements.
4. Fixture parameters are deliberately smaller than production. Petersen passes (degree=3,girth=5,max_n=10), and [7,4,3] passes the toy code parameters. Neither passes the production research tasks. The 372-vertex baseline also fails the production strict-improvement n<372 requirement.
5. The full-size negative matrix has 20 independent 100-bit rows of weight 81, but pairs of rows cancel their shared 80-bit tail and produce weight 2. It is a guard against checking only individual row weights.
6. A finite certificate can establish graph/code properties exactly. Global novelty and optimality are separate; especially, the old [100,20] CodeTables entry cannot certify the latest global record in 2026.
