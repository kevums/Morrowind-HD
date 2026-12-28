# ADR 0087: Owner-GOTY paired session visible-world evidence

## Decision

Close the RPCS3 start-to-visible-world gate independently for single-player and
TES3MP using Kevin's pinned, owner-supplied Morrowind GOTY tree. Both runs must
use the same WP-894 EBOOT and the same free runtime payload. The only free-stage
difference remains the diagnostic single-player selector; TES3MP is still an
additional selected session/network layer over the shared OpenMW engine,
content, input, display, RSX, and presentation implementation.

The owner tree is verified against the WP-630 audit, then attached to each
ignored RPCS3 stage as a directory junction. Bethesda files and owner source
paths are excluded from signed payload manifests, Git, packages, and reports.
The stages are non-distributable and are not physical hardware targets.

The gate requires all three GOTY masters, the expected session behavior, target
interior activation, native-world submission, ordered presentation, and an
independently verified nonuniform 1280x720 framebuffer. A native-world-active
marker may satisfy engine-loop evidence after a clean RPCS3 exit because it is
strictly later and stronger evidence than process survival at an arbitrary
grace boundary. Fatal, failed-start, and shutdown checks remain required.

## Evidence boundary

Static-interpreter RPCS3 runs pass both owner-GOTY start-to-visible-world gates.
Single-player explicitly skips TES3MP configuration and packets. TES3MP obtains
the stock server startup response. Both reach 15 native world draws and produce
the same independently verified framebuffer signature; the number of total
geometry uploads differs with runtime cadence.

This is emulator implementation evidence only. It does not prove ordinary
controller-driven play, saves, expansion progression, remote-player rendering,
performance, video scanout, single-player operation, or TES3MP operation on a
physical PS3. Kevin has never seen in-game geometry on physical hardware.

No WP-895 package exists and no hardware test is requested. WP-891 v1.71 remains
the frozen physical target with a pending result. The optional Vanilla+ sources
remain absent, so WP-895 is an owner-GOTY diagnostic, not a certified Vanilla+
profile. CECHA/B work remains deferred until ordinary PS3 paths are exhausted.
