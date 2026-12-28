# ADR 0240: Inline PS3 savres and reject whole-engine MinSizeRel

## Context

WP-1063 left only 2,859,008 bytes available at the measured office boundary.
The exterior activation policy requires 8 MiB, so 296 Seyda Neen references
remained dormant beyond the retained dock and bridge corridor. WP-1064 tested
whether a whole-engine `MinSizeRel`/`-Os` image could close that gap without
removing content.

The first size-optimized images repeatedly failed after loading the third font.
RPCS3 showed `Gui::replaceTag` returning with a lost link register and then
reading saved registers beyond the stack mapping. GCC's PowerPC backend treated
the PS3 target as ELF64 and assumed its out-of-line FPR save helper preserved
LR. The linked PS3 `_savef29` helper demonstrably stored only FPRs and returned;
it did not preserve LR. Stack-size and source-level call-depth experiments could
not repair that ABI mismatch.

## Decision

For the PS3 hybrid `TARGET_ELF && TARGET_AIX` configuration, force FPR, GPR,
and vector callee-saved registers to be saved and restored inline. Preserve the
original GCC 13 toolchain and apply the change only to the WP-1064 toolchain
copy. Reject a packaged executable if disassembly contains a branch to an
out-of-line `_savef`, `_restf`, `_saveg`, or `_restg` helper.

Use the repaired compiler to finish the whole-engine MinSizeRel experiment, but
do not adopt whole-engine MinSizeRel as the shipping performance profile unless
both the memory and simulation-performance gates pass. Keep all OpenMW engine,
renderer, input, audio, Lua, expansion, and owned world content enabled.

## Evidence

The repaired final executable contains zero savres-helper branches. Its loaded
image is 53,539,032 bytes, 4,223,912 bytes (7.312%) below WP-1063. Keeping
savres inline costs only 18,960 bytes relative to the unsafe v11 image.

The cold RPCS3 run in
`reports/runtime/wp1064-owned-goty-minsizerel-rpcs3-0015` consumed most of the
900-second window compiling the new PPU hash, but passed all three fonts,
entered the engine loop, reached the Census Office, and rendered 469 owned GOTY
world draws with zero fatal or Cell ENOMEM lines.

The accepted warm measurement in
`reports/runtime/wp1064-owned-goty-minsizerel-rpcs3-0016` repeats the 469-draw
world frame without a timeout, fatal line, Cell ENOMEM, or `std::bad_alloc`.
The compiler ABI gate is therefore closed.

The memory and product gates remain open. Office-boundary availability reaches
only 3,842,048 bytes, a 983,040-byte gain over WP-1063 and still 4,546,560 bytes
below the 8 MiB activation floor. Exterior activation remains zero, with 20
residents and 296 dormant references. Instrumented RPCS3 simulation falls from
43.4968 to 32.4821 fps (-25.323%); this is emulator evidence, not physical-PS3
performance evidence.

## Consequences and boundary

Retain the compiler patch and executable verifier for every PS3 size-optimized
build. Do not retain whole-engine `-Os` as a shipping optimization: its runtime
memory gain is insufficient and its hot-code performance regresses.

The next exterior-memory experiment must either activate references
progressively within the measured 3.84 MiB budget or recover at least another
4.55 MiB while preserving hot-code performance. The world beyond the retained
bridge corridor remains blank. Class selection, completed character creation,
ordinary gameplay, and physical-PS3 single-player remain unproven.

No WP-1064 hardware package or test request is created. TES3MP-specific work
remains parked, its server is preserved, and CECHA/B remains deferred.
