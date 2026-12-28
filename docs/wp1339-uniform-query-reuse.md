# WP1339 uniform query reuse

WP1338 places 55.25% of measured rendering CPU wall time in bindings,
lighting and view resolution. Those stages share `resolvedUniform`, which
passes a C string to OSG's `getUniformPair(const std::string&)` inside the
inherited StateSet loop. A long name therefore constructs and destroys a
temporary string for every visited StateSet, including missing lookups.

WP1339 changes the private resolver parameter to `const std::string&`.
Existing callers construct the query once at the call boundary and reuse
it throughout the loop. Callers with an existing string require no new
query allocation. The resolver body is unchanged: every StateSet is still
examined, live values are read, and OVERRIDE/PROTECTED rules are retained.
There is no uniform-value cache or persistent metadata.

Only `OsgRenderLeafBridge.cpp` changes in production. The native build reuses
31 objects from WP1338 and recompiles that one consumer. The audit verifies
that reverting the parameter and its comment exactly reproduces the previous
source, and that all timing, validation-cache and resource-policy headers
remain unchanged.

The focused host test compiles the actual production source into its test
translation unit. Its control resolver is extracted verbatim from the
hash-pinned WP1338 snapshot. All 4,096 presence/ON/OVERRIDE/PROTECTED
combinations match. Explicit checks retain parent overrides, protected
children, live value edits, replacements, type changes, removals, short
names, missing names and an empty stack.

A thread-local host allocation probe measures only the lookup call. Found
and missing long names each allocate 1/8/32 times for 1/8/32 inherited states
in the original resolver, versus once in the candidate at every tested
depth. An already prepared string causes zero allocations. These are host
allocation measurements; native allocation counts are not instrumented.
The original pipeline, extraction/cache tests and all five ordinary, indexed
and timed hand profiles also pass. Host session 17281 exits 0.

The native comparison retains the same short-fog town fixture and all existing
256-frame timing observers. Its assessor requires exact phase/frame joins,
scene/hand routing, closed-run restoration and unchanged payloads. Per-entry
means additionally normalize phase visit counts, while material mix, actor
activity, loading and host scheduling remain comparison limits. No physical
PS3 FPS or whole-frame gain follows solely from the host allocation result.

## Closed native result

Native build 6059 and finalization/audit 62731 exit 0. One consumer is rebuilt,
31 objects retained, 2,065 files audited, 40 protected originals restored and
585 imports verified, with zero inline savres branches. Native root:
`artifacts/diagnostics/wp1339-uniform-query-nativepack-v1`.
Identity SHA: `0b9eec6b109db4a8cf815f68cd31ca9681e306e345721a2a273142623b89357a`.
EBOOT SHA: `d2109b1c5dc7d6c211b0eff105ae7ab053e938643c42cbe6c5a69698ed078f90`.

Shared runner 2200 (tool session 34378) completes in 328.394 seconds and exits
0 after emulator stop, exact input/configuration restore, temporary-profile
removal, 410-payload/six-owner-file audit and shared lease release. MAG is
notified; its PS3 server and DNS are untouched. CLOSED evidence:
`reports/runtime/wp1339-uniform-query-rpcs3-0001`.

All 256 engine/loop/render/leaf joins pass, frames 188-443. Four capture frames
195/235/299/395 are excluded, leaving 252 ordinary frames. All 19 scene/index/
resource joins pass. Unchanged observer scopes permit the following per-entry
comparison, which normalizes the different number of phase visits:

| Phase | WP1338 mean per entry | WP1339 mean per entry | Observed change |
| --- | ---: | ---: | ---: |
| Bindings | 234.820 us | 98.131 us | -58.21% |
| Lighting resolution | 162.899 us | 93.521 us | -42.59% |
| View resolution | 61.980 us | 23.877 us | -61.48% |
| State entry | 18.869 us | 20.003 us | +6.01% |
| Geometry resolution | 6.669 us | 7.014 us | +5.18% |
| Draw preparation | 12.119 us | 12.035 us | -0.70% |

The three changed lookup stages improve distinctly from unchanged work.
Their entry count is 47,405 versus 50,342 in WP1338, with different actor
activity/material mix. Rendering median falls 164.778 to 109.901 ms and its
engine share falls 73.04% to 65.72%; UI and viewer medians remain close.
Accept the proven allocation reduction and observed targeted native cost
reduction. Do not attribute the full frame change to this edit or convert
these static-interpreter wall times into physical PS3 FPS.

All three images are inspected: buildings, terrain, smoke and HUD remain;
one actor is visible in the first two, and two in the third. The dagger/hand
is visible in views 2-3. Routing retains terrain/water/sky, zero lowering
skips, 40 opaque snapshots and 32 nonempty hand observations with seven color
and seven depth leaves. Full nearby visual completeness remains unproven.
Resource samples show 549 geometry uploads, 415 non-capacity invalidations,
76 texture uploads and no geometry/texture capacity evictions. The validation
cache still scans only 88,491 of 2,680,368 requested indices, with no rejection.

## Memory follow-up

WP1339 ends at 72 residents and 7,380,992 available bytes; WP1338 ended at 102
and 8,036,352. A closed-log timeline comparison shows both runs reached the
same 72 residents and 8,036,352 available bytes by the end of the measured
window, and both timed resident ranges were 24-72. The late endpoint difference
must not be presented as thirty fewer resident objects during the timing test.

After WP1338's timing window, one retirement clears 271 native geometry
records and 255 textures, flushes deferred references and trims the allocator.
Availability reaches 8,953,856 bytes; four subsequent activation batches raise
residency to 103, followed by another retirement to 102. WP1339 has no later
retirement/reclamation event. Why those late events differ is not established.

The production `apps/openmw/mwworld/scene.cpp` snapshot, SHA
`56eca6d8f0ff2b9460145c29685eecfd4f3db8f2805563ef2cc8861f21f26207`,
gates this reclamation branch on `retired != 0`. A memory-blocked update alone
does not run it. Investigate resource ownership, unused-cache retention and
this trigger before changing reclamation. Preserve active geometry, textures,
animation, sound behavior and GPU retirement safety; do not introduce a
per-frame blanket cache clear or lower the memory floor without evidence.

The combined checkpoint is `reports/renderer/wp1339-runtime-review.json`, with
`wp1339-memory-timeline-comparison.json` holding the bound memory evidence.
WP1312 v2.37 remains the hardware package; the current native link retains its
connection-lifetime SDL archive. No new package is promoted. Nearby completeness,
memory behavior, all requested video/Move/content modes and hardware frame-rate
targets remain open. The full port goal remains active.
