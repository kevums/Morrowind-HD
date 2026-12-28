# WP1188 compact water-grid checkpoint

WP1188 retains a release-default PS3 water optimization and produces the
requested owner-safe physical-PS3 update package. The 40×40 bounded water
surface keeps its exact positions, UVs, 9,600 triangle indices, animation,
alpha blending, depth behavior, and fog route, while replacing 6,400 duplicated
vertices with 1,681 shared grid vertices. Position, UV, and normal storage falls
from 204,800 to 53,792 bytes, a 73.7% reduction.

The accepted RPCS3 run is
`reports/runtime/wp1188-compact-water-grid-rpcs3-0005`, using EBOOT SHA-256
`a4013814d04481ad172dff6b50fa1fa78cdbfc205d3959d7f1c10fb60d4d81fa`.
It loads `Autosave.omwsave` exactly once, enters `Unknown Shipwreck, Cabin`,
then transitions to Azura's Coast on the same WP1187/WP1120 route. The run
records one successful compact-grid contract, six residency updates, 45
activations, and 65 final residents. All 28 activations beyond 2,048 units are
visible natural scenery. Available memory stays at least 22,126,592 bytes;
there are no memory blocks, ENOMEM, `bad_alloc`, or fatal records.

The settled 1280×720 readback has 914,464 nonblack pixels and 689,264 nonblack
world pixels. Direct inspection of the RPCS3 window showed continuous textured
water, land, dock geometry, HUD, and distant coastal rocks, with no visible
water-grid seams, at an observed 55.94 FPS. This accepts correctness and the
deterministic vertex-storage reduction; it does not claim an emulator FPS gain.

The physical package is version 02.03 for the existing `OMWP00010`
installation. It includes no Bethesda game data and no fixture save, so the
existing owner content and saves remain in place. It enables the bounded WP1120
distant-natural comparison for hardware testing. Physical-PS3 performance and
memory results remain pending.
