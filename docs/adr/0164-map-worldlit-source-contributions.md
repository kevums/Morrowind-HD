# ADR 0164: Map ordinary WorldLit source contributions before another repair

- Status: accepted RPCS3 diagnostic evidence
- Date: 2026-08-25
- Work package: WP-985
- Supersedes no production behavior

## Context

WP-984 proved with an asymmetric native raster anchor that the ordinary
WorldLit path consumes `projection * modelView` in the intended column-vector
convention. The CPU product and all four RSX upload rows were bit-identical,
and the predicted anchor was the only candidate covered by native magenta
pixels. The same RPCS3 frame still contained detached or stretched wood and
rock geometry over a largely black lower region. A simple transpose or matrix
multiplication-order change is therefore not a supported repair.

The next question is narrower: which exact ordinary perspective WorldLit
source submissions contribute which native pixels, and do their native bounds
agree with CPU homogeneous clipping? Source identities must be observed before
another suppression or mutation experiment.

## Decision

Add a release-disabled
`/app_home/openmw/wp985-contribution-atlas.enabled` diagnostic. Wait for the
existing two-cycle post-door camera route to complete. Submit every qualifying
ordinary draw normally, then retain at most one frame's current perspective
WorldLit packets. The source scene remains present and unchanged.

At bridge finish, copy each retained packet and re-submit its exact geometry,
index range, model-view, projection, and production `world_lit` vertex program
into a unique 160 by 90 tile in an 8 by 8 atlas. Pair it with the constant
magenta fragment program and disable depth, blending, alpha test, and culling
only for the diagnostic copies. Trace source sequence, traversal, mesh,
primitive, geometry handle, triangle count, shader reflection, and native
submission state.

Replay an epoch-tagged atlas after every qualifying source frame until the
WP-961 door-readback marker is actually written. Overwrite the trace and ready
marker with the latest complete epoch, and stop replay immediately after
readback. This makes the captured trace, native submissions, and pixels belong
to the final pre-readback frame even when controller-driven camera work causes
an intervening redraw. This replay rule is the v3 diagnostic contract.

Independently transform the same referenced CPU positions by
`projection * modelView`, clip every triangle against left, right, bottom, top,
near, and far homogeneous planes, and predict top-origin pixel bounds. RSX
viewports use bottom-origin rows, so trace both `tile_y` and
`raster_tile_y = 720 - tile_y - tile_height`. Delay the post-door readback until
the atlas ready marker exists. A formal verifier must require every visible CPU
entry to produce exact magenta inside its conservative CPU-projected bounds,
every invisible entry to remain empty, and every CPU/native ordinal and
geometry submission to match. It records four-edge closeness separately: thin
or degenerate triangles need not rasterize every projected outer extremum.

Capacity is fail-closed. Track observed and retained counts separately and do
not write the ready marker if more than 64 qualifying draws are observed.

## Rejected and interrupted iterations

`reports/runtime/wp985-contribution-atlas-rpcs3-0001` completed the ordinary
RPCS3 route without fatal or allocation diagnostics, but its atlas is rejected
as evidence. It saturated its 32-entry capacity without an independent
observed counter, so absence of later source sequences was unknowable. Its CPU
trace also expressed row bounds as though the RSX viewport origin were at the
top. Native pixels demonstrated the vertical
mirror: ordinals 0 through 7 appeared in the bottom raster row while ordinals
24 through 31 appeared at the top. The run is useful only as implementation
feedback and regression input.

The hash-locked forensic verifier preserves that narrow value without accepting
the atlas as complete. All 28 CPU-visible entries contain exact magenta whose
native bounds match `720 - tile_y - tile_height` within two pixels; none match
the legacy Y interpretation. All four CPU-invisible entries remain empty.

The corrected v2 implementation expands to 64 entries, makes overflow fail
closed, uses eight 90-pixel rows, and traces the corrected raster row. Its
first attempted run, `wp985-contribution-atlas-rpcs3-0002`, was interrupted
before any result, trace, or ready marker was captured so RPCS3 could yield
screen and processor resources to a concurrent Fallout PCSX2 test. It is not
an OpenMW failure and is not accepted evidence. No automatic retry is allowed
while the other emulator owns those resources.

`reports/runtime/wp985-contribution-atlas-rpcs3-0003` completed the ordinary
route with 18 observed, retained, and submitted entries and exact CPU/native
submission contracts, but the frame contained zero magenta pixels. TTY order
isolates capture timing: atlas submissions occurred at lines 562 through 579,
the final controller-driven camera change and ordinary source redraw followed
at lines 580 through 619, and readback occurred at line 621. The one-shot atlas
was overwritten before capture. This rejects one-shot completion, not the
geometry, index, MVP, clipping, or native submission contracts. Epoch replay
until the readback marker is the bounded correction.

## Accepted evidence and consequences

`reports/runtime/wp985-contribution-atlas-rpcs3-0004` is the accepted v3 run.
The ordinary cabin-door route reached Azura's Coast (16,4), completed both POV
cycles, submitted 18 post-transition world draws, and produced no fatal,
`CELL_ENOMEM`, or `std::bad_alloc` diagnostic. The epoch-1 atlas retained,
observed, and submitted 51 identities. Forty-five CPU-visible identities all
produced exact magenta inside their CPU-projected bounds; all six CPU-invisible
identities were empty. The readback contains 27,063 exact magenta pixels. The
formal verifier passes all eight hash-locked stage, image, route, trace,
submission, raster, and readback checks. Forty-two visible identities also
match all four projected outer edges within two pixels; the remaining three
are contained but do not rasterize every sparse projected extremum.

WP-985 therefore proves that the captured production geometry, indices, MVP,
and `world_lit` vertex path reach the native raster, and it provides a ranked
identity list. It does not assign semantic mesh names and does not repair the
malformed exterior. WP-986 may now use the ranked contributors for one bounded
full-frame identity-color or suppression A/B. Coverage alone must not be
treated as semantic identity.

This diagnostic changes no release or hardware package. It is RPCS3
implementation work, not physical PS3 proof. Single-player and TES3MP retain
separate physical start-to-visible-world gates over their shared OpenMW
engine, RSX, input, display, and content implementation; TES3MP additionally
retains its session/network layer. WP-955 v1.84 remains the sole pending
hardware target. CECHA/B remains deferred.
