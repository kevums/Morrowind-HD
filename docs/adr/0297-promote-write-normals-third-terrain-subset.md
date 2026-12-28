# ADR 0297: Promote the write-normals third-terrain subset

## Status

Accepted for the RPCS3-tested PS3 single-player image; physical PS3 validation remains open.

## Context

WP1132 showed that enabling every third terrain-blend layer adds 14 submissions but creates two saturated 64-pixel horizontal sky streaks. WP1133 therefore retained only the first two layers (54 of 77 blend submissions).

WP1134 added a fail-closed same-executable selector for the two program classes present in the third layer. The exact program class adds 6 submissions and the write-normals alias adds 8. Each class produces zero streak pixels when enabled alone. Enabling both reproduces all 14 submissions and all 128 streak pixels, so the fault is an interaction between the classes rather than corruption of either program in isolation.

## Decision

Promote only the write-normals program class for third-layer terrain. It is the larger independently safe subset, reaching 62 of 77 terrain-blend submissions with a populated late exterior frame and no fatal or allocation failure. Keep the exact third-layer class and all fourth-or-deeper layers fail-closed.

The pale far horizon is not resolved by this change. It remains a separate surface/sky coverage gap.

## Evidence boundary

The result is RPCS3 implementation evidence. It is not proof of a visible world on physical PS3, and it says nothing about the separate TES3MP start-to-visible-world gate.
