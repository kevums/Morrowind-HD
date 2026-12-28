# WP1429 — EPA scratch storage and WP1427 boot parameters

Install [WP1429 v2.60 hardware update](<F:/DEV/OpenMW PS3/openmw-ps3/artifacts/updates/wp1429-v2.60-epa-heap/openmw-ps3-wp1429-v2.60-epa-heap-update.gnpdrm.pkg>) over the existing installation.
Package size: 52,649,648 bytes. SHA-256:
`1fd7242592a6cc322f8bf5560a5eff37a5874dc7eef84680c303a73d9fc8e18e`.

WP1428 failed on the physical PS3 before the main menu. The supplied log ends at
indexing `resources/vfs`, after renderer and SDL initialization. This run did not
reach New Game, startup scripts, or the intro video. Its exact boot fault is not
established. A scheduling-priority explanation was considered but not proven.

WP1429 reconstructs the menu-booting WP1427 native baseline and changes one Bullet
translation unit. It does not link WP1428's `ProcessParameters.c` object. The
deliverable has the same absent process-parameter record as WP1427; it does not
request a new main-thread priority, stack size, SDK version, or malloc page size.

The earlier New Game failure remains independently explained by the 64 KiB stack
reproduction recorded in WP1428. This candidate addresses that failure inside
`btGjkEpaSolver2::Penetration`: its per-query EPA face and vertex storage moves to
a 16-byte-aligned, 37,024-byte heap allocation. RAII frees it on normal and
exceptional exits. Allocation failure raises `std::bad_alloc`. Collision
calculations, iteration limits, results, and the intro route remain unchanged.
The native function frame falls from 39,152 to 2,112 bytes. Allocation is incurred
only when GJK reports an interior overlap and EPA is needed; PS3 performance
impact is not yet measured. Other platforms retain the original local object.

Host validation compares 12 convex sweeps and 64 direct penetration queries with
the retained code, under ASan/UBSan. Results match exactly. Tests also exercise
200 concurrent penetration queries, balanced aligned allocation/free calls, and
allocation-failure unwinding. The retained native object and complete WP1427 ELF
are reproduced byte-for-byte before compiling and linking the candidate. The
other 59 selected objects and five archived dependency identities are retained.

Runtime validation uses two separate, bounded RPCS3 observations. A private
64 KiB stress executable differs from the deliverable only in process-header
metadata and zero padding: all executable sections are identical. The second
observation uses the exact deliverable EBOOT. Both start from the main menu and
press New Game once, retaining the ordinary intro and character-creation route.
Results and final package identity are recorded in `reports/input/wp1429-*`.
The private stress executable must never be delivered to hardware.

Both closed observations passed all 64 scoped checks. The private small-stack
run played 59.486911 seconds of intro and the delivery run played 59.831175
seconds. Both verified 1280×720 captures show Jiub, the ship interior, an empty
Name field, and the gamepad OK prompt. All three masters and archives loaded.
The small-stack run matches all 200 events preceding the old reproduced fault,
including exactly 49,104 bytes available at the query entry, then returns through
EPA and completes New Game startup. No name, movement, save, or later
character-creation inputs were sent. The generic session-finished gate remains
false because these observations were ended by the host; scoped success does
not claim a normal in-game shutdown. Runtime and controller settings were
restored, and the emulator, helpers, runners, and shared lease were closed.

Rolling native identity:
`artifacts/diagnostics/wp1429-epa-heap-nativepack-v1/candidate-identity.json`,
SHA-256 `2b3544560eedbca71c3c0f79792261a83f985ef0287563d26087ae11812e9460`.
Use its 60 selected objects and five archives for subsequent work. This supersedes
WP1428's requirement to retain its added process-parameter object.

The update targets the existing `OMWP00010` installation, version `02.60`, with a
fresh mono profile `OPENMWPS3-W1429`. The package retains the existing payload and
contains the owner's intro movie, without ESM/BSA data, saves, controller
automation, capture keys, or a direct-to-world shortcut.

Physical acceptance remains pending. Test launch to the menu first, then New
Game, and report whether the intro and name dialog appear. If it freezes, copy
the following before another launch:

- `/dev_hdd0/tmp/openmw_ps3_w1429_*.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1429_*.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1412_startup_scripts.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt`
- `openmw-wp1159.log`

New Game remains first priority. Later interiors, framerate/texture streaming,
and stereo have not been accepted by this change. Reaching the initial name
dialog does not establish complete character creation or a fully functional port.
