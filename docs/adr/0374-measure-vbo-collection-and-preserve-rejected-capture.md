# ADR 0374: Measure VBO collection and preserve the rejected capture

- Date: 2026-09-04
- Status: Accepted for diagnostic evidence; no production or hardware promotion
- Work package: WP1290

WP1289 identified VBO attachment as the dominant Geometry array-setter phase.
WP1290 measures its guard, temporary array-list collection, existing-VBO scan,
new VBO construction, and attachment. Each measured phase has an adjacent empty
clock interval. Those intervals estimate instrumentation cost; they do not
guarantee that each measured interval incurred the same clock cost.

The first capture passes the exact corpus and inherited runtime checks, but
one sample produces an estimated residual of -88 us against a -39 us limit.
Its original `result.json` remains rejected and byte-for-byte preserved. A
repeat of the same EBOOT passes the unchanged accounting gate: 42 samples,
662 calls, 184 constructions, 2,832 internal phases, and no negative residual.
Temporary collection accounts for 6,483 of 11,619 raw internal-phase us in the
accepted run (55.80%). It also ranks first in the rejected run.

Use this same-run ranking to investigate a direct scan of the Geometry arrays.
Do not use the two captures to claim an absolute performance improvement or
relax the accounting bound to accept the original sample. WP1293 will verify
the existing search order and ownership behavior against actual OSG before
testing a candidate in the PS3 runtime.

Re-analysis now writes `wp1290-analysis.json`, refuses an existing analysis
output, checks the EBOOT identity, and preserves the inherited runner exit
status. Six executable tests cover accepted and rejected captures, missing
samples, corrupted phase totals, image mismatch, and inherited failure. They
also assert that the original result bytes remain unchanged.

See `reports/renderer/wp1290-vbo-internal-profile.json` for both capture hashes,
totals, formulas, memory results, and the failed-sample explanation. Physical
WP1292 startup results remain pending; this measurement does not diagnose the
hardware freeze or establish gameplay frame rate.
