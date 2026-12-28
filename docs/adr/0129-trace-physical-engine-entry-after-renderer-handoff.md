# ADR 0129: Trace physical engine entry after renderer handoff

## Context

WP941 single-player still returned to XMB after Start Game on physical PS3. Its
byte-exact trace set is materially later than WP939: the 1080p-to-720p video
transition was accepted, all 27 native RSX initialization records completed,
and the latest WP625 handoff attempt recorded every required completion plus a
true return from `GameShell::begin()`.

The first unobserved region is therefore `Debug::wrapApplication`,
`runApplication`, and early OpenMW engine construction. Existing renderer,
display, input, session selection, and content diagnostics cannot divide that
region further.

## Decision

Add a durable schema-1 engine-entry trace at
`/dev_hdd0/tmp/openmw_ps3_wp942_engine_trace.txt`. Replace the file only after
the shared renderer handoff returns successfully, then append ordered records
for wrapper entry, platform initialization, OSG notification setup,
configuration-manager and engine construction, option parsing, plugin checks,
`Engine::go()`, and normal returns.

The trace is diagnostic only and does not change the success criteria or
exception handling of OpenMW startup.

## Evidence

The WP941 physical trace set is archived at
`reports/runtime/wp941-hardware-xmb-0001`. Its confirmation is advisory and
accepted, its video transition completes, its RSX trace completes all 27
records, and handoff attempt 6 ends with `begin_return=1`.

The exact WP942 EBOOT
`401426ffe943a369b120ce32bf80713fb1cf723335f42ffca71dea66f39d3cdd`
passed the forced-1080p static-interpreter gate at
`reports/runtime/wp942-owned-goty-engine-entry-trace-rpcs3-0001`. The trace
reached stage 13 (`EngineGoBegin`); the same run loaded all three owned GOTY
masters, activated `Unknown Shipwreck, Cabin`, presented 15 world draws with
353 geometry uploads, and produced an independently verified 1280x720
readback with 8,734 nonblack pixels. There were no fatal or `ENOMEM` lines.

## Consequences

One new single-player physical diagnostic package is justified. RPCS3 remains
implementation evidence, not physical proof, and the physical
single-player start-to-visible-world gate remains open. WP935 TES3MP remains
physically untested and is not reissued while the shared ordinary-PS3 startup
path is unresolved. CECHA/B remains deferred.
