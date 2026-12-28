# ADR 0159: Disprove orthographic terrain causality

## Status

Accepted for WP-980.

## Context

WP-979 found 98 terrain submissions under two orthographic projections that
matched the previously unmatched post-door WorldLit projection groups. It also
found six perspective terrain-base submissions. The census did not establish
camera ownership or causality, so a narrow A/B was required before changing
the production renderer.

## Decision

Add release-disabled sentinel
`wp980-orthographic-terrain-guard.enabled`. When enabled, suppress only
TerrainBase and TerrainBlend packets whose projection is orthographic after
packet construction but before `mBackend.submit`. Retain every perspective
terrain packet and every ordinary WorldLit packet. Record each unique terrain
decision in a bounded durable trace and publish aggregate counters. Do not add
a diagnostic draw or shader submission.

Do not adopt this suppression in production unless the independent frame
repairs or materially changes the malformed exterior.

## Evidence

Accepted RPCS3 evidence
`reports/runtime/wp980-orthographic-terrain-guard-rpcs3-0001` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin”
to Azura's Coast `(16,4)` and retains eighteen post-transition world draws.
There are no fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostics.

The guard records exactly 104 stable terrain candidates. It suppresses all 98
orthographic records: thirty-two TerrainBase and sixty-six TerrainBlend. It
retains six perspective TerrainBase records and no perspective TerrainBlend
record. The stable draw, geometry, and projection identity exactly matches
WP-979. Process-local mesh and primitive addresses are intentionally excluded
from that comparison. Matrix hashes match for the first 101 records; the final
three post-door perspective views reflect the later capture instant.

The linked ELF retains PS3 OSABI `0x66` and the canonical 640-import table. The
independent frame differs from WP-979 by 1,332 pixels at maximum channel delta
one, retains exactly 659,072 dark pixels, and changes zero pixels in the dark
mask. Visual inspection still shows the detached and stretched shipwreck,
cabin wood, and rock geometry over cream sky and black lower terrain.

## Consequences

The two orthographic terrain groups do not cause the malformed silhouette.
The suppression is rejected as a production change; the sentinel remains a
diagnostic-only path.

WP-971's 128-record ordinary-boundary ceiling filled before it could capture
post-door perspective ordinary WorldLit draws. WP-981 will therefore add a
dedicated, observation-only census for successful perspective WorldLit
submissions, distinguishing cabin and exterior records and preserving an
independent frame.

This decision does not prove correct exterior rendering, physical PS3
operation, or TES3MP hardware operation. No WP-980 hardware package or
hardware-test request exists. WP-955 v1.84 remains the pending single-player
physical image, and the TES3MP physical start-to-visible-world gate remains
separately open over the shared engine plus its additional session/network
layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.
