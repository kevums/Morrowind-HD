# WP-435 pinned Cell Boost runtime certificate

Status: exact host and PPU/RPCS3 Boost runtime contracts passed; real OpenMW
Cell configure accepts Boost and now stops at MyGUI; full-engine link and
hardware performance remain open

## Pinned source and license

Boost is pinned to version 1.75.0, matching OpenMW's dependency automation.
The official 143,817,536-byte archive from
`https://archives.boost.io/release/1.75.0/source/boost_1_75_0.tar.gz` has
SHA-256
`aeb26f80e80945e82ee93e5939baebdca47b9dee80a07d3144be1e1a6a66dd6a`.
The 1,338-byte `LICENSE_1_0.txt` has SHA-256
`c9bff75738922193e67fa726fa225535870d2aa1059f91452c411736284ad566`
and grants the Boost Software License 1.0. No Boost source or binary archive
is vendored in this repository.

The 1,096-byte bounded Cell overlay has SHA-256
`82f11bb739ecf66e9a854158780ca32e8c175190ea5315958d243c859d913f5c`.
It declares the PSL1GHT Cell platform/pthread capability only under
`__lv2ppu__`, and adds an opt-out for the Iostreams mapped-file translation
unit. Host source behavior is unchanged.

## OpenMW use inventory

OpenMW requests exactly `iostreams` and `program_options`. Program Options is
used by the game startup and configuration surfaces. The only direct
Iostreams use is `components/debug/debugging.cpp`: custom sinks and stream
buffers. A complete application/component scan finds no Boost mapped-file or
compression-filter use. Therefore the Cell build contains
`file_descriptor.o` but omits `mapped_file.o`, zlib, bzip2, LZMA, and Zstd
backends.

The accepted Cell archives contain these members:

- Iostreams: `file_descriptor.o`
- Program Options: `cmdline.o`, `config_file.o`, `options_description.o`,
  `parsers.o`, `variables_map.o`, `value_semantic.o`,
  `positional_options.o`, `utf8_codecvt_facet.o`, `convert.o`, `winmain.o`,
  and `split.o`

## Cell adaptations and ABI finding

Boost.Build is configured for `target-os=elf`, `architecture=power`,
`address-model=64`, `binary-format=elf`, `abi=sysv`, static link/runtime, and
`threading=multi`. The WP-395 gthread header is placed before libstdc++, with
the corresponding pthread headers and `_GLIBCXX_HAS_GTHREADS` feature macros.
Installed Boost headers report version 107500, platform `PSL1GHT Cell PPU`,
`BOOST_HAS_THREADS`, and `BOOST_HAS_PTHREADS`, with no
`BOOST_DISABLE_THREADS`.

Boost.Build injects `-pthread`, which PPU GCC rejects. The compiler wrapper
removes only that exact token and forwards everything else unchanged. The
actual pthread/gthread runtime remains compiled and linked.

An initial strict `c++20` archive exported
`boost::iostreams::file_descriptor::seek(long, ...)`, while OpenMW's required
PS3 `gnu++20` mode requested `seek(long long, ...)`. Both types are 64-bit on
the PPU, but the different mangled names fail to link. The final Boost config
places `-std=gnu++20` after Boost.Build's dialect flag and the certificate
requires the `long long` symbol before the contract link.

## Runtime contract

The contract validates the exact version/platform/thread macros, required and
boolean command-line options, config-file parsing, unknown-option exceptions,
and compiled `file_descriptor_sink` output. It writes a 32-byte payload,
reads it back, compares every byte, and removes the payload. The Cell result
is also exported through `/dev_hdd0/tmp/openmw_ps3_wp435_boost.txt`.

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Boost version 1.75.0 | pass | pass |
| Platform contract | pass | pass |
| Threads/pthreads enabled | pass | pass |
| Command-line parse | pass | pass |
| Config-file parse | pass | pass |
| Unknown-option exception | pass | pass |
| Compiled Iostreams file I/O | pass | pass |
| Payload bytes | 32 | 32 |
| Semantic hash | `c0ca5cb1a89e08b1` | `c0ca5cb1a89e08b1` |

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libboost_iostreams.a` | 294,416 | `9946b70c9227fd575d560c2cf4b85dd7cf3f4140ee9dc7714bd0a16e30c88652` |
| Host `libboost_program_options.a` | 1,206,006 | `f29c1b26c547f556f6feef8c11b08b32b7a841f28c8b77c24142bab466782d62` |
| Cell `libboost_iostreams.a` | 99,830 | `c33f950858722bea4a58b942696f46e888ca2d0ac52cd8bebfa57fdc74bed9a8` |
| Cell `libboost_program_options.a` | 1,391,612 | `a4fecfc1915c28f1698f89851499017598995f270dcf08ff53d878438da35e68` |
| Host contract | 621,944 | `e0aaa18d6f6b491003c62beeb23cfc6f303a91444413193f9126b31a15a039e9` |
| Unstripped PPU contract | 10,688,248 | `ce01ffa7b9a8c581a680d7c78b70f37d9a2943cba2105bd35062994825f2615f` |
| Packaged linked ELF | 1,383,040 | `0f53d0b12ba5a848bef8245165f9a9f9f5e847c61f50bbfc4cffddf64fc39cff` |
| EBOOT (accepted current SELF pack) | 459,280 | `98b3c51f8194884e8cec6834f170cbb46662ec64d948ad0ea5dc4aed57e7f1e4` |

`ppu-size` reports 1,229,943 text, 40,248 data, and 272,488 BSS bytes,
1,542,679 total. The gates are BSS below 512 KiB and total below 3 MiB.
Archive and executable hashes are observations, not path-independent
reproducibility claims; PSL1GHT SELF encryption is randomized.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` accepts Boost 1.75.0,
`boost_headers`, `boost_iostreams`, `boost_program_options`, and the static
C++ runtime variant. It then fails only because MyGUI development headers and
a static Cell runtime have not yet been supplied.

The 5,932-byte configure log has SHA-256
`8649daecba8c5a121fafa2f65673d2be9be813ac507b54edb2f84833e96fcf35`.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the final EBOOT in four isolated runs
with a 60-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, all runtime checks set to one,
32 payload bytes, and semantic hash `c0ca5cb1a89e08b1`. Passing ignored
evidence directories are `reports/runtime/wp435-final-rpcs3-run-1` through
`-4`.

The accepted fourth-run `result.txt` is 338 bytes / SHA-256
`c1a6984a41e95d40684cd35eac9c45877a6be55606ab795698695ac9a9579b16`.
The 204-byte guest result has SHA-256
`08d935ae35d1107091adff2428ee4a0cc136c85cff68693c8f115051f4d0d758`.

The complete host suite passes 16/16 in Release and 16/16 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset-audit test, and this
Boost contract.

Reproduce with `scripts/test-boost-wp435.sh`, prove the real OpenMW boundary
with `scripts/probe-openmw-boost-wp435.sh`, package with
`scripts/package-boost-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind boost`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: MyGUI, SDL, Lua, the full OpenMW link, final engine memory,
physical-console timing, 720p/60, 1080p/30, Move/camera behavior, or
frame-packed stereo performance.
