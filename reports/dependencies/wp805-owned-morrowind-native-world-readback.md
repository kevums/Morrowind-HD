# WP-805 owned Morrowind native-world readback boundary

WP-805 now renders a genuine owner-supplied Morrowind interior through the
native PS3 world path in RPCS3. Two PPU static-interpreter runs used the same
18,569,072-byte EBOOT, entered `Lost Shipwreck, Cabin`, submitted 14 authentic
world draws, completed the ordered native presentation gate, and passed the
independent 1280x720 framebuffer readback gate with zero fatal lines.

The two P6 captures are byte-identical: 2,764,816 bytes, FNV-1a64
`9b9677352c51502d`, and SHA-256
`30d0d2730cfb25d21c2644c74a7376157da25a98d563cd618a813f636e001c8e`.
Each contains 6,539 nonblack pixels, 106 nonblack pixels in the top 540-line
world region, and 96 depth pixels different from the depth clear value.

## Reviewed authentic shader

The first owned cell initially failed closed on program hash
`99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2`.
A one-shot diagnostic build captured all four final OSG stages. Comparison with
the previously reviewed `world_lit_reverse_z_off` program found only
`SHADOWS=1` becoming `SHADOWS=0` plus generated removal or disabling of
cascade-only declarations and bodies. The material, texture, lighting, fog,
alpha, and two linked core helper stages are otherwise exact.

The production catalog therefore adds the hash-specific
`world_lit_shadows_off_reverse_z_off` alias. The native draw packet represents
this variant with zero shadow bindings. Other unknown hashes remain
fail-closed, and the temporary shader-source capture code is absent from the
production EBOOT.

## Memory and verifier corrections

Authentic content exposed two independent boundaries. First, the WP-800
readback diagnostic allocated its 4 MiB buffer during renderer initialization.
WP-805 defers that sentinel-gated allocation until after the first submitted
world frame. Second, the guest marker measures differences between full 32-bit
pixels while canonical P6 intentionally omits alpha. The independent gate now
requires its 121,157 RGB-different pixels to be bounded by the guest's 131,605
RGBA-different pixels, while dimensions, luma statistics, region statistics,
FNV-1a64, SHA-256, and file size still match exactly.

## Full-GOTY boundary

This is an authentic base-master milestone, not a full-expansion pass. The
owner stage has been restored to `Morrowind.esm`, `Tribunal.esm`, and
`Bloodmoon.esm` in that order, and links all 7,212 audited owner files without
copying them. Controlled A/B runs show that Morrowind alone reaches the native
renderer, while the two expansion masters consume enough persistent main
memory to prevent even a six-reference cell from reaching world submission.
Reducing expansion residency without removing expansion functionality is the
next blocker.

Sound remains disabled only for this memory diagnostic, and the tiny splash
overrides are diagnostic headroom measures. The v1.34 free runtime package
contains no Bethesda data and is RPCS3-only. No new physical-hardware test is
requested; WP-790 remains the current hardware target.
