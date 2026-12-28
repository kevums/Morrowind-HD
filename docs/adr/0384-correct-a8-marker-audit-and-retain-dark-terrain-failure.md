# ADR 0384: Correct the A8 marker audit and retain the dark-terrain failure

Status: diagnostic completed; production promotion rejected.

WP1302 changes only the existing A8 main-display selector on the exact WP1301
weighted-terrain executable. The selector activates, all 410 payloads verify,
and the captured terrain remains black/dark with a fog gradient. The same
initial incomplete sample fails four strict weighted gates; the following
15 samples have full terrain counts, including the captured frame.

The first analyzer expected the full _RESULT marker in both TTY and file output.
The actual source writes a short console row and the detailed file row. Preserve
the original failed result and write a separate corrected v2 analysis using both
contracts. Three focused tests include the real evidence pair. Do not interpret
this audit bug as a failed selector or claim A8 was not tested.

General nearby checks and the base runner pass. Preserve session_finished=false
and session_ready=false as distinct fields; they are not the overall result.
Marker absence and pregame record restoration pass. No obvious scanline
corruption in this image rules out neither intermittent corruption nor faults
on physical hardware. A main-display activation row is not per-draw state proof.

A8 selection alone is insufficient to fix the terrain. Continue the nearby
renderer investigation with distant terrain and object paging disabled. The
remaining dynamic point-light loop in terrain_blend.vcg is a specific source
lead: WP1103 removed that compiler-incompatible structure from terrain_base.vcg
but left the blend shader unchanged. Verify its compiled code before repair.

Evidence: reports/renderer/wp1302-terrain-a8-surface.json.
