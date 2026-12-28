# WP1408: resolve live uniforms once per world leaf

WP1408 prepares a renderer optimization on top of the exact WP1406 candidate
tested by WP1407. The renderer currently repeats an inherited StateSet search
for each fixed uniform name used by bindings, lighting and stereo routing.
The candidate collects the 18 relevant selections once for each render leaf,
then reads values from the selected live Uniform objects.

The table is local to `resolveLeaf`, created after particle preparation and
discarded on return. It does not retain selections across leaves or frames.
The live StateSet lists remain the source of truth, preserving ON/OFF,
OVERRIDE/PROTECTED, replacement and removal behavior. Unknown query names and
queries against a different State use the original resolver. A dense-list
preflight also selects the original resolver when the stack averages more
than 48 uniform entries per StateSet.

The change leaves the render-leaf acceptance, scene visibility, draw packets,
geometry, material values, texture routes and eye sequencing in place. The
prepared CPP is derived from the retained WP1367 renderer source used by the
WP1368 object still present in WP1406, not the older parked ROOT source.
The optional lookup argument is forwarded through the seven hot leaf calls
and the lighting helpers; diagnostic/standalone queries keep their default
live lookup. The source transformation reverses to the exact retained input.

## Current runtime evidence motivating the change

`reports/renderer/wp1408-menu-leaf-cost-v1.json` joins the already closed WP1407
candidate timing records. It does not launch or inspect a live emulator.
Every leaf-phase row has zero active scopes and an exact phase sum. Mono has
one callback per accepted frame; frame-packed has two, summed per frame.

The mono median leaf count is 246 before, during and after inventory. In the
57 accepted menu frames, binding and lighting medians are 15.654 and 17.788 ms.
Their summed wall times are 40.52% of leaf time; the equivalent frame-packed
share is 41.47%. These inclusive phases contain more than uniform lookup, so
these numbers do not establish the cost or savings of this change alone.

## Host checks and preserved revisions

The host test uses the exact original resolver and candidate table/resolver
bodies extracted from the prepared source, linked to the pinned real OSG.
It passes 73,728 presence/ON/OVERRIDE/PROTECTED combinations across all 18 names,
1,152 mixed-name cases, live value edits, next-leaf pointer/type replacements,
removals, missing names, wrong-state/unknown-name fallbacks and dense fallback.
A negative control confirms OSG's accumulated uniform map misses insertion
into an already pushed StateSet; directly using that map would be incorrect.

ASan/UBSan checks pass. Leak detection is disabled; no leak-safety claim is made.
The 18 expected OSG wrong-type messages in each execution come from deliberately
requesting a float from an integer Uniform. A host allocation probe sees zero
allocations across 1,000 tables/18,000 queries. The table occupies 152 bytes on
the host; this is not a measured PPU stack size.

The first compile failed because the pinned OSG State stack accessor lacks a
const overload. V2 uses a non-const State reference without mutating the State.
V1 source, tool, transcript and failure record are preserved. V2 passes the
semantic checks, but its synthetic benchmark exposed slower dense scans. V3
adds the bounded preflight/fallback and passes the same checks plus a direct
test that dense data selects the original lookup. V2 remains preserved.

The final synthetic benchmark performs 2,000 table/query groups for each of
three stack depths and three unrelated-uniform counts, with three repetitions
and alternating control/candidate execution order. Median candidate times are
lower in all nine measured groups, with considerable host timing variation.
For 0/16 extra names per StateSet, observed reductions range from 36.64% to
91.21%; dense cases take the fallback. These are synthetic host lookup results,
not an in-game improvement or physical PS3 FPS claim.

Host audit: `reports/renderer/wp1408-uniform-batch-host-review-v1.json`.
Candidate source: `artifacts/diagnostics/wp1408-leaf-uniform-batch-source-v3`.
Review patch: `overlays/openmw-0.51.0/wp1408-ps3-leaf-uniform-batch-v3.patch`.

## Native status

The corrected native wrapper reproduces the exact current OsgRenderLeafBridge
object, compiles the candidate, and reports restoration of source and protected
inputs. The other 44 selected native objects remain retained. Independent
post-build review passes across 7,120 files: the control object matches, the
candidate changes only the intended CPP dependency, and protected inputs are
restored. All other selected unit records and object hashes match the baseline.

Control object SHA-256:
`b2735fde68a7d764a56dc9787cc767dfd1cb7ddd785ddd9523855af7dee71b89`.
Candidate object SHA-256:
`2aae308ecec958211eba882353f41a9bb5d9ac826482cebdf0e206a5ec17c376`.
Build record:
`artifacts/diagnostics/wp1408-leaf-uniform-batch-native-objects-v2/compiler-result.json`.
Independent review: `reports/renderer/wp1408-uniform-batch-native-review-v1.json`.

The first native wrapper imported a Path-only digest helper despite inherited
calls passing strings. It stopped before compilation or the source transaction;
its output directory is empty. V2 restores the original string/Path-compatible
helper. That failed attempt, transcript and one-line correction remain recorded.

Linking and runtime comparison remain required before accepting this optimization
for a hardware update. WP1405 v2.50 remains the delivered hardware package;
the New Game/stereo freezes and full original port goal remain unresolved.

Table construction is charged to the existing binding timing phase. The next
runtime comparison must assess combined binding/lighting/view work, world and
frame totals, and equal draw/route counts; a smaller lighting bucket alone
would not establish a gain. Inventory, preview, world recovery, stereo and
first-person paths need runtime checks with the linked candidate.
