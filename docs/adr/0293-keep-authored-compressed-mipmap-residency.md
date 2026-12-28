# ADR 0293: Keep authored compressed mipmap residency

- Status: Accepted
- Date: 2026-08-30
- Work package: WP-1129

## Context

WP1129 introduced native DXT1, DXT23, and DXT45 residency so the PS3 did not have to expand every authored DDS texture to a single ARGB level. The first full-image builds then regressed to a nearly blank frame. This happened during the Codex application update/restart window, but the repository, branch, content junction, and committed WP1128 checkpoint were intact.

The failure was reproduced in RPCS3. The first cabin leaf reached resource lowering, its compressed texture was rejected, and the render-bin extraction stopped at that leaf: one leaf visited, zero world submissions, zero resident textures, and only 106 nonblack pixels in the later exterior readback. The production RSX upload validator still required `nativeMipLevels == 1` and an ARGB-sized pitch even though the lowering layer now emitted compressed multi-mip plans. This was a renderer integration regression, not lost source or content.

## Decision

Accept compressed multi-mip layouts in the production RSX texture uploader and retain the authored compressed encoding through lowering, capture/replay, residency, and sampling. Preserve a bounded ARGB retry if a compressed production upload fails. Force MyGUI textures to one ARGB level because its staging path deliberately decodes source data into ARGB.

Keep a dedicated native RSX probe for DXT1, DXT23, and DXT45 byte order and three-level mip selection. Also validate the five real marsh DDS fixtures through the real OSG loader and native writer rather than relying only on synthetic blocks.

## Verification

The dedicated RPCS3 probe presents three frames and samples red, green, and blue from successive mip levels for all three compressed formats. All five real DDS corpus entries lower and write successfully. All 33 compiled host tests pass, including the ARGB fallback and compressed-UI regressions.

The repaired full OpenMW image reaches the ordinary single-player New Game route and the Seyda Neen exterior with no fatal or native-UI rejection. Cabin traversal returns to 469 leaves and 469 native submissions. The later exterior readback contains 920,848 nonblack pixels and 690,717 nonblack pixels in the world region, closely matching WP1128's 920,514 and 690,390. Interior resident texture memory falls from 6,410,240 bytes to 1,557,120 bytes, a 75.71% reduction. The inherited runner's sparse first door-transition readback is not a regression; WP1128 produces the same early transitional capture, while the later steady exterior frame is populated.

## Consequences

WP1129 removes the accidental blank-world regression and materially lowers texture residency without lowering the 3072-unit view-distance profile. Exact backend rejection-stage traces and the ARGB fallback remain available for defensive diagnosis.

This is RPCS3 implementation evidence only. No hardware package is created or requested, and neither the single-player nor TES3MP physical start-to-visible-world gate is complete. The pale far horizon and fragmented distant canopy/rigging remain separate renderer gaps.
