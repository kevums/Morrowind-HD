# WP-450 pinned Cell standard Lua runtime certificate

Status: exact host and native PPU/RPCS3 Lua contracts passed; real OpenMW
Cell configure accepts Lua and its custom allocator ABI, then stops at
SQLite3; sol3, full engine scripting, and physical-console timing remain open

## Pinned source and license

Lua is pinned to official version 5.4.8, released 2025-06-04. The
374,332-byte archive from `https://www.lua.org/ftp/lua-5.4.8.tar.gz` has
SHA-256
`4f18ddae154e793e46eeab727c59ef1c0c0c2b744e7b94219710d76f530629ae`.
The 11,056-byte license/readme has SHA-256
`3773a4900f3539c56aea9d6cd48d71c8751d495c4abc28472706bb9553d1493c`.
Lua is MIT-licensed. No archive, upstream source, or built Lua library is
stored in the repository.

Standard Lua was selected instead of LuaJIT because it is the already-planned
portable baseline, has no target JIT or executable-memory dependency, and
meets OpenMW's required C API. The source is built unmodified as a generic
embedded static library with `LUA_COMPAT_5_3`; dynamic modules, POSIX feature
overlays, readline, and target interpreter tools are excluded.

## OpenMW call surface and Cell compatibility

OpenMW uses `lua_newstate` with a custom allocator. Its selected libraries are
base, coroutine, math, string, table, OS, and debug. With standard Lua 5.4,
sol3's requested `bit32` compatibility library is a no-op and the language's
native bitwise operators provide the required behavior.

The selected ABI is 64-bit `lua_Integer` plus 64-bit `lua_Number`. Pinned Cell
newlib provides long-long limits in C mode but not the standard C99 macro
spellings consumed by Lua headers in C++ mode. The tracked PSL1GHT-only
compatibility header restores `LLONG_MAX`, `LLONG_MIN`, and `ULLONG_MAX`; it
does not alter Lua source or numeric representation.

OpenMW's `CheckLuaCustomAllocator.cmake` normally executes a `try_run` test.
The bounded OpenMW overlay preserves that behavior for native builds. A Cell
cross-configure instead must compile/link the generated allocator program and
must receive the exact external WP-450 runtime certificate. A missing
certificate or failed ABI link is fatal, so a cached guess cannot certify the
target.

## Runtime contract

The contract creates Lua through a tracking allocator and validates allocation,
reallocation, free, peak use, collection, and complete release. It opens the
same libraries as OpenMW and exercises tables, loops, 64-bit integers, native
bitwise operators, math, strings, `os.time`, and `debug.getinfo`. It also
validates coroutine create/yield/resume/dead semantics; binary bytecode
dump/reload; big-endian string pack/unpack; protected syntax and runtime
errors; and forced garbage collection.

| Check | Host | Cell in RPCS3 |
|---|---:|---:|
| Static policy | pass | pass |
| Exact Lua 5.4.8 / API 504 | pass | pass |
| 64-bit integer and number ABI | pass | pass |
| Custom allocator lifecycle | pass | pass |
| OpenMW library surface | pass | pass |
| Language and 64-bit bitwise behavior | pass | pass |
| Coroutine lifecycle | pass | pass |
| Bytecode and big-endian packing | pass | pass |
| Protected errors and full release | pass | pass |
| Semantic hash | `6402ff7415297f97` | `6402ff7415297f97` |

The exact successful result reports a 234-byte dumped chunk and 21,489-byte
tracked allocation peak. Startup diagnostic levels zero through five are
separately built and proven to return `passed=0`; only level six can issue the
certificate. The guest result is exported through
`/dev_hdd0/tmp/openmw_ps3_wp450_lua.txt`.

The generic OS library is present because OpenMW opens it. Only `os.time` is
exercised here. Process execution, temporary-file generation, rename/remove,
and the final engine's script sandbox remain explicit integration gates.

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `liblua.a` | 684,102 | `dbd9fb1499c758b27869d672a20f6e2e479239f6d8916398cef80d71d398d5db` |
| Cell `liblua.a` | 771,230 | `1ccab362efc34a0929f7546b8bb603960de3baddfe232e4510e4e42732bc7b43` |
| Host contract | 286,720 | `96624816d568223b9e2d79cb8fc5779c435868d58a86d91e0649d5875ae3ac18` |
| Unstripped PPU contract | 1,484,720 | `b1a6d4b2fadc5604f34463d5fd6acfb672700384f2054b6709e95e45a66c834a` |
| Packaged linked ELF | 595,984 | `9fb10638a9b30f7d3df14b289a2e939393f731423f05b6a1d6027a1b4289b04f` |
| EBOOT (accepted current SELF pack) | 206,448 | `b8cbac57ddf951c235b2e7ee977e89cfa59244698387b6acddbb61c72ea565c4` |

`ppu-size` reports 446,094 text, 13,288 data, and 265,696 BSS bytes,
725,078 total. The gates are BSS below 512 KiB and total below 1.5 MiB.
Archive and executable hashes are observations, not path-independent
reproducibility claims; PSL1GHT SELF encryption is randomized.

The Cell C compiler warns that `luaD_throw` is marked noreturn but may return
because pinned newlib does not annotate `longjmp` as noreturn. The tested
protected-error and coroutine paths prove the required runtime transfer on
host and Cell. The host linker also repeats upstream Lua's `tmpnam` warning
when the OS library is linked; the contract does not invoke that function.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` finds Lua 5.4.8 from the exact
Cell prefix. Its generated custom-allocator test compiles and links against
`liblua.a`, and the cross path accepts the external WP-450 runtime
certificate. Configure proceeds to and stops only at missing SQLite3 headers
and a static Cell runtime.

The accepted 5,673-byte configure log has SHA-256
`7f278974509eba98f6433d9fe6cb1f281a23c0b43aaa5f45b3449fd30e3e3cb6`.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the clean EBOOT in four isolated runs
with a 60-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, all stages and semantic fields
set to one, API 504, the exact 64-bit ABI, and hash `6402ff7415297f97`.
Passing ignored evidence directories are `reports/runtime/wp450-final-rpcs3-1`
through `-4`.

The accepted fourth-run `result.txt` is 335 bytes / SHA-256
`f0088e08e7bfb2a5897125fd8bee7dfaf3b6d7aa38e0065286d128e14b04ab08`.
The 263-byte guest result has SHA-256
`c6859e570fd74dde6df1327c1ad6e9cad78c0435c4de497300a44427d2d4ec98`.
Both files are byte-identical across all four passes.

The complete host suite passes 16/16 in Release and 16/16 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset-audit test, and this
Lua contract.

Reproduce with `scripts/test-lua-wp450.sh`, prove the real OpenMW boundary
with `scripts/probe-openmw-lua-wp450.sh`, package with
`scripts/package-lua-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind lua`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: bundled sol3/OpenMW binding compilation, full engine Lua integration,
mod-script compatibility, final engine memory, OS-library sandbox behavior,
physical-console timing, 720p/60, 1080p/30, Move/camera behavior, or
frame-packed stereo performance.
