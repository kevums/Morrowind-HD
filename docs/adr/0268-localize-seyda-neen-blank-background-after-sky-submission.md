# ADR 0268: Localize the Seyda Neen blank background after sky submission

## Decision

Treat the remaining blank Seyda Neen background as a native sky raster/output
survival problem, not as missing world content, disabled sky lifecycle, failed
OSG traversal, failed sky lowering, or a missing RSX submission.

Keep the accepted WP1103 production renderer unchanged. The next bounded
diagnostic must measure the atmosphere pass-0 triangle/raster contract and its
immediate framebuffer contribution at the WP1103 panorama camera. It must not
change sky routing, shaders, blend/depth/cull state, terrain rendering, or the
main display format.

## Evidence

WP1104 reuses the exact WP1103 EBOOT SHA-256
`31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1`
and differs from that stage only by nine release-disabled trace sentinels. It
loads only `Morrowind.esm` and captures the canonical Seyda Neen panorama with
production textured LAND, buildings, the dock, and an NPC still visible.

At the exterior boundary, the sky is created and enabled. Across the run,
1,913 render-bin invocations contain sky leaves; 1,912 accept all three sky
leaves and issue three native sky draws. The one initial rejection is the
known unsupported pass-1 leaf. Exact pass-0 atmosphere and pass-2 cloud leaf
contracts reach the native backend, and both submissions return success. A
late transform census also records 25 submitted sky transforms, including
repeated pass-0 and pass-2 traversal immediately before the panorama capture.

The final panorama nevertheless retains dominant RGB `(245,235,224)` over
51,420 pixels. That is the exact dominant clear/background value from WP1001's
sky-suppressed control. WP1001's enabled atmosphere produced dominant RGB
`(206,227,255)`, so the WP1104 frame does not contain the previously proved
atmosphere background contribution.

The cloud census still reports zero CPU raster candidates under the source
back-face cull state. Earlier WP1005-WP1017 evidence already showed that this
CPU candidate classification is not sufficient to select a production cull
repair and that ordinary cloud contribution depends on later RSX state
ordering. Do not resurrect the rejected front-face-only or cull-disable-only
repairs.

## Remaining boundary

The nine exhaustive text traces reduce average RPCS3 simulation speed to about
33.66 FPS and the later character-creation wrapper reaches its timeout. The
target exterior panorama is captured before that timeout, the final cumulative
class-choice gate remains true, and there are zero fatal, CELL ENOMEM, or
`std::bad_alloc` records. This trace-heavy iteration is diagnostic evidence,
not a production performance result.

RPCS3 remains implementation evidence only. Kevin's physical observation is
still limited to cabin or wooden-door geometry. No WP1104 hardware package is
created or requested. Foliage, broad-world coverage, and the physical
single-player start-to-visible-world gate remain open. TES3MP remains
separately open and deprioritized.
