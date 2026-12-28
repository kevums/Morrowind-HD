# ADR 0309: Use proven stdio for existing physical traces

## Status

Accepted for the WP1151 implementation and WP1152 v1.90 hardware gate.

## Context

WP1150 v1.89 ran on physical PS3, as proven by the installed-root record with
`schema=3 build=1149`, but still returned to XMB. Its raw LV2 open/write/fsync
path passed RPCS3 and then failed to replace the pre-existing engine trace on
hardware. The supplied `wp942` file remained byte-identical to WP1148.

Two independent physical observations support newlib stdio instead. WP1148
successfully replaced the existing engine trace through `fopen`/`fprintf`/
`fclose`, and the SDOJ PS3 port persists its options through `fopen`/`fwrite`/
`fflush`/`fclose` in `F:/DEV/SDOJ/work/sdoj-ps3/source/main.c`.

## Decision

Replace the raw LV2 writer with the proven stdio sequence. Flush and close after
every record. Mirror each engine, parse-options, settings, and exception record
into both existing physical files:

- `/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

Truncate `wp942` at the first engine stage and append thereafter. Preserve the
installed-root identity line, then append the same diagnostic records to
`wp1143`. Success in either existing file is sufficient.

## Consequences

The next physical result has two independent, already-proven destinations for
the option-parsing exception. RPCS3 remains useful for verifying the record
contract, but its acceptance of filesystem syscalls is not physical proof.

TES3MP remains excluded. The active hardware gate is still the base single-player
path to the authentic OpenMW menu and the shipwreck-cabin save.
