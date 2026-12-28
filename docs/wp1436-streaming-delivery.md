# WP1436: persistent exterior streaming candidate

This delivery combines WP1434's nearer-object replacement and faster streaming
with WP1435's selective native cache cleanup, bounded candidate selection, and
idle backoff. RPCS3 stays closed at the owner's request. The accepted New Game
fix, admission limits, draw distances, and existing saves are retained.

Final review found a short-walk edge case in WP1435: the completed-work branch
set its 500 ms delay but returned without recording the new position. A movement
between 64 and 256 units could therefore wake the scan every frame indefinitely.
WP1436 records the completed scan's position, consuming that movement wake.
The ordinary active and blocked paths already recorded it.

The regression harness extracts the actual time gate and completed-work branch
from both scene versions. Over 300 simulated frames after a 65-unit walk, the
old source scans 300 times and the corrected source scans 10 times. The test also
checks blocked retries, active streaming cadence, movement on both axes, and
100 successive movement wakes. Address/undefined-behavior sanitizers pass.
The exact trace-writer test also passes with its existing bounded logging and
errno preservation. WP1435's real-OSG pruning and queue tests remain hash-verified.

Only the scene unit is rebuilt over WP1435; the other 59 selected units are
retained, including the resource sink and bridge changes. WP1435 remains an
intermediate native identity rather than another hardware package to install.
See the preceding WP1434 and WP1435 notes for policy details and the limited,
owner-stopped WP1434 emulator observation.

End-to-end repeated return trips, swamp coverage, texture pop-in and frame rate
still require runtime/hardware confirmation. No WP1435 or WP1436 emulator run
was performed. Stereo remains outstanding.

The native compile, exact parent control link, import and isolation audits passed.
The candidate adds 32 code bytes over WP1435, with unchanged data and BSS sizes;
all 585 imports verify. Source/object restoration passed, and no process-parameter
header was added. The retained native identity is
`9b6970b32d9782667d6fa90302bd46d2d1efa2372dfe7c2c95219fdd8dbdfd26`.

The independent package audit passed: title OMWP00010, version 02.66, 399 files,
396 unchanged baseline payloads, 52,647,040 bytes. Install the finalized update:
`artifacts/updates/wp1436-v2.66-exterior-heap/openmw-ps3-wp1436-v2.66-exterior-heap-update.gnpdrm.pkg`.
SHA256: `f6cab7030c8744d72fe7f0a630c8e25419a86ff825c33bce6a6d1ec424067f9b`.
EBOOT SHA256: `bd6579c8d4822f8aa88f56d5875472fc77ad0a0eac3fdfea6d6212d5c52b59af`.

`HARDWARE-TEST.txt` beside the package describes the later 720p 2D route: enter
and leave the office, walk beyond the bridge and loaded area, then return and
repeat without reloading. Collect matching `openmw_ps3_w1436_exterior_transition.txt`,
`openmw_ps3_w1402_cell_load_trace.txt`, and `openmw-wp1159.log` before relaunching.
The delivery closure records zero emulator processes and an available shared
lease. The lock file remains in place; no emulator test was started.
