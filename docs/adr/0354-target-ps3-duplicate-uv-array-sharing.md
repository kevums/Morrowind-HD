# ADR 0354: Target duplicate PS3 UV-array construction

## Status

Accepted as the next quality-neutral candidate. WP1233 is diagnostic only and creates no hardware update package.

## Context

WP1232 identified geometry construction as 41.43% of non-image NIF-to-OSG graph work. WP1233 temporarily split the Morrowind `NiGeometry` path into primitive-index construction, vertex/normal/color/UV array construction, drawable-property application, and remaining wrapper work.

## Findings

The correct 42-template exterior run converted 184 Morrowind geometries and no Bethesda-format geometries. It retained 108 distant instances, the 18,128,896-byte memory floor, water cadence, fixed stereo UI, and direct save loading with zero fatal lines.

Of 41,025 microseconds attributed to geometry:

- Vertex, normal, color, and UV arrays used 21,046 microseconds, or 51.30%.
- Drawable properties used 8,876 microseconds, or 21.64%.
- Wrapper/attachment residual used 6,664 microseconds, or 16.24%.
- Primitive indices used 4,439 microseconds, or 10.82%.

The dominant `ex_longboat02` template showed the same result: array construction was 5,438 of 10,193 microseconds, or 53.35%.

## Decision

Test a PSL1GHT-only per-geometry UV-array cache. If multiple texture stages select the same UV set, construct one immutable `osg::Vec2Array` for that UV set and bind it to every corresponding stage. Keep distinct UV sets distinct and preserve the existing out-of-range fallback to UV set zero.

Instrument texture-coordinate bindings and actual array constructions in the candidate. Retain it only if the measured corpus proves duplicate bindings were collapsed, every correctness/memory/visual-policy gate remains unchanged, and repeated clean-path timing improves against WP1231.

The WP1233, WP1232, and WP1228 timing overlays are removed after diagnosis. The accepted source baseline remains WP1231 until the candidate passes.

## Hardware boundary

RPCS3 can establish scene, timing, and memory behavior but not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first cursor-enabled hardware package and the prerequisite for the next physical stereo test.
