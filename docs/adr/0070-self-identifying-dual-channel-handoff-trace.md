# ADR-0070: Make the hardware handoff diagnostic self-identifying and dual-channel

- Status: accepted; physical trace pending
- Date: 2026-08-20
- Work package: WP-660

## Context

The physical WP-625 Start Game run again went black and returned to XMB. Its
dedicated `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt` file was not
present, even though the already established WP-530 startup trace was updated
through coarse renderer-handoff sequence 6. The WP-625 EBOOT contains the
dedicated filename and checkpoint format, and the source records coarse
sequence 6 immediately before its first exact checkpoint.

This leaves two credible ambiguities: the dedicated filename did not become a
durable file on the console, or the installed `OMWP00010` EBOOT was not the
intended diagnostic. WP-625 reused the generic XMB title and old `00.57`
metadata, so the installed package could not be distinguished visually.

## Decision

Keep the 32-stage WP-625 checkpoint schema, but append every checkpoint to two
independent paths:

- the dedicated WP-625 handoff trace; and
- the already-proven WP-530 startup trace.

Each append opens in binary append mode and closes before execution continues.
The diagnostic proceeds when at least one channel completes a durable write,
and its stdout marker reports the success of each channel independently. The
host decoder accepts valid schema-1 WP-530 startup records as companion lines,
while retaining strict rejection of unknown or malformed input.

Package the corrected engine as WP-660 v1.18 with XMB title
`OpenMW PS3 WP660 Handoff Trace` and application/version `01.18`. The normal
runtime packager now permits an explicitly selected repository-owned SFO
template and nonempty title; its existing defaults are unchanged.

## Consequences

One failed trace filename can no longer erase the exact crash boundary, and the
tester can confirm the installed diagnostic before launching it. The package
remains an engine-only overlay for `OMWP00010`, so the verified WP-620 owner
content stays installed and no proprietary data enters the artifact.

WP-660 includes the subsequent WP-655 transactional video transition source,
but this package does not claim that transition or gameplay works on hardware.
The next physical result must come from an XMB entry bearing the exact WP-660
title and must return the WP-530 fallback trace. Only then can the failing
handoff operation be fixed or the instrumentation move into OpenMW engine entry.

## Revisit trigger

Decode the returned WP-660 trace. If neither path exists despite the exact XMB
identity, move the durable checkpoint ahead of coarse sequence 6 or use a
single pre-opened trace descriptor. If exact checkpoints complete, retire this
diagnostic metadata after the physical renderer handoff is stable.
