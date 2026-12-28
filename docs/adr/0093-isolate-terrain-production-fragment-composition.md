# ADR 0093: Isolate terrain production-fragment composition

## Decision

Treat decoded terrain pixels, native texture upload, RSX sampling, and terrain
UV interpolation as working. WP1102 runs three mutually exclusive modes from
one EBOOT: five fixed texture coordinates, the normal interpolated terrain UV
without lighting or fog, and the production terrain fragment with a known
opaque white texture.

The fixed-coordinate mode produces visible olive/brown LAND. The interpolated
mode produces the expected grass and soil pattern across the LAND surface. The
production fragment remains black even with the white texture. Therefore, do
not make further changes to BC1 decoding, ARGB layout, texture allocation,
sampler descriptors, or terrain UV generation.

The next repair replaces the dynamic point-light loop in `terrain_base.vcg`
with the literal branch-free light-slot structure already used by the working
world vertex shader. The pinned PS3 Cg compiler is known to emit unsupported
`BRA/ARL` control flow for the source loop; terrain position and UV outputs are
calculated before that loop, matching the observed split between correct
coverage/texture coordinates and black lighting composition.

## Evidence

All accepted runs use EBOOT SHA-256
`cf81649b2179bb8a882fe68c827d71c15c6aea5e321344fabfa35f79e89437d8`,
load only `Morrowind.esm`, complete the scripted single-player route through
the Census Office class-choice state, submit 469 world draws and at least 210
geometry uploads, and record no fatal, `std::bad_alloc`, or CELL ENOMEM event.

Each run traces nine decoded 256x256 BC1 terrain uploads. Every decoded image
is fully opaque and all 65,536 pixels in each upload are nonblack. The accepted
interpolated-UV panorama SHA-256 is
`9e42a7a6cd3a42921bafd151b4a213c63ada82135e38172c6fdce57c839d98b3`;
the production-white-texture panorama SHA-256 is
`84780e4b4796242f6062caade728083b1695668a590fde10c53214e4f240b493`.

RPCS3 is implementation evidence, not physical-hardware proof. Kevin's
physical observation remains limited to cabin or wooden-door geometry.
Ordinary single-player start-to-visible-world is still open; TES3MP is
separately open and deprioritized. No WP1102 hardware package exists or is
requested.
