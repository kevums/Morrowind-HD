# ADR 0092: Separate terrain texture output from visible LAND coverage

## Decision

Treat the production terrain fragment texture path as the remaining cause of
black LAND. WP1101 preserves the terrain vertex program, geometry, camera,
depth, culling, and draw route while replacing only the opaque terrain-base
fragment program with the existing input-free constant-magenta diagnostic
program. The resulting magenta surface occupies the previously black LAND
area, with coherent occlusion against buildings, docks, rocks, the guard, and
limited foliage.

Do not continue changing LAND loading, vertex transforms, camera placement,
lighting, depth state, culling, rasterization, or final color writes. The next
emulator-only diagnostic must inspect the decoded native terrain pixels and
compare fixed-UV with normal interpolated-UV texture fetches. This separates
texture conversion/upload and sampler binding from the terrain UV varying.

## Evidence

The accepted WP1101 RPCS3 run uses EBOOT SHA-256
`507e4df883fc35b0e286980fbc31577a2118661d3f3473fde1e7eb3698cbe4b5`,
loads only `Morrowind.esm`, completes the scripted single-player route through
the Census Office class-choice state, submits 469 world draws and 211 geometry
uploads, and records no fatal, `std::bad_alloc`, or CELL ENOMEM event. Its
WP1101 gate records one constant-fragment marker with LessOrEqual depth and
back-face culling preserved.

The accepted panorama SHA-256 is
`7d6c0bb8bfada5df14594137c415bde1931dc86f4681892614e353e38c21e3ed`.
Manual inspection shows bright magenta LAND below and beyond the dock exactly
where production terrain rendering was black. This proves coverage; it does
not prove correct terrain textures, a complete environment, or physical-PS3
behavior.

RPCS3 is implementation evidence, not physical-hardware proof. Kevin's
physical observation remains limited to cabin or wooden-door geometry.
Ordinary single-player start-to-visible-world is still open; TES3MP is
separately open and deprioritized. No WP1101 hardware package exists or is
requested.
