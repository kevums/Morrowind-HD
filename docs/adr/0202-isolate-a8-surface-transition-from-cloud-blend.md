# ADR 0202: Isolate the A8 surface transition from the cloud blend draw

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1023
- Production behavior changed: no

## Context

WP1020 established that the exact production source-alpha cloud draw on the
ordinary `X8R8G8B8` main surface produces no material result. WP1022 then
proved that unmodified production `sky_fpo` writes a material, full-range alpha
plane when the same storage is exposed as `A8R8G8B8`.

WP1023 held the packet, storage, fragment program, texture, blend equation and
factors, depth state, culling, and scissor constant. It executed duplicate X8
draws, rebound only the color format to A8, and executed duplicate A8 draws.

## Decision

Accept WP1023 run 0001 as evidence that the surface-format transition is
causal for a material framebuffer change, but not as proof of correct alpha
blending.

Each X8 draw changes the same 5,347 pixels by one level. The first draw after
the A8 rebind changes 350,055 pixels, but the second A8 draw immediately
returns to the same 5,347-pixel, one-level mask. Moreover, the first A8 result
strongly disagrees with the standard source-alpha reference derived from the
accepted aligned WP1019 inputs: only 30,551 aligned pixels are exact, mean
absolute channel error is 42.23, and the maximum error is 246.

The current capture sequence does not observe the framebuffer between the A8
rebind and its first draw. Therefore the 350,055-pixel change cannot be
assigned to the draw rather than an RPCS3 surface-cache reformat, reinterpret,
or import effect.

## Consequence

WP1024 must capture after each same-storage format rebind before issuing a draw:
X8 pre, A8 rebind-only, A8 draw, A8 repeat draw, and X8 rebind-only. This will
separate format-transition effects from actual draw effects before any
production repair is selected.

This remains emulator-only implementation evidence. No hardware package or
test is requested. Single-player and TES3MP retain separate physical
start-to-visible-world gates over shared engine and renderer infrastructure.
