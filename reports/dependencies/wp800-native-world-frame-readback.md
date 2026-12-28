# WP-800 native-world framebuffer readback gate

WP-800 passes the native-world framebuffer readback gate twice in RPCS3. Both
static-interpreter runs used the same 18,568,384-byte EBOOT, SHA-256
`7b8c0b6ae9af2ce8ca9dc211ab3bb5787e8acb1e40bcecbdaf8b1941e3866895`,
and independently reproduced the same 1280x720 P6 image.

The two captures are byte-identical: 2,764,816 bytes, FNV-1a64
`c21497af748a8cec`, and SHA-256
`5727e5a6c5de229ae9269f0fb5d2e80f663e7edf8f23c288d8a4c0aa992533a7`.
Each contains 308,054 pixels different from the first pixel, 220,440 nonblack
pixels, and 212,880 nonblack pixels in the top 540-line world region. The same
212,880-pixel region differs in the depth buffer. Its independently measured
bounds are `[225, 0, 1054, 359]`. The guest marker and host verifier agree on
every pixel statistic and image hash in both runs, with zero fatal lines.

## Production correction

The readback isolated the black-frame cause: a later legacy OSG color clear ran
after the native-world draw and erased its color output, even though legacy draw
submission itself was rejected. The production path now suppresses that clear
only after a native-world draw has occurred in the current frame. It retains
ordinary pre-world clears. Fragment constants are also submitted through
ordered RSX commands, and the empty-light case uses a safe direction while its
light colors remain zero. Temporary magenta and surface diagnostics are not in
the final source.

The independent verifier treats summed RGB luma greater than 16 as nonblack.
That threshold is intentional: the generated legal triangle is ambient-only at
0.08 intensity, so a saturated primary vertex resolves near 20 summed units.
Near-black values remain below the gate.

## Repeatability and RPCS3 cache boundary

`scripts/run-native-world-frame-readback-rpcs3-wp800.ps1` composes the WP-795
presentation gate, enables Vulkan color-buffer writeback, captures the guest
frame and readback marker, and runs the independent PPM verifier. It temporarily
disables RPCS3's on-disk shader cache and restores the original configuration
after every run.

That cache setting is part of the emulator evidence boundary. An excluded
attempt preloaded the embedded-constant program before its per-draw inline
transfers, logged that the vertex-program block aborted prematurely, and
produced a depth-only frame. Both certified runs compiled from the live RSX
command stream and reproduced identical color and depth evidence. This cache
behavior does not exist on PS3 hardware.

## Scope and hardware boundary

The WP-800 v1.31 package and its 360-file fixture-bearing stage are RPCS3-only,
contain no Bethesda or third-party content, and are not distributable. No new
hardware package has been issued. The active physical target remains the
byte-exact WP-790 v1.29 legal-triangle package, SHA-256
`281b344054746aea186ca11b00113456583e9ce2c955ba59d0595d33a14ebcd8`.

WP-800 proves repeatable native-world color pixels in an RPCS3 framebuffer
readback. It does not prove visible output on a physical PS3, playability, full
user-owned content loading, or post-load TES3MP replication. No hardware test
is requested for WP-800.
