# ADR 0042: Pinned Cell MyGUI runtime

- Status: accepted
- Date: 2026-08-15
- Work package: WP-440

## Context

After WP-435 cleared Boost, OpenMW 0.51.0 required MyGUI 3.4.3. The PS3
toolchain did not provide MyGUI, while the port requires the ordinary fixed
OpenMW panes for gamepad and Move modes. OpenMW supplies its own OSG MyGUI
platform layer, so a separate MyGUI renderer is not part of the target link.

An unmodified MyGUI 3.4.3 static engine cross-built successfully with the
pinned PS3 FreeType and zlib libraries. The complete PPU contract initially
hung before `main`, although reduced Unicode/XML/value contracts booted. The
additional TrueType-font object pulled the standard C++ stream globals into
the executable.

GCC 13.2 assigns those globals initialization priority 90. PSL1GHT's newlib
heap, syscall, glob-file, and metalock constructors use priority 105. The
Cell runtime uses the legacy reverse `.ctors` walker, so priority 90 executed
before the platform runtime and entered `ios_base::Init` before newlib was
ready.

## Decision

Pin the upstream MyGUI 3.4.3 archive with SHA-256
`5dd90e8d2c069377f1690db075c9838086e540572e4d8ebdcddb6d76a25309c3`.
Build `MyGUIEngineStatic` with FreeType, Unicode, and XML enabled. Disable
plugins, demos, tools, tests, wrappers, MSDF fonts, and obsolete APIs. Select
MyGUI's Dummy platform only for the dependency build; OpenMW remains
responsible for its OSG platform layer. Apply no MyGUI source overlay.

Generate a local compatibility copy of GCC 13.2's `globals_io.o` from the
pinned `libstdc++.a`. Rename only its constructor section from
`.ctors.65445` (priority 90) to `.ctors.65425` (priority 110), then link that
object before libstdc++. Priority 105 platform initialization consequently
runs first, priority 110 standard streams run next, and ordinary application
constructors remain later. The generator validates the input archive,
extracted member, section table, and output hashes. No GCC or MyGUI binary is
vendored in the repository.

Accept the runtime only if Release and ASan/UBSan host contracts pass, the
PPU constructor table proves the required ordering, the packaged contract
passes repeatedly in RPCS3, and a fresh real OpenMW Cell configure accepts
the exact MyGUI headers and static archive.

## Consequences

Host Release and ASan/UBSan suites each pass 16/16. The Cell contract reports
1,928,615 text, 43,016 data, and 276,968 BSS bytes: 2,248,599 total, below
the 512 KiB BSS and 3 MiB total gates. Host and Cell share semantic hash
`56b0ab04be70abf5` for Unicode, XML, fixed-pane value parsing, memory streams,
TrueType-font object state, and direct FreeType initialization.

Four isolated RPCS3 launches of the clean EBOOT complete with zero guest
failures. A fresh OpenMW 0.51.0 Cell configure accepts MyGUI 3.4.3 and the
pinned SDL2 2.31.0 package, then stops at the next unsupplied dependency,
OpenAL.

The constructor correction is a reusable Cell C++ runtime requirement for
any final target that links the standard stream globals; it is not a MyGUI
behavior change. Full GUI rendering, font-atlas creation through a live OSG
render manager, OpenAL, the full engine link, final memory, and hardware
performance remain open.

No physical PS3 run is required for this dependency-semantic gate. Hardware
remains necessary for final RSX timing, Move/camera behavior, frame-packed
3D, and memory/scheduling validation.

## Revisit trigger

Re-run WP-440 if MyGUI, FreeType, zlib, GCC/libstdc++, PSL1GHT constructor
priorities, the static-link order, OpenMW's MyGUI platform layer, or the
contract changes. Remove the compatibility object only when the platform
runtime constructors are guaranteed to precede `ios_base::Init` by another
validated mechanism.
