# ADR 0090: Separate OpenMW light transport from visible LAND output

## Decision

Treat OpenMW lighting transport and visible LAND output as separate renderer
gates. The native bridge may close the transport gate only when it observes the
live lighting method, imports the corresponding OpenMW sun record, and carries
that record on every sampled terrain draw. It may close the visible-output gate
only after an independently captured framebuffer visibly contains nonblack
terrain.

The PS3 run uses OpenMW's `PerObjectUniform` compatibility path. Its sun matrix
is created in a temporary cull StateSet that is absent when the native render
bin later reconstructs each leaf's state. A PS3-only, release-disabled handoff
therefore publishes that exact matrix at the OpenMW cull boundary. The native
bridge consumes it only when normal leaf resolution found no light, preserving
resolved point-light data and the shared engine path.

## Evidence

The accepted WP1099 RPCS3 transcript completes the owned base-Morrowind route
through the Census Office class-choice screen with no fatal or allocation
failure. It records one live sun with position `(-1.262467, -0.151747,
0.785398, 0)`, diffuse `(0.258824, 0.2, 0.133333, 1)`, and sixteen of sixteen
LAND base draws carrying one light. The recorded terrain inputs also retain
nonzero vertex colors, normals, textures, and global ambient `(0.3, 0.3, 0.3,
1)`.

The 1280x720 panorama nevertheless still shows exact-black LAND below the dock
and between buildings. WP1099 therefore closes only the missing-sun transport
gap. The next emulator-only experiment uses one EBOOT with two opt-in stages:
forced white ambient and forced white emission. That A/B distinguishes the
terrain vertex-lighting path from later texture/raster output without requiring
a physical-PS3 test.

RPCS3 remains implementation evidence, not hardware proof. Kevin's physical
observation is limited to cabin or wooden-door geometry. Ordinary single-player
start-to-visible-world remains open; TES3MP's separate hardware gate also
remains open and is deprioritized. No WP1099 hardware package exists or is
requested, and CECHA/B work remains deferred.
