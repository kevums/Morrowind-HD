# ADR 0120: Revalidate the production WorldLit fragment path

## Context

WP927 selected a branch-free native WorldLit primary vertex program and proved
its `COLOR0` output through the small `ui_textured` fragment. The complete
native pair still lacked a controlled visible result because WP907's earlier
known-triangle run used the dynamic WorldLit vertex program and rasterized the
triangle black. That older result could not attribute the black color to the
vertex or fragment half of the production pair.

The WP907 stage already provides the necessary fragment control. It replaces
owner-world geometry with one indexed triangle, forces identity bounds and
diagnostic raster/material/white-texture state, and does not set WP909's
constant-fragment or WP910's UI-fragment override. With the exact WP927 image,
that stage therefore selects `world_lit_branch_free_primary.vcg` and the normal
`world_lit.fcg` path without another renderer mutation.

## Decision

Reuse the WP907 sentinel set with the exact WP927 EBOOT. Require stage metadata
to identify `world_lit_branch_free_primary` as the native vertex program and
`world_lit` as the production fragment program, reject the UI-fragment
override, and verify the EBOOT SHA-256 before launching RPCS3.

Require a visible result. Black and eliminated triangle classifications that
were useful to WP907's localization work are failures for WP928. Compare the
captured production-fragment frame with both controls:

- WP927's branch-free vertex plus UI-fragment frame is the predicted magenta
  reference for the controlled white texture, disabled alpha rejection,
  disabled shadow contribution, zero fog contribution, and zero specular.
- WP907's dynamic vertex plus production-fragment frame is the black control.

The production frame may differ from the UI reference only inside the exact
known-triangle mask, and it must replace the dynamic control at every pixel in
that mask with no outside changes. Record whether the production frame is
fully byte-identical to the predicted UI reference.

## Evidence

The canonical `world_lit.fcg` source is 2,108 bytes with SHA-256
`3cb90d0fd1923da816fee58357dfd6d29bbd145a668230182e214c805385ff40`.
The pinned `cgc 3.1.0013` compiler produces a 2,608-byte fragment program with
SHA-256
`db73cb70295f3efd00f0c39f621f4c3e981acd77f426a2fc5d397d2061755b44`.
Its 4,192-byte dump has SHA-256
`3bbeeff2d122087fcbb6e6a4397e401522b1cdcbb9678ad4620e34bb164d05bc`,
contains 75 instructions, uses two full and two half registers, reflects the
diffuse and three shadow samplers, and reflects all eleven production fragment
constants.

The accepted static-interpreter run is
`reports/runtime/wp928-owned-goty-single-player-worldlit-production-fragment-rpcs3-0001`.
It completed in 350.102 seconds, remained alive through the 300-second grace
period, reported zero fatal lines, and submitted seven controlled triangle
draws from one geometry upload. Its log contains no vertex-program abort,
fragment-program failure, or FIFO failure.

The 1280x720 present frame SHA-256 is
`637e138792d5d40fc6b53ed5336705e913ebdecf8974d4123409558c6113a4bd`.
It is byte-identical to WP927's predicted UI-fragment reference and contains
28,688 exact-magenta interior or coverage-edge pixels. Compared with WP907's
dynamic-vertex/production-fragment black frame, all 28,720 known-triangle
pixels differ and zero pixels outside the exact triangle differ. The comparison
is classified as
`production_fragment_matches_ui_reference_and_replaces_dynamic_black`.

## Consequences and boundary

The controlled native WorldLit pair now has visible RPCS3 implementation
evidence. For the tested constants, the production diffuse sample, primary and
secondary varyings, alpha expression, disabled shadow contribution, ambient
floor, and fog expression preserve the predicted magenta result. The
production fragment is no longer an open explanation for the earlier black
known triangle.

The visual result is intentionally equivalent to the UI-fragment reference, so
it does not independently prove UI-to-world program or fragment-constant cache
invalidation. It also does not separately exercise enabled alpha rejection,
enabled shadow contribution, nonzero fog, arbitrary scene textures, or real
owner-world material state. A distinct predicted production-fragment color is
the next controlled cache/state gate before returning to ordinary owner-world
recovery. Point-light specular remains open.

This is RPCS3 implementation evidence only. It does not show ordinary
single-player geometry, and neither single-player nor TES3MP has displayed
in-game geometry on physical PS3. No WP928 hardware package or request is
created; frozen WP891 v1.71 remains the only pending physical target, and
CECHA/B remains deferred.
