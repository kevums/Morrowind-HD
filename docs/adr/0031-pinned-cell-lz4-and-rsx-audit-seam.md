# ADR 0031: Pinned Cell LZ4 and native-RSX dependency audit seam

- Status: accepted
- Date: 2026-08-14
- Work package: WP-370

## Context

After the pinned Recast package was supplied, unmodified OpenMW configuration
stopped at its unconditional desktop OpenGL discovery. The project already has
an accepted native RSX device, world backend, shaders, and runtime evidence,
but those contracts are not yet a complete replacement for every OSG-facing
engine path. Pretending that `librsx` is `libGL`, or supplying empty OpenGL
stubs, would hide that remaining integration work.

The next actual dependency in OpenMW's configure order is LZ4. OpenMW uses the
block API for its own compression records and the frame API to read compressed
BSA data. A same-process round trip alone is insufficient on a big-endian
target because an encoder and decoder could share the same platform bug.

## Decision

Add a source overlay option named
`OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT`. It is OFF by default, restricted to
the Generic Cell PPU target, and requires the accepted native RSX contract
files under `OPENMW_PS3_OVERLAY_ROOT`. When enabled, it removes only OpenMW's
direct desktop OpenGL discovery and link item so the next missing dependency
can be audited. It is explicitly not a buildable runtime option and creates no
OpenGL compatibility claim.

Pin LZ4 v1.9.4 by archive SHA-512. Build only its static library for host and
Cell PPU; disable CLI programs, legacy CLI support, shared libraries, and PIC.
Only the `lib/` sources are shipped runtime inputs and retain their BSD
2-Clause notice. The ignored archive, source tree, build trees, and prefixes
do not enlarge the rolling baseline.

LZ4's exported v1.9.4 CMake target omits its installed include directory.
Derive the exact prefix from `lz4_DIR`, require `lz4.h` there with host-root
rewriting disabled, and add it explicitly. This prevents host `/usr/include`
from silently masking an incomplete target package.

The contract covers default block compression, high-compression blocks, frame
compression/decompression, a bounded-output failure, malformed block
rejection, and fixed standards-conforming literal-only block and frame vectors.
It exports the PPU-produced default block and frame streams. The pinned host
decoder must independently restore the original 32 KiB source from both.

Hash decoded/logical outcomes separately from encoded bytes. LZ4 permits
different valid encodings: on this fixture the default block and frame bytes
differ between little- and big-endian builds while sizes, high-compression
bytes, decoded content, and interoperability agree.

## Consequences

Host and PPU report LZ4 1.9.4, a 32,768-byte identical source, 8,450-byte
default block, 8,447-byte high-compression block, 8,465-byte frame, and logical
semantic hash `082f5e97d2a04ad0`. Both decode the fixed block/frame vectors,
all three local round trips pass, malformed input is rejected, and bounded
compression fails safely.

RPCS3 exits with zero guest failures. The pinned host decoder also accepts the
PPU-exported default block and frame, establishing PPU-encoder/host-decoder
interoperability rather than relying on a same-endian pair. Encoded hashes stay
in the report so later compiler or library changes remain visible.

With Recast and LZ4 supplied and the audit seam enabled, OpenMW advances to
the required ICU `uc`, `i18n`, and `data` package at original
`CMakeLists.txt:320`. The optional collada-dom lookup warns but does not stop
configuration. Full configuration, engine compilation, BSA integration,
performance, and hardware execution remain unclaimed.

## Revisit trigger

Re-run the certificate if LZ4, compiler, build flags, or source fixture change.
Retire the dependency-audit option when the complete OSG-to-RSX frontend and
native runtime library are directly selected by OpenMW's production build.
Consider an SPU LZ4 job only after real BSA/save workloads establish a PPU
frame-time bottleneck and transfer overhead is measured.
