# WP-380 pinned ICU and Cell thread-runtime certificate

Status: host tools/data passed; PPU configured; C++ thread runtime blocked

ICU 70.1 was pinned from OpenMW's exact `release-70-1` fallback. The
70,539,707-byte archive matches upstream MD5
`49d5e2e5bab93ae1a4b56e916150544c` and locally recorded SHA-512
`89c072d13638fc344c9b6ae70093ca15eb3bf55c64986d3c92bb43f7432dc63d4796f6f43ee717b40d500859eee30d7b7b740bd68c9b36224ea7b2eea384c72a`.
The build retains ICU's Unicode copyright and permission notice plus bundled
third-party notices.

The matching GNU 13.3.0 Linux build used OpenMW's 575-byte
`extern/icufilters.json` (SHA-256
`74cfe8f69cce419c5b83265f776d0ea03602b948dd28e8aa3604d8105f011e5f`)
and completed static host tools/data. Observed outputs were:

| Host archive | Bytes | Observed SHA-256 |
|---|---:|---|
| `libicuuc.a` | 5,082,586 | `ae1438d6da8f7e7dfe917ab00dd8bdd26f989a7d8d365e18a8e9904b41f7fe84` |
| `libicui18n.a` | 10,428,966 | `7918445cdde596b6862445ba4ace947ee1a3f6f000f738f2e9122e1215ea0460` |
| `libicudata.a` | 9,869,436 | `1a5f44015ca3ce21cedc4fe624d8b456b3b1f9a0abd205f9b7a33c7062ec55ef` |

These archive hashes are observations, not reproducible binary claims;
archive member metadata can vary. Shared libraries, tests, samples, `icuio`,
extras, and target tools were disabled.

The unmodified ICU target configure completed for
`powerpc64-ps3-elf`, reported 64-bit big-endian, and found
`pthread_attr_init` in the portlibs `libpthread.a`. ICU lacks a PS3 host
fragment, so the audit supplied its documented generic starting point through
`icu_cv_host_frag=mh-linux`; feature checks still disabled unavailable target
facilities such as `dlopen`, `mmap`, `popen`, and `timezone`.

The 1,096,980-byte pthread archive is real and linkable (SHA-256
`537f75428edb777fe12f80ea569932f0b6917064c091a5fbc8b3781bc3b94327`).
The failure occurs one layer above it: Cell GCC 13.2.0 reports
`Thread model: single`, target libstdc++ does not define
`_GLIBCXX_HAS_GTHREADS`, and ICU compilation stops at
`common/umutex.h:243` with `std::mutex` absent.

That is a general engine boundary. At the pinned sources, the OpenMW
`apps/` and `components/` trees contain the audited C++ concurrency references
across 61 files (196 matches); OpenMW-VR contains them across 67 files (207
matches).
Defining `_GLIBCXX_HAS_GTHREADS` would select the current no-op gthread backend
and is explicitly rejected. An ICU-only mutex shim is also rejected because
it would not supply the thread/future/condition-variable semantics used by the
engine and its renderer stack.

Reproduce the bounded result with `scripts/audit-icu-wp380.sh`. On the current
toolchain, the script succeeds only after proving the known thread-runtime
boundary; a completed target ICU build is treated as a state change requiring
new certification. The next work package validates portlibs pthread behavior
as a native PPU executable in RPCS3 before any libstdc++ supplement or rebuild.

Not claimed: target ICU archives, OpenMW configuration or linkage, OSG thread
support, target localization correctness, memory/performance budgets,
physical-PS3 execution, or a production toolchain fix.
