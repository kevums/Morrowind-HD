# WP-430 static Cell OSG plugin certificate

Status: host and PPU/RPCS3 static plugin registration and codec contracts
passed; VFS-backed game-asset loading, full-engine link, and hardware
performance remain open

## Pinned inputs and licenses

OpenSceneGraph remains pinned to 3.6.5 commit
`a827840baf0786d72e11ac16d5338a4ee25779db`. The 5,783,343-byte source
archive has SHA-256
`8f6897a3831464981796269c5536fe64ffb55842c4a159e1b441738e432b8994`.
OSG and OpenThreads use OSGPL 1.0, based on LGPL 2.1 with the wxWindows
exception. Source and license provenance, plus the unchanged WP-420 and
WP-425 Cell overlays, are inherited from their accepted certificates.

The additive 1,092-byte OpenMW audit overlay has SHA-256
`4a7f2326a2ad2b42550a9f24d25a36db86170234dbdd772f98404a8067136d87`.
It changes only `OPENMW_PS3_NATIVE_RSX_DEPENDENCY_AUDIT` builds: DAE is
removed from static OSG plugin discovery and COLLADA is not searched.
Desktop behavior remains unchanged.

The codec link uses the pinned toolchain's Cell portlibs: FreeType 2.4.3
(FreeType License/GPLv2), libjpeg 8 (IJG license), libpng 1.4.4 (libpng
license), and zlib 1.2.11 (zlib license). Their archive SHA-256 identities are
`30e4f6463a189087c1f27b5652cd9cd110fd9d0e84143f806f41a1320198f803`,
`38fb5758f07463b12bb4e80e638aac0fd27028962a3164e07df37d05ef94099d`,
`4765a39fd3914a3f9e9f42291f57b56f6c2c0c2de4670cfa5b329795c80e252a`,
and `a2265cf7f02a75ebc9ff1a9237694090b2b43fcef97ec8031de51881c210b967`
respectively. They are linked inputs, not newly vendored repository content.

## Legal GOTY asset inventory

`tools/audit_goty_osg_assets.py` reads loose filenames and TES3 BSA directory
tables without extracting files or reporting the user's source path.

| Archive | Bytes | Entries | Relevant contents | SHA-256 |
|---|---:|---:|---|---|
| `Morrowind.bsa` | 310,459,500 | 11,090 | 5,187 DDS; 5,798 NIF; 97 KF; 5 PSO; 3 VSO | `3dcd5e6bfa08245521a53374bf733ee5c920df49103898a15aa31144ad64cf48` |
| `Tribunal.bsa` | 64,986,032 | 1,174 | 522 DDS; 621 NIF; 31 KF | `3901e7a146f7a64a4ae9534c80d5974f7ab15adf5c48c4561d9313c0f7831d69` |
| `Bloodmoon.bsa` | 118,425,318 | 1,545 | 610 DDS; 901 NIF; 34 KF | `7c20956791400d958cb407f0b7c1c19ceaf46719df7eb724d0b450299360bd7c` |

The three archives contain 13,809 entries: 6,319 DDS, 7,320 NIF, 162 KF,
5 PSO, and 3 VSO. The 7,212 loose entries include 12 TGA assets. The audited
baseline has zero BMP, DAE, JPEG/JPG, PNG, OSG/OSGB/OSGT/OSGX, or TTF assets.

The retained surface is BMP, DDS, FreeType, JPEG, OSG, PNG,
`serializers_osg`, and TGA. DDS and TGA directly cover GOTY. The remaining
plugins preserve OpenMW's configured serialization/font surface and normal
mod/Tamriel Rebuilt compatibility. DAE alone is omitted because the legal
baseline supplies no evidence for it and it would introduce COLLADA DOM.

## Static plugin and codec contract

The eight archives are whole-archive linked so static initializers register
all readers/writers. The probe creates a 4x4 RGB image and performs in-memory
BMP, DDS, JPEG, PNG, and TGA write/read round-trips. It also verifies the
FreeType reader, OSG reader/writer, serializer registration, and an OSGT node
graph round-trip.

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Registered plugins | 8 | 8 |
| Image round-trips | 5 | 5 |
| BMP/DDS/FreeType/JPEG/OSG/PNG/serializer/TGA | all pass | all pass |
| Encoded bytes (diagnostic only) | 1,153 | 1,158 |
| GL shim calls | 0 | 0 |
| API errors | 0 | 0 |
| Semantic hash | `ff072dbe3b808c99` | `ff072dbe3b808c99` |

Encoded byte count is intentionally excluded from the semantic hash. The
five-byte host/Cell difference is codec output detail, while decoded image
semantics and registration results are identical.

The accepted Cell plugin archives are:

| Plugin | Bytes | SHA-256 |
|---|---:|---|
| BMP | 74,502 | `c32785653edae846fa2c571b6e7b4c6b8a014af633c4784feb59641c30b447b5` |
| DDS | 107,416 | `eabfc53b24334d19bf39c8301327c3362fc7a081c60214f98560823aa2832e40` |
| FreeType | 193,112 | `8988daf6cc4eeed12cdb271810009788056132bbcc157ed1db4143f9d195bd40` |
| JPEG | 104,230 | `1668eaa5c85763c7a70b706f3b2e8f8f6d1059815856968e2a51f1e17a3db943` |
| OSG | 440,432 | `94a1df5010c01d73730f595828afd0f7f1607900ce49fac0da1af9aab6fd3bb3` |
| PNG | 83,854 | `823e6a37d9671fb6a7e59fb518b23ebe7692499343a956974b05362b6b6a5fa3` |
| OSG serializers | 11,225,904 | `c9500f7591d3453f6babc5b341aff58e9fd70587caa4b94a75d719fc2efddc4b` |
| TGA | 74,488 | `c9a321eebc7bdb20bc0b2a339a24a9c6b0e03daf4cf6a71c5368ef3c213d87fc` |

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host plugin contract | 6,233,272 | `198c09e209b488e356bc4cab218a2a0795782996668e23113a48d24cba955eac` |
| Unstripped PPU plugin contract | 19,618,992 | `708e3438afd1b1f21cd754684ee4f6c9167d3be010e464cf1b27e5ddeb431682` |
| Packaged linked ELF | 8,398,152 | `54e5143ef843d340a5eb4f701211ed36b0ab94561fe03e45c4e3bb934ac30a31` |
| EBOOT (accepted current SELF pack) | 2,604,112 | `203c556cb0a7dba668b75a77f3e8f5fc795beb9bfaba57886f252ce232bda18c` |

`ppu-size` reports 8,028,575 text, 319,000 data, and 284,312 BSS bytes,
8,631,887 total. The gates are BSS below 512 KiB and total below 10 MiB.
Binary hashes are observations, not path-independent reproducibility claims;
PSL1GHT SELF encryption is randomized.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW commit
`f4bec41444214a7903bebd178389ca22ca13f646` uses the exact clean WP-430
Cell prefix. It finds OSG 3.6.5, OpenThreads, all ten requested OSG nodekits,
and the eight retained static plugins. It performs no COLLADA discovery and
does not request DAE. Its next failure is only Boost 1.70 or newer for Cell.

The 5,320-byte configure log has SHA-256
`60a1ba9a238e17d589cb405ad41618d280bd73b6ed6a68a685008c48afb6d34d`.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the final EBOOT in four isolated runs
with a 300-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, eight registrations, five
round-trips, zero GL calls, zero API errors, and semantic hash
`ff072dbe3b808c99`. Passing ignored evidence directories are
`reports/runtime/wp430-final-rpcs3-run-1` through `-4`.

The accepted fourth-run `result.txt` is 347 bytes / SHA-256
`bdd71dfc02a429776401495364752c18140c1525efccb07c6929ba61e257ce94`.
The 222-byte guest result has SHA-256
`9c2e30d04ead50ac62cd54bc0918a8f363fad85ceca0a335d97be452b6b46e50`.

The complete host suite passes 16/16 in Release and 16/16 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset-audit test, and this
plugin contract.

Reproduce with `scripts/test-osg-plugins-wp430.sh`, prove the real OpenMW
boundary with `scripts/probe-openmw-osg-plugins-wp430.sh`, package with
`scripts/package-osg-plugins-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind osgplugins`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: OSG/OpenMW VFS-backed legal game-asset loading, NIF integration
through this plugin surface, MyGUI, the full OpenMW link, physical-console
timing, final game footprint, 720p/60, 1080p/30, or frame-packed 3D
performance.
