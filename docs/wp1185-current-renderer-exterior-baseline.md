# WP1185 exact-current exterior baseline

WP1185 captures the renderer shipped by the WP1184 hardware update without
changing its EBOOT or production renderer gates. The accepted RPCS3 run is:

- evidence: `reports/runtime/wp1185-current-renderer-exterior-rpcs3-0007`
- EBOOT SHA-256:
  `4b111e5f449abe9be9814798f13185ca47e99804bd685a20a1f420d54083dd1f`
- framebuffer: 1280x720, 914,457 non-black pixels, 689,264 non-black world
  pixels, image hash `10f0a971a8ca0c77`
- destination: Azura's Coast Region (16, 4), reached from the ordinary title
  menu Load dialog and normal hatch activation
- fatal lines, Cell ENOMEM lines, and native draw rejects: zero

## Result

The land-only-water regression is closed in the packaged image. The captured
frame contains textured terrain, the bounded animated water surface, nearby
and horizon geometry, fog-gradient background, and ordinary HUD/UI.

The exterior census submitted all 36 terrain-base leaves and all 71 terrain-blend leaves
with zero rejects. The current cell registered 20
resident references and 94 dormant references. The eight neighboring terrain
cells loaded, while their ordinary object references remained dormant under
the release-default 2,048-unit mixed-detail residency radius.

Water is correct for the current bounded policy: alpha blending is enabled,
depth writes are disabled, the surface texture animation is retained, and the
native `world_lit` program supplies linear fog. Reflection, refraction, and
ripple render targets remain intentionally disabled. This is an optimized
fallback, not desktop-equivalent water.

## Next bounded comparison

Do not add another fog implementation or re-enable full reflection/refraction
render targets from this baseline. The next useful A/B is the current WP1120
natural-control mode selected by the historical WP1118 sentinel. It preserves
the 2,048-unit mixed-detail radius, admits structures, non-marker doors,
Bitter Coast trees, and terrain rocks out to 4,096 units, retires them at
4,608 units, and requires 12 MiB available before a distant activation. It
excludes actors, furniture, lights, small flora, ground cover, and Nordic rock
clutter. This wording follows the semantics compiled into the WP1182/WP1184
EBOOT; the earlier WP1118 structure-only description was superseded by WP1119
and WP1120 without changing the compatibility sentinel name.

WP1185 is RPCS3 evidence only. Physical PS3 water quality, distant residency,
and performance remain open until the WP1184 package is exercised on hardware.
