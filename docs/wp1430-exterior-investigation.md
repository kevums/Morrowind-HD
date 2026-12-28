# WP1430 exterior loading investigation

The owner confirms WP1429 v2.60 completes New Game on physical PS3. The next
failure is missing exterior scenery after the tutorial: people appear, while
buildings and trees do not. The current priority is nearby exterior completeness,
then framerate and texture pop-in, then stereo. Keep the short-range rendering
budget and the working EPA heap fix. Do not restore WP1428 process parameters.

Thirteen supplied files are retained verbatim in
`reports/hardware/wp1430-exterior-missing-20260926`, with a byte/hash manifest.
The engine log confirms the prison ship, three loads of the nine-cell exterior
grid, two entries into the Census and Excise Office, completed character creation
(`CharGenState=-1`), one successful save, and peaceful engine shutdown. A separate
input-binding rename error at shutdown remains recorded.

These logs do not establish the missing scenery cause. The bounded WP1402 trace
covers only the initial prison-ship load; its 23,044,096 kernel-free bytes are not
an exterior memory measurement. The native framebuffer shows Jiub in the ship.
Existing exterior admission and race-preview suspension messages go to stdout
and are absent from the supplied engine log. Do not infer a stuck suspension,
renderer fault, or exhausted memory from that absence. The combined frame timer
includes loading stalls and is not a gameplay FPS measurement.

The owner supplied a 91,660-byte exterior save for `kevy`, with SHA-256
`f5d39c95dbbc1452d537b4fdc8076bc2be869c8af6d76bf6d07894850687d4d8`.
Bounded parsing confirms Seyda Neen, level 1, completed character creation,
Morrowind/Tribunal/Bloodmoon dependencies, seven journal records and one quest.
Its screenshot field is empty. The private fixture is retained under artifacts,
never committed or packaged. The first reproduction uses the exact WP1429
hardware executable and ordinary menu Load with a writable copy of this save.
A fresh load cannot by itself reproduce the allocation history of full character
creation; compare the evidence before deciding whether a second route is needed.

The owner subsequently reports the failure after entering **any building and
leaving again**. The primary reproduction is now existing save -> interior ->
exterior, without replaying character creation. The owner will handle PS3 testing;
emulator work remains stopped. Focus the ordinary transition restoration path.
This is a reported reproduction, not a source-level diagnosis or a verified fix.
