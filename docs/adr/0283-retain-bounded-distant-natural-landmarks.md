# ADR 0283: Retain bounded distant natural landmarks

## Decision

Accept the sentinel-gated WP1119 tree-and-rock tier as the next bounded
diagnostic successor to WP1118. Preserve the ordinary 2,048-unit mixed-detail
radius and the WP1118 structure-only tier. A separate same-EBOOT mode may also
retain `flora_bc_tree_*` and `terrain_rock_*` statics to 4,096 units, with a
4,608-unit retirement radius, target of 160 residents, eight activations per
update, and an 8 MiB memory floor.

Do not admit small flora, mushrooms, grass, clutter, furniture, lights, or
actors at the extended radius. Do not promote this diagnostic to a hardware
package or claim that the remaining broad-world visual gap is closed.

## Evidence

The accepted-for-analysis same-EBOOT RPCS3 pair is:

- `reports/runtime/wp1119-base-morrowind-natural-landmark-control-v2-rpcs3-0001`
- `reports/runtime/wp1119-base-morrowind-natural-landmark-tier-v2-rpcs3-0001`

Both runs use EBOOT SHA-256
`2657b8baf96adb68b79e817bc29928a8c6a58b9144196e9aa6d6975d6fa186ff`,
load `Morrowind.esm`, reach the native world and 1280x720 panorama capture, and
report zero fatal, Cell ENOMEM, or `std::bad_alloc` events. They were stopped
after the durable class-choice marker rather than requiring a peaceful app
exit, matching the established diagnostic evidence protocol.

The structure control records 82 trace activations beyond 2,048 units and no
natural landmarks. The refined run records 129, including 44 bounded natural
landmarks: six Bitter Coast trees and 38 terrain rocks. Both retain
`ex_nord_house_01`, and neither admits a forbidden distant reference. The
control/refined minimum available memory readings are 15,245,312 and
14,852,096 bytes. Average simulated frame rates are 37.50 and 36.82 FPS, a
-0.67 FPS paired delta.

The panorama viewpoint contains substantial native Seyda Neen geometry in
both modes, but the added distant trees and rocks are largely occluded from
that bridge view. Therefore WP1119 validates residency and its bounded cost;
it does not establish a visible closure of the broader landscape/foliage gap.

## Record classification correction

WP1119 v1 incorrectly assumed `flora_bc_tree_*` records were containers. A
direct read of the owned `Morrowind.esm` established that representative
Bitter Coast tree and terrain-rock IDs are `STAT` records. V1 was rejected;
v2 routes both prefixes only through the static-record branch and observes six
distant tree activations.

## Binary-shape guard

Adding a new mode or helper descriptor repeatedly grew the PPC64 `.opd`
section by 24 bytes and caused malformed multi-million-function RPCS3 compile
batches, reproducing the earlier grey-screen class. The final implementation
reuses the existing two sentinel modes, retains raw OpenMW SHA-256
`2ee4806b0ad8311b4b8a4d409db9fbb41b6153364e7c141e01222d7afb7c79e9`,
and preserves the known-good `.opd` size `0x280578` with zero unsafe extra
function descriptors. The Codex/app restart neither changed nor corrupted the
repository; the rejected executable's compiler-generated binary shape was the
cause.

## Evidence boundary

This is RPCS3 implementation evidence only. The single-player
start-to-visible-world gate, complete exterior rendering, and physical PS3
behavior remain open. TES3MP-specific work remains parked and its separate
start-to-visible-world gate remains open. No WP1119 hardware package is
created or requested.
