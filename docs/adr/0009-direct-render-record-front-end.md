# ADR 0009: Direct render-record front end

- Status: accepted
- Date: 2026-08-13
- Work package: WP-125

## Context

The complete WP-110 corpus contains 118 distinct GL entry points plus eight WGL
platform calls. Representative complete frames still exercise 49 GL calls: 4,231
relevant events for a 226-call lit-interior frame and 7,957 for a 388-call
dual-eye exterior frame. Extending a compatibility membrane to this surface
would trend toward a general OpenGL implementation.

WP-125 replayed both frames through an original fixed-capacity compatibility
membrane and a compact direct-record adapter. Both paths resolved to identical
canonical draw hashes and rejected malformed inputs. On pinned RPCS3, the direct
route used 12.5-13.7 times less input storage and roughly 99-162 times less replay
time. Those timings compare translated PPU work under emulation; they are not
physical-console frame-time claims.

## Decision

Retain OpenMW/OSG content construction, update traversal, culling, RenderBin
ordering, and state inheritance where practical. At the resolved render-leaf
boundary, emit compact PS3 render records containing pass, shader-program,
material, mesh, primitive, and draw-count keys. Submit those records through the
native `RsxRenderDevice` and the finite offline shader pack.

Do not ship a general GL/RSX compatibility membrane. Keep the bounded membrane
and trace fixtures as a differential test oracle. UI, fullscreen utilities, and
world geometry use the same record format unless WP-130 proves a narrowly scoped
utility shim is materially smaller.

## Consequences

- The permanent runtime avoids emulating the 118-call observed desktop surface.
- Unknown shader permutations and malformed records continue to fail closed.
- OSG-to-record extraction becomes the next critical implementation boundary.
- WP-130 must include extraction cost, record volume, shader completion, and
  rendered-image correctness for one NIF and one lit interior.
- The current shader pack covers 209 of 225 submitted interior draws and 296 of
  386 submitted dual-eye exterior draws. Missing permutations must be translated
  or deliberately eliminated before their scene can pass the image gate.
- Physical PS3 performance remains unclaimed until a later hardware profile.

## Revisit trigger

Revisit this decision if WP-130 shows that resolved OSG state extraction
duplicates more engine behavior than the bounded compatibility route, or if a
specific UI/utility path cannot be represented without a small isolated shim.
