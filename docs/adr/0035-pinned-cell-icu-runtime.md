# ADR 0035: Pinned Cell ICU localization runtime

- Status: accepted
- Date: 2026-08-14
- Work package: WP-405

## Context

WP-380 pinned ICU 70.1 and OpenMW's `extern/icufilters.json`, but the Cell
build stopped because the installed target libstdc++ had no real C++ thread
runtime. WP-395 supplied and validated the bounded gthread/libstdc++ supplement
needed to resume the cross build.

OpenMW's audited localization surface constructs `icu::MessageFormat` objects
from `UnicodeString` patterns and `Locale` values, then formats named
`Formattable` arguments. The OpenMW filter intentionally removes broad ICU
features such as converters and collation. A useful target contract therefore
has to exercise the APIs OpenMW actually consumes without treating excluded
data as a port failure.

The ICU target build labels its archive `icudt70b.dat`, but the first generated
artifact retained the little-endian package header. Loading it on the
big-endian PPU correctly returned `U_INVALID_FORMAT_ERROR`; the filename alone
is not sufficient evidence of byte order.

## Decision

Pin the upstream `release-70-1` source archive and OpenMW's exact data filter.
Build static `uc` and `i18n` archives with stub `data`, using matching native
70.1 cross-build tools and the WP-395 private Cell thread runtime. Pass the ICU
common and i18n header roots explicitly so host system headers cannot leak into
the target compile.

Generate the filtered little-endian archive in the native build, convert it
explicitly with ICU 70.1 `icupkg -tb`, and reject the result unless the ICU data
header's endian byte is one. Stage the resulting `icudt70b.dat` beside the PPU
executable and load `/app_home/icudt70b.dat` into 16-byte-aligned memory. After
`udata_setCommonData`, select `UDATA_NO_FILES` so all later ICU access uses the
validated in-memory package.

The host and PPU contracts require:

- ICU code version 70.1 and the expected common-data package;
- UTF-8/UTF-16 round trip, NFC normalization, and Turkish locale casing;
- named plural `MessageFormat` output matching OpenMW's localization use; and
- four joined C++ workers completing 64 iterations each of normalization,
  casing, and message formatting with no ICU failures.

Treat negative ICU warning codes such as `U_USING_DEFAULT_WARNING` as success,
as ICU specifies. With the filtered locale set, a fallback warning is expected
and is not an API failure.

## Consequences

The native and Cell contracts both pass all checks with semantic hash
`1683019bc849d934`. RPCS3 0.0.42-19745-2dc6cf01 loads all 9,868,400 bytes of
the big-endian archive, completes 256/256 concurrent iterations, joins all four
workers, and reports zero guest failures. The target localization prerequisite
is therefore closed.

The external archive costs approximately 9.41 MiB before filesystem or package
compression. The unstripped contract ELF reports 3,799,173 text, 89,770 data,
and 279,936 BSS bytes; full ICU static archives remain substantially larger
than the linked contract. Link-time garbage collection and representative
engine footprint measurements remain mandatory.

Converters, collation, transliteration, and other data removed by OpenMW's
filter are not certified. Nor does this decision certify every locale string,
full OpenMW configuration/linking, OSG or MyGUI, game-data compatibility,
physical-console timing, final memory budgets, or any display frame-rate
target.

RPCS3 retains unrelated PSL1GHT/newlib startup and post-success file-descriptor
and shared-memory cleanup noise. The contract result, guest result file, thread
joins, and ICU API status do not show an ICU or gthread failure. No physical
PS3 test is needed for this dependency gate; hardware timing becomes relevant
after ICU is linked into a representative engine workload.

## Revisit trigger

Re-run WP-405 if ICU, the OpenMW filter, native tools, endian conversion,
compiler, C++ thread runtime, PSL1GHT, target flags, data-loading policy, or
contract changes. Reopen the decision if OpenMW starts using an ICU facility
excluded by the filter or if representative engine linking exceeds the PS3
memory/footprint budget.
