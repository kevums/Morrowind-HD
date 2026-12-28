# ADR 0294: Promote the 4096-unit view after compressed residency

- Status: Accepted
- Date: 2026-08-30
- Work package: WP-1130

## Context

WP1128 promoted a 3072-unit PS3 view and rejected 4096 because the earlier uncompressed renderer had lower capture headroom and the farther tree appeared fragmented. WP1129 subsequently retained authored compressed mip chains on RSX, reducing cabin texture residency from about 6.41 MiB to about 1.56 MiB while restoring the full world draw list.

WP1130 therefore repeated the 3072/4096 comparison with the exact same WP1129 EBOOT, content, controller route, panorama point, and RPCS3 configuration. Only `Camera/viewing distance` changed.

## Decision

Use `viewing distance = 4096` as the future PS3 boot-floor default.

The matched 4096 frame changes 493,947 pixels, reduces pale pixels from 63,754 to 51,902, and reduces lower-half pale pixels from 24,413 to 16,441. The large Bitter Coast tree changes from disconnected far-plane fragments into a connected trunk and branch structure, and the bright horizontal ground cutoff streaks visible at 3072 are absent.

The 4096 capture has 9,740,288 bytes available versus 9,609,216 at 3072 and preserves the 8 MiB activation floor without memory blocking. Simulated FPS is 40.33 versus 40.25. Terminal office memory is 5,283,840 versus 5,545,984 bytes, a 256 KiB difference within allocator granularity; both profiles already enter the same late streaming-pressure policy and defer audio work below the 8 MiB floor. The wider camera setting does not create that shared late-session deficit.

## Verification

The formal verifier passes all 20 checks. Both runs use EBOOT `33136ca11910218cd2cb42fc489d882c6361cdaca7635356452c1054cdedde0d`, submit all 469 cabin leaves, produce populated 1280x720 exterior frames, and report no fatal line, `CELL_ENOMEM`, `std::bad_alloc`, native-UI rejection, or compressed-upload rejection.

## Consequences

The ordinary PS3 profile shows materially more connected scenery without a measurable frame-rate or capture-memory regression. The pale horizon is reduced but remains, 77 terrain-blend leaves are still rejected, and the current panorama has no native sky-bin leaves. Late streaming memory and its audio deferrals also remain open.

This is RPCS3 implementation evidence only. No hardware package is created or requested, and neither the single-player nor TES3MP physical start-to-visible-world gate is complete.
