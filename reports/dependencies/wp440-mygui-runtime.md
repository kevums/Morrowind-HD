# WP-440 pinned Cell MyGUI runtime certificate

Status: exact host and PPU/RPCS3 MyGUI contracts passed; real OpenMW Cell
configure accepts MyGUI and pinned SDL2, then stops at OpenAL; full GUI
rendering, engine link, and hardware performance remain open

## Pinned source and license

MyGUI is pinned to version 3.4.3, matching OpenMW's dependency automation.
The 19,797,926-byte archive from
`https://github.com/MyGUI/mygui/archive/refs/tags/MyGUI3.4.3.zip` has SHA-256
`5dd90e8d2c069377f1690db075c9838086e540572e4d8ebdcddb6d76a25309c3`.
The 1,137-byte `COPYING.MIT` has SHA-256
`b1f990c5e6b217bd96b8b83be4627201cd0c566cb691b65140f8bdcb6c4397ee`.
No MyGUI source or binary archive is vendored and no MyGUI source overlay is
required.

## OpenMW use and build surface

OpenMW requires the static MyGUI engine and provides its own OSG-backed MyGUI
platform layer. WP-440 therefore builds `libMyGUIEngineStatic.a` with the
Dummy platform selected only to keep the standalone dependency free of an
extra rendering API. FreeType, Unicode, and XML are enabled. Plugins, demos,
tools, tests, wrappers, MSDF fonts, and obsolete APIs are disabled.

The PPU library uses the pinned portlibs FreeType 2.4.3 and zlib 1.2.11. The
host certificate uses the system FreeType and zlib only as a native semantic
comparison. The installed Cell archive still contains the full static engine;
the executable link uses section garbage collection.

## Cell libstdc++ constructor correction

The first full TrueType-font contract linked MyGUI successfully but hung
before `main`. Startup bisection proved Unicode, XML, value parsing, and
memory streams booted; adding `ResourceTrueTypeFont` pulled the standard
stream globals and reproduced the hang.

GCC 13.2's `globals_io.o` uses `.ctors.65445`, corresponding to initialization
priority 90. PSL1GHT/newlib's heap, syscall, glob-file, and metalock startup
uses priority 105. The PPU walks `.ctors` in reverse, so standard streams ran
before the platform runtime.

`scripts/make-ps3-libstdcxx-globals-object.sh` validates the pinned
47,815,242-byte `libstdc++.a` SHA-256
`fef14bffb43b3c5a46a4471abd0d871b4e702511b5c34a5203aad44336158f50`,
extracts the 28,488-byte `globals_io.o` SHA-256
`c574d13746cc8e209a06b68a3479a9ed503c3f581a9266efc06b95d20b7d2ef0`,
and renames only that constructor section to `.ctors.65425` (priority 110).
The generated 28,488-byte object has SHA-256
`63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536`.
The executable constructor table is checked so all four platform runtime
constructors occur after this entry in table order and therefore execute
before it. The object remains governed by GCC's GPLv3 plus Runtime Library
Exception; it is generated locally and not committed.

## Runtime contract

The contract validates MyGUI 3.4.3, static/plugin-disabled compile policy,
UTF-8 and Unicode code-point handling, XML load/save, fixed-pane coordinate,
alignment and colour values, `DataMemoryStream`, `ResourceTrueTypeFont`
configuration/ranges, and direct FreeType library initialization. The Cell
result is also exported through
`/dev_hdd0/tmp/openmw_ps3_wp440_mygui.txt`.

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| MyGUI version 3.4.3 | pass | pass |
| Static/plugins-disabled policy | pass | pass |
| Unicode round trip | pass | pass |
| XML load/save and fixed pane | pass | pass |
| Coordinate/alignment/colour values | pass | pass |
| Memory stream | pass | pass |
| TrueType-font object state/ranges | pass | pass |
| FreeType initialize/version/destroy | pass | pass |
| XML bytes | 85 | 85 |
| Semantic hash | `56b0ab04be70abf5` | `56b0ab04be70abf5` |

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libMyGUIEngineStatic.a` | 6,603,636 | `f06008d04095de59b301e7a347460a442bf30e4a2b35e4a6131d59237e1e675d` |
| Cell `libMyGUIEngineStatic.a` | 7,569,330 | `7e89f7213e366b7d1e5df77dc7d82d37553bcefec8f4909c8b2cf8927f9d832e` |
| Generated libstdc++ compatibility object | 28,488 | `63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536` |
| Host contract | 2,663,384 | `8509725fdf65cef6443ba2b7138dcf2b5b22df18532d5082305bc4afb02e5bf3` |
| Unstripped PPU contract | 11,693,584 | `d2710fe48c998d976a6aa687cd0936b6dcdb229b4031250afced53bed984f860` |
| Packaged linked ELF | 2,103,784 | `a02bc761482740abf95b46559df2ce85762f6fb697a8660d97bc627493131bbf` |
| EBOOT (accepted current SELF pack) | 699,504 | `e0710f4179063b1ec54172e689d3e59068eef96f32a04931590505b4a14daf48` |

`ppu-size` reports 1,928,615 text, 43,016 data, and 276,968 BSS bytes,
2,248,599 total. The gates are BSS below 512 KiB and total below 3 MiB.
Archive and executable hashes are observations, not path-independent
reproducibility claims; PSL1GHT SELF encryption is randomized.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` accepts the exact MyGUI 3.4.3
headers/static engine. It also selects the pinned PS3 SDL2 2.31.0 config from
`portlibs/ppu/lib/cmake/SDL2`. It stops only because OpenAL headers and a Cell
runtime have not been supplied.

The accepted 5,328-byte configure log has SHA-256
`3e1ec75661e0f71caf52ee94acfb7d980835a459ca0b79cec470e46068ee7f22`.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the clean EBOOT in four isolated runs
with a 90-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, the complete seven-stage trace,
all semantic fields set to one, 85 XML bytes, and hash
`56b0ab04be70abf5`. Passing ignored evidence directories are
`reports/runtime/wp440-final-rpcs3-1` through `-4`.

The accepted fourth-run `result.txt` is 342 bytes / SHA-256
`802b06c1480f2c93038a880e8864a5cf2478599c836395e4b5cd988f36372643`.
The 204-byte guest result has SHA-256
`14705e25f0ddcfaaf0f126d57963af0251aa31cd3597a1087c1d1df339857545`.

The complete host suite passes 16/16 in Release and 16/16 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset-audit test, and this
MyGUI contract.

Reproduce with `scripts/test-mygui-wp440.sh`, prove the real OpenMW boundary
with `scripts/probe-openmw-mygui-wp440.sh`, package with
`scripts/package-mygui-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind mygui`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: live OSG-backed GUI/font-atlas rendering, OpenAL, full OpenMW link,
final engine memory, physical-console timing, 720p/60, 1080p/30,
Move/camera behavior, or frame-packed stereo performance.
