# WP-888 controls-driven gameplay motion certification

v1.67 crosses the first deterministic gameplay-action boundary in the owned GOTY runtime. After the already-certified first-to-third-person rebuild, an owner-only Lua diagnostic writes OpenMW's normal `self.controls` fields for half a second. The player moves 35.804 world units without a direct position write, teleport, Lua error, allocation failure, or void reset.

The native RSX backend independently reports another successful presentation after movement completes. Frame 360 contains 38 native-world draws. The strict runner requires that marker to follow the ordered camera transition and movement markers in the same TTY stream, while inheriting all WP-795, WP-800, WP-805, and WP-875 gates.

The first two-second candidate was deliberately rejected: it moved as far as 273.552 units, left supported geometry in the isolated shipwreck start cell, and triggered OpenMW's normal “falling into the void” reset. Reducing only the diagnostic pulse to 0.5 seconds produces a bounded, non-reset movement proof; no engine workaround or position mutation was introduced.

The production path checks one cached boolean after each successful frame. The sentinel is absent from the distributable package, so it performs no periodic logging or file I/O. The finalized package is 21,007,184 bytes with SHA-256 `c39f34f4131b6eba8705367aa8cd30fcece64244fabacf3835a5a8c0ec22b183`.

This is RPCS3 correctness evidence for actor/physics movement and continued native rendering. It is not evidence for a physical DualShock 3, sustained gameplay performance, or physical-console operation; none of those hardware checks is needed to answer this boundary.
