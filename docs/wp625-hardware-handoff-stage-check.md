# WP-625 physical PS3 renderer-handoff checkpoint

This is one focused test of the content-backed return to XMB observed with the
WP-615 engine and WP-620 owner-content supplement. It identifies the exact
renderer-handoff operation reached by a physical PS3; it is not a gameplay or
visual-quality acceptance run.

## Artifact and install

Install this engine-only rolling update over the existing `OMWP00010` title:

`artifacts/updates/wp625-v1.17-handoff-stage-diagnostic/openmw-ps3-wp625-v1.17-handoff-stage-diagnostic-update.gnpdrm.pkg`

- bytes: `20,738,448`
- SHA-256:
  `99badff14b4ca3e813a3253eb7752c4b951fcaea3c02e0fa218f65c11118acc3`
- packaged EBOOT bytes: `18,317,312`
- packaged EBOOT SHA-256:
  `0af176ae40593709555387bcea4240ec6571ca424b965c0e11f97af5dc2e240f`

The package contains the free engine/runtime only. It has no Bethesda or mod
data and does not delete the installed WP-620 user configuration or content.
Do not reinstall WP-620 after this update; leave the already installed owner
content in place.

## Run and return one file

1. Delete only the stale file
   `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`, if present.
2. Launch OpenMW normally, leave `VIDEO FILTER` at `OFF`, and select
   `START GAME` once.
3. After it reaches the title menu, returns to XMB, or otherwise stops making
   progress, retrieve
   `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`.

Return that one file and describe the visible outcome. The older WP-530 startup
trace is optional for this run.

The trace can be decoded without editing it:

```powershell
python tools/analyze_wp625_handoff_trace.py `
  C:\path\to\openmw_ps3_wp625_handoff_trace.txt --pretty
```

The decoder partitions an accidentally appended multi-launch trace, selects the
latest attempt, verifies sequence order and values, and reports the first exact
operation that crashed or returned failure. A physical crash is valid evidence;
only malformed or structurally impossible input makes the tool return a nonzero
status.

## Trace interpretation

Each record is appended and closed before execution continues:

```text
OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=7 value=0
```

The sequences are:

| Sequence | Meaning |
| ---: | --- |
| 1 | legacy command-sink clear begins |
| 2 | legacy command-sink clear returned |
| 3 | legacy GL boundary reset begins |
| 4 | legacy GL boundary reset returned |
| 5 | boundary-stat read begins |
| 6 | boundary-stat read completed; value is reset validity |
| 7 | native RSX runtime construction begins |
| 8 | native RSX runtime construction returned |
| 9 | transferred RSX-context adoption begins |
| 10 | context adoption completed; value is success |
| 11 | presentation-filter configuration begins |
| 12 | filter configuration completed; value is success |
| 13 | RSX-device initialization begins |
| 14 | device initialization completed; value is success |
| 15 | native command-sink installation begins |
| 16 | sink installation completed; value is success |
| 17 | native-sink marker write begins |
| 18 | native-sink marker write completed; value is success |
| 19 | native frame-binding read begins |
| 20 | frame-binding read completed; value is ready |
| 21 | frame-surface read begins |
| 22 | frame-surface read completed; value is ready |
| 23 | frame-lifecycle marker write begins |
| 24 | frame-lifecycle marker write completed; value is success |
| 25 | game-shell entry-marker write begins |
| 26 | entry-marker write completed; value is success |
| 27 | complete handoff state resolved; value is success |
| 28 | failed-handoff cleanup begins |
| 29 | command-sink uninstall returned |
| 30 | RSX-device shutdown returned |
| 31 | gameplay-input binding clear returned |
| 32 | `GameShell::begin` returns; value is success |

For a begin checkpoint, the record is on disk before the risky call. Therefore
an odd-numbered begin line without its following completion line localizes a
hard failure to that call. Completion and state records use `value=1` for a
successful/ready condition and `value=0` for failure. Sequences 28 through 31
appear only when a prior operation failed and cleanup is executing.
