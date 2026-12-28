# WP-405 Cell ICU localization runtime certificate

Status: host and PPU/RPCS3 ICU 70.1 localization contracts passed; OpenMW ICU
prerequisite passed; full-engine integration and footprint gates remain open

## Pinned inputs

| Input | Bytes | Identity |
|---|---:|---|
| ICU `release-70-1` archive | 70,539,707 | SHA-256 `4013d7aff8a34bae410664bdb16554d7eda03654b22627b9284ab55a685492d4`; SHA-512 `89c072d13638fc344c9b6ae70093ca15eb3bf55c64986d3c92bb43f7432dc63d4796f6f43ee717b40d500859eee30d7b7b740bd68c9b36224ea7b2eea384c72a`; upstream MD5 `49d5e2e5bab93ae1a4b56e916150544c` |
| OpenMW `extern/icufilters.json` | 575 | SHA-256 `74cfe8f69cce419c5b83265f776d0ea03602b948dd28e8aa3604d8105f011e5f` |
| ICU contract source | 12,796 | SHA-256 `6cf2e390839567fa57bd52c3485b4ced6caacfa167d026833fe5d3ef5b796a56` |
| ICU contract header | 765 | SHA-256 `0b114c9d0f6b6002e894d7ce5e9fd5543b5d565781d0da1e97b8c5d8dc186027` |

ICU 70.1 is retained under its Unicode copyright and permission notice, with
the source distribution's bundled third-party notices. The exact OpenMW filter
excludes unused converter, collation, transliteration, break-iterator, and
related data. The contract is aligned with OpenMW's audited localization use:
`MessageFormat`, `UnicodeString`, `Locale`, and `Formattable`, supplemented by
UTF conversion, normalization, locale casing, and concurrent access checks.

## Build and data policy

The clean workflow builds static native ICU tools/data, then cross-compiles
static `i18n`, `uc`, and stub `data` archives for `powerpc64-ps3-elf` using the
WP-395 gthread supplement and pinned PTE library. Both common and i18n include
roots are explicit. The native filtered `icudt70l.dat` is converted by the
matching ICU 70.1 `icupkg -tb`; the workflow rejects a result whose ICU header
does not identify big-endian data.

The PPU package stages the verified archive at `/app_home/icudt70b.dat`. The
contract reads it into 16-byte-aligned memory, registers it through
`udata_setCommonData`, and selects `UDATA_NO_FILES`.

| Data archive | Bytes | SHA-256 |
|---|---:|---|
| Native filtered `icudt70l.dat` | 9,868,400 | `038838b24b66dd3b8fe334da9584444464b1876f98be924aa67161de25442170` |
| Converted PPU `icudt70b.dat` | 9,868,400 | `c187b1558fbad38c4c8bb94fa90bbe66012e138669518edb60b10f79574d4786` |

The original target-generated file had little-endian header byte zero despite
its `b` filename and failed with `U_INVALID_FORMAT_ERROR`. The accepted file
has header byte one after explicit conversion. This failed prototype is not an
accepted artifact.

## Contract result

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| ICU code version | 70.1 | 70.1 |
| Common data loaded | pass | pass, 9,868,400 bytes |
| UTF-8/UTF-16 round trip | pass | pass |
| NFC normalization | pass | pass |
| Turkish locale casing | pass | pass |
| Named plural message format | pass | pass |
| Workers created / joined | 4 / 4 | 4 / 4 |
| Concurrent iterations | 256 / 256 | 256 / 256 |
| API errors | 0 | 0 |
| Semantic hash | `1683019bc849d934` | `1683019bc849d934` |

`U_USING_DEFAULT_WARNING` is the observed message-format status. It is a
negative ICU warning code for successful fallback, not `U_FAILURE`, and is
expected with the filtered locale package.

## Observed clean-build artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libicui18n.a` | 10,428,966 | `7918445cdde596b6862445ba4ace947ee1a3f6f000f738f2e9122e1215ea0460` |
| Host `libicuuc.a` | 5,082,842 | `17206c971b7014fc2e8df19ac73c46e4760d5cacbce9b55388221fdfe5ceebe4` |
| Host stub `libicudata.a` | 1,260 | `78c3192853d6b1b4d4334f74f158aa660ff5ad3530e5aaecf0a42aa3ba1b96b8` |
| Host contract | 4,338,216 | `4ed2aca7b0cbc3dc5938564c8545fdb6d4a3d27cc25120e4670f67a1b140318d` |
| PPU `libicui18n.a` | 10,892,670 | `d2bafaad5727bb1a8d1452c9251cfc85cf861a5556dc9d6de8e08a6e26585037` |
| PPU `libicuuc.a` | 5,574,314 | `a279fc10c908fb6e9e19f84a46ff6e062dea8f9c6842d217987f101fb2801eed` |
| PPU stub `libicudata.a` | 1,164 | `e631590e9fcd3a2d72b9eff9c92c39c480ff330e053dd7dbf27ee3abc84c6494` |
| Unstripped PPU ELF | 14,173,768 | `2d625923103a4236e1145ef2294e292dba89a84e6bf865e2786aafbf4518b341` |
| Packaged linked ELF | 4,004,576 | `c37710e11ba5ea345d7159ab297c9f3cdedd9d12fc5c0d7087b773fb49cb76b5` |
| EBOOT | 1,604,864 | `5e9779b4351adcdfff09ca7267cfcb94edc3f75c6d8066aaf5d16e26c374925c` |

`ppu-size` reports 3,799,173 text, 89,770 data, and 279,936 BSS bytes for
the unstripped ELF. Source/build paths are present in debug data, and NPDRM
packaging need not be bit-reproducible, so archive and binary hashes are
observations from the clean build rather than path-independent promises.

## RPCS3 evidence

Pinned RPCS3 0.0.42-19745-2dc6cf01 completed before the 120-second timeout,
found the closed guest result file, and reported zero guest failures. Evidence
is retained in the ignored `reports/runtime/wp405-rpcs3-final-clean` directory.

| Evidence | SHA-256 |
|---|---|
| `TTY.log` | `f4133fe4a0dfe1a59f22ea8dc6105b63394e9182f356f07f4e7efa00ef6ca791` |
| `RPCS3.log` | `6d82759fdd8244d021cdd3f3c0ad008e8572cc9a81c32bd64ebdffac2ffe9f20` |
| `result.txt` | `5ae192cfc4708ca1a23c045344cd87408b6f456929d178334b2a63f21f30cf81` |
| Guest result | `124c50ace2cadb716c643b46e16d3b0b392440d82a7fd5e8509fcda66022cde0` |

The final log records 9,639 `sys_fs_read` calls while stdio loads the external
archive; four PPU thread creates, starts, exits, and joins; 215 semaphore posts;
and 178 semaphore waits. It contains no join error and no semaphore try-wait,
thread-yield, priority-query, or semaphore-value polling path.

RPCS3 also records `_sys_process_get_paramsfo` `CELL_ENOENT` at startup,
`sys_fs_fstat`/standard-descriptor `CELL_EBADF`, and shared-memory cleanup
`CELL_EINVAL`/`CELL_ESRCH` after success. These are retained as
PSL1GHT/newlib/RPCS3 integration noise; none changes the guest contract result.

## Regression and remaining gates

- 14/14 host Release tests pass.
- 14/14 host ASan/UBSan tests pass.
- Established Cell C++20, Move, and pre-game probes rebuild successfully.

Reproduce the clean cross build with `scripts/test-icu-wp405.sh`, package with
`scripts/package-icu-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind icu`. The workflow defaults to an
external cache so the rolling repository baseline remains compact.

No physical-PS3 check is required now. Not claimed: a complete OpenMW target
configuration or link, OSG/MyGUI runtime support, exhaustive locale or game
content validation, physical-console timing, final linked-game footprint,
720p/60 performance, 1080p/30 performance, or frame-packed stereo performance.
