# ADR 0182: Bound the submitted cloud contract before raster repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1003
- Production behavior changed: no

## Context

WP1002 proved that pass 0 atmosphere accounts for the stable blue background
pixels while the successfully submitted pass 2 cloud draw changes none of those
background pixels. The unresolved causes included an empty or transparent
source image, zero vertex alpha, invalid UVs, complete clip rejection, and
later raster/compositing behavior.

## Decision

Add a release-disabled `wp1003-cloud-contract.enabled` sentinel. After the
validated pass 2 packet returns success from the native backend, capture one
bounded record containing source texture alpha distribution, vertex color alpha
distribution, source and texture-matrix UV bounds, clip/NDC coverage, and the
number of triangles that survive homogeneous clipping. Do not change shader,
raster, depth, blend, content, camera, or collision behavior.

## Result

The full Cell image retains all 640 imports, all 33 host tests pass, and the
formal verifier passes 10/10 gates. The owned cabin-to-exterior route reaches
grid `(16,4)`, submits sky passes 0 and 2, presents 11 post-transition world
draws, and records no fatal or Cell ENOMEM line.

The 512x512 BGRA8 cloud image contains 230797 nonzero-alpha texels and only
31347 zero-alpha texels. Its alpha range is 0 through 255. Forty-nine of 65
vertices have nonzero alpha, the source and transformed UV ranges are finite
and non-degenerate, and 21 of 112 triangles intersect the visible clip region.
The clipped coverage spans the full NDC width and reaches the top edge.

## Consequence

The absent cloud background pixels are not explained by a fully transparent
texture, all-zero vertex alpha, invalid UV bounds, complete clip rejection, or
failure to reach the post-backend success boundary. The next independently
testable gap is raster acceptance: resolved cull/front-winding state and the
winding plus alpha support of every clip-surviving triangle.

RPCS3 remains implementation evidence only. WP1003 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.
