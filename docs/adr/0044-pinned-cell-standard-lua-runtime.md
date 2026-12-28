# ADR 0044: Pinned Cell standard Lua runtime

- Status: accepted
- Date: 2026-08-15
- Work package: WP-450

## Context

After WP-445 cleared OpenAL and zlib, OpenMW 0.51.0 required either Lua or
LuaJIT. OpenMW creates the interpreter with `lua_newstate` and a custom
allocator, opens the base, coroutine, math, string, table, OS, and debug
libraries, and relies on 64-bit integer behavior, protected errors,
coroutines, and binary chunks. Its native CMake check uses `try_run`, which
cannot execute a target binary during a Cell cross-configure.

The project plan already selected standard Lua first. LuaJIT would add a
second architecture-specific runtime and JIT policy before the portable
interpreter path was known to work.

## Decision

Pin official standard Lua 5.4.8 from
`https://www.lua.org/ftp/lua-5.4.8.tar.gz`, archive SHA-256
`4f18ddae154e793e46eeab727c59ef1c0c0c2b744e7b94219710d76f530629ae`.
Build the unmodified source as a generic embedded static library with
`LUA_COMPAT_5_3`. Do not enable LuaJIT, dynamic modules, POSIX feature
overlays, readline, or a standalone interpreter in the target boundary.

Use Lua's 64-bit `lua_Integer` and double-precision `lua_Number` ABI. Restore
only the standard `LLONG_MAX`, `LLONG_MIN`, and `ULLONG_MAX` macros for Cell
C++ consumers through a force-included PSL1GHT-only header. Pinned newlib
exposes the long-long limits to C but omits those C99 spellings in C++ mode;
Lua uses them when declaring its integer API.

Replace OpenMW's cross-compile `try_run` path with a fail-closed two-part
gate: the generated allocator program must compile and link against the
selected Cell archive, and configure must receive
`OPENMW_PS3_LUA_RUNTIME_CONTRACT_PASSED=ON`. That certificate is issued only
by this exact WP-450 target runtime contract. Native OpenMW builds retain the
upstream `try_run` behavior.

## Consequences

Release and ASan/UBSan host suites pass 16/16. Diagnostic startup levels zero
through five all fail closed. The complete host and Cell contracts agree on
semantic hash `6402ff7415297f97` and validate Lua 5.4.8 identity, the 64-bit
integer/number ABI, a tracking custom allocator, the exact OpenMW library
surface, native 64-bit and bitwise language behavior, coroutine yield/resume,
binary chunk dump/reload, big-endian byte packing, protected syntax/runtime
errors, garbage collection, and zero tracked live bytes after close.

The Cell contract occupies 446,094 text, 13,288 data, and 265,696 BSS bytes:
725,078 total, below the 512 KiB BSS and 1.5 MiB total gates. Four isolated
RPCS3 launches complete with zero guest failures and byte-identical guest
results. A fresh OpenMW 0.51.0 Cell configure accepts Lua 5.4.8, links the
custom allocator ABI under the external runtime gate, then stops at SQLite3.

Lua is MIT-licensed. No upstream archive, source, or built library is
vendored. The generic OS library is present because OpenMW opens it; the
contract exercises `os.time` but does not certify process launch, temporary
file, rename, or remove behavior. Final script sandbox policy and each OS
function used by the engine remain integration gates.

The contract does not prove the bundled sol3/OpenMW binding compile surface,
full engine scripting, mod compatibility, final link size, performance, or
physical-console timing. No physical PS3 run is required at this dependency
boundary.

## Revisit trigger

Re-run WP-450 if Lua, OpenMW's Lua libraries or ABI, allocator policy, sol3
configuration, Cell long-long headers, cross-compile gate, bytecode policy,
OS-library policy, static-link flags, or the contract changes. Evaluate
LuaJIT only after a measured standard-Lua engine baseline demonstrates a
specific need and the architecture, memory, determinism, and executable-code
tradeoffs are explicit.
