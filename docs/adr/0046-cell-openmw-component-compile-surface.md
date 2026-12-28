# ADR 0046: Cell OpenMW component compile surface and native UI boundary

- Status: accepted
- Date: 2026-08-15
- Work package: WP-460

## Context

WP-455 completed a fresh OpenMW 0.51.0 Cell configuration and compiled the
native SQLite VFS target, but it did not compile the generated engine graph.
Building the real `components` target exposed target-library and source-level
assumptions that isolated dependency contracts could not exercise: libstdc++
gthread selection, C99 string and floating formatting declarations, ICU i18n
headers, Khronos core headers, Bullet's unqualified `memory.h`, platform path
selection, and a small set of unavailable newlib math declarations.

The same build eventually reaches MyGUI's drawable implementation, which uses
removed desktop OpenGL client-state calls. Declaring those calls locally or
turning them into no-ops would allow compilation while silently discarding the
UI, so that is not an acceptable compatibility fix.

## Decision

Apply a bounded OpenMW overlay only while
`OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT` is active. The overlay fails closed
unless the audited gthread adapter and supplement, WP-395 pthread runtime,
PSL1GHT PPU headers, pinned Khronos headers, ICU i18n headers, scoped Bullet
memory header, and Lua C++ limits header all exist.

Compile this Cell surface as GNU C++20 and explicitly enable the libstdc++ C99
stdio and pthread gthread paths. GNU C++20 is required because this newlib
hides `strnlen` and the floating `std::to_string` support under strict ANSI
mode. Force-include only the Lua limits compatibility header. Put the Bullet
`memory.h` shim in its own include root so the older broad compatibility tree
cannot shadow libstdc++'s real `<mutex>` header.

Use narrow Cell source selections where the target C++ library lacks an
otherwise standard declaration: `numeric_limits::quiet_NaN`, GCC nextafter and
round builtins, a header-only `Ps3Path` rooted at `USRDIR`, and deterministic
uncoloured logging. Desktop source behavior remains unchanged.

Treat MyGUI's first desktop OpenGL client-state draw as the accepted boundary.
Do not add compatibility declarations or no-op rendering. The next renderer
work package must translate MyGUI vertex, colour, UV, texture, blend, scissor,
and draw state into explicit native RSX UI packets, reusing the established
native renderer ownership model.

## Consequences

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` completes in 210.0 seconds. The
real component graph produces 364 component objects and attempts a 365th
before stopping at `myguirendermanager.cpp`. The completed objects cover Lua,
localization, VFS, resources, shaders, scene utilities, Bullet/NIF loading,
ESM3 and ESM4 records, stereo management, platform paths, the script compiler
and interpreter, terrain, and the non-draw MyGUI platform files.

The stop consists of absent legacy calls and tokens such as
`glEnableClientState`, `glVertexPointer`, `glColorPointer`,
`glTexCoordPointer`, `GL_TEXTURE_COORD_ARRAY`, and `GL_COLOR_ARRAY`. No missing
header or unresolved dependency precedes it. The acceptance script requires
this exact failure class and at least 300 completed component objects, so an
earlier regression fails the work package.

This decision proves a broad native PPU compile surface and identifies the
next architectural renderer boundary. It does not produce the `components`
archive, perform the final engine link, produce an EBOOT, execute in RPCS3,
validate gameplay, measure memory, or establish any resolution, frame-rate,
Move, stereo, or physical-console performance claim. No hardware check is
required at this compile-only boundary.

## Revisit trigger

Re-run WP-460 if OpenMW, GCC/newlib, PSL1GHT, any pinned dependency, the
gthread/pthread surface, C++ language mode, include order, path policy, or
MyGUI renderer implementation changes. Replace this accepted stop with a
native RSX UI contract before allowing the component graph to advance.
