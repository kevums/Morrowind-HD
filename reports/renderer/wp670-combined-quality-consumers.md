# WP-670 combined-load quality consumers

WP-670 turns all three WP-665 optional-effect directives into production
controls. Full, protect-gameplay, and minimum-effects tiers admit 3/2/1 shadow
cascades, retain 100/75/50 percent of terrain chunk view distance, and allow or
bypass the presentation filter as already established by WP-665. Every tier
continues to preserve Move tracking, the two tracked hands, both stereo eyes,
and fixed UI.

The OSG bridge asks the RSX frame graph for shadow admission after it identifies
a cascade and before it begins the native pass. A suppressed far cascade emits
no RSX caster draws and has no begin/end pass. The later world draw still asks
for all three bindings; the existing ensure path publishes a cleared neutral
texture for an omitted cascade. This keeps the fixed three-cascade shader and
matrix contract intact. The OSG bin is still extracted, so WP-670 reduces native
GPU work but does not claim that all CPU-side shadow extraction is eliminated.

The PSL1GHT OpenMW overlay adds a terrain-only scale to `RenderingManager`. It
updates existing and future `Terrain::World` instances after the engine's FOV
compensation, is bounded to 0.5 through 1.0, and returns to 1.0 outside the
running game state. It does not shorten the camera far plane or fog, and does
not shed objects, actors, input, hands, stereo, or UI.

Verification passes 24/24 host release tests, 27/27 OSG-host tests, 24/24
ASan/UBSan tests, 221/221 renderer/evidence tests, and 22/22 content tests. The
exact WP-670 source snapshot links as a 979,533,920-byte GCC 13 Cell
OpenMW ELF with a 51,536-byte GOT and 14,000 bytes of single-TOC margin. Its
symbols include the terrain setter, OpenMW quality updater, and RSX shadow
admission method.

A focused RPCS3 0.0.42 probe first forces three 40-ms interval misses, reaches
the protect-gameplay tier, and verifies cascade 0/1 admission plus cascade 2
suppression on the real Cell consumer. It then clears telemetry and runs four
ordinary production 1920x1080/30 frames. The run reports
`quality_consumer=1`, three complete intervals, zero cadence misses, and exact
1280x720 restoration.

This is source, Cell-link, and bounded emulator evidence. RPCS3 supplies neither
physical PS Eye/two-Move tracking nor physical HDMI frame packing, and the
forced admission check is not a rendered-image quality test. No WP-670 game
package was created. WP-660 v1.18 remains the hardware checkpoint; its required
fallback is `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`. The dedicated
WP625 handoff file remains optional.
