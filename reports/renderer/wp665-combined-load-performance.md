# WP-665 combined maximum-load performance contract

WP-665 makes the hardest required configuration measurable as one joined
contract: two fresh, visible, non-lost Move hands; the Move update duration;
the complete frame-work duration; the interval between presented stereo pairs;
and presentation-cadence misses. The exact maximum configuration is Dual Move
plus 720p frame packing at 30 stereo pairs per second. Its ceiling is 33,334
microseconds per pair, with an 8,000-microsecond input-update budget.

The adaptive policy prioritizes gameplay. Three consecutive failed complete
pairs lower the optional-effects tier; 120 consecutive clean pairs recover one
tier. Every tier preserves Move tracking, both tracked hands, both stereo eyes,
and fixed UI. Full, protected, and minimum tiers expose shadow-cascade budgets
of 3/2/1 and distant-terrain budgets of 100/75/50 percent. The production RSX
path currently consumes only the presentation-filter directive: CRT or
scanline filtering is bypassed when either protected tier is active. Shadow and
terrain values are explicit directives for their still-pending consumers, not
claims that those systems already adapt.

The runtime appends schema-1 checkpoints to
`/dev_hdd0/tmp/openmw_ps3_wp665_combined_load.txt` every 120 required measured
pairs, on quality transitions, and at shutdown. Checkpoint I/O resets the
interval baseline so writing the trace cannot manufacture a performance miss.
The strict analyzer requires 18,000 measured pairs—ten minutes at 30 pairs per
second—with no floor, input-readiness, hand, cadence, input-budget, or quality-
transition failure before issuing
`maximum_load_long_run_floor_accepted`.

Verification passes 24/24 host release tests, 27/27 OSG-host tests, 24/24
ASan/UBSan tests, 215/215 renderer/evidence tests, and 22/22 content tests. The
full GCC 13 Cell OpenMW ELF links at 979,242,824 bytes with 14,016 bytes of
single-TOC margin. A focused RPCS3 0.0.42 run exercised the production
`beginFrame`/`presentFrame` hooks at 1920x1080/30: four input samples and four
frames produced three complete interval measurements, zero rejected samples,
zero cadence misses, and exact 720p restoration.

That emulator pass is intentionally non-maximum-load. RPCS3 does not supply a
physical PS Eye/two-Move tracking path or prove physical HDMI frame packing.
No WP-665 game package is created. The current console checkpoint remains the
WP-660 v1.18 package titled `OpenMW PS3 WP660 Handoff Trace`; retrieve its
required WP530 startup trace first. Once renderer handoff is stable, run the
maximum configuration on hardware for ten minutes and analyze the WP665 trace.
