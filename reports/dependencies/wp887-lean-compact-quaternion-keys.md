# WP-887 lean compact quaternion-key runtime

The compact quaternion-key fix now has a production-gated RPCS3 checkpoint. v1.66 passes the same owned-GOTY native-world, framebuffer readback, and ordered first-to-third-person transition gates as the telemetry-heavy v1.65 build, with zero caught allocation failures.

WP887 makes five deep allocation probes conditional on the opt-in `OPENMW_PS3_DEEP_MEMORY_TELEMETRY` macro. Normal PS3 builds compile their syscall/printf paths to no-ops. The camera/NPC transition markers, view-change control scope, preassembly keyframe behavior, and PS3-only compact `KeyT<osg::Quat>` representation remain active.

The first lean compile caught that the NPC telemetry scope flag also identifies the active replacement-view rebuild. WP887 therefore retains that flag and RAII scope even when reporting is disabled; only the memory syscall and logging path is gated. The corrected build links and passes at runtime.

The v1.66 EBOOT is 18,586,352 bytes, 3,344 bytes smaller than v1.65, with SHA-256 `5ed9435b61adafc1e67785b9e49b1e3cced1ed2a4f872ca16f03c2dbca251686`. Its finalized free/RPCS3-only package is 21,007,440 bytes with SHA-256 `b4309c9609bc3e47ef7983e0376261d11f1fc3af170d053b5b1b69233c4aa69e`.

The passing TTY log fell from 1,075,367 bytes to 29,381 bytes and contains zero deep-memory telemetry lines. The strict result remains `WP795=1`, `WP800=1`, `WP805=1`, `WP875=1`, with the outer NPC rebuild and camera completion markers in order.

The useful run used RPCS3 OpenGL with the static PPU interpreter to avoid the host Radeon/Vulkan VRAM constraint; RPCS3 was restored to Vulkan afterward. TES3MP remained running. No physical PS3 test is needed for this resolved guest-allocation boundary; later hardware work should focus on allocator parity, performance, controller behavior, and display modes.
