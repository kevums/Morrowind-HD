# WP-660 physical PS3 dual-channel handoff checkpoint

WP-625 reached the known WP-530 renderer-handoff boundary on the physical
console, but its dedicated checkpoint file was not present afterward. WP-660
keeps that file and mirrors every exact checkpoint into the startup trace path
that the same console has already proved it can create and update.

## Artifact and identity check

Install this engine-only rolling update over the existing `OMWP00010` title:

`artifacts/updates/wp660-v1.18-self-identifying-dual-trace/openmw-ps3-wp660-v1.18-self-identifying-dual-trace-update.gnpdrm.pkg`

- bytes: `20,746,384`
- SHA-256:
  `af68273f28a9bf9cd7f4a0c1d5ab9a27c3c451095e255d1904c01af2fc42b597`
- packaged EBOOT bytes: `18,325,296`
- packaged EBOOT SHA-256:
  `4eb74fa65e3c77c2162a60eb1e1ef2e8777b71813e6b859da35e49a058c7e181`

Before launching, the XMB entry must read exactly:

`OpenMW PS3 WP660 Handoff Trace`

If it still reads `OpenMW PS3 Runtime`, stop there: the old EBOOT is still
installed. WP-660 reports application/version `01.18`; WP-625 used the generic
title and `00.57`, so this visual check removes the package-identity ambiguity.

The update contains only the free engine and runtime resources. It has no
Bethesda or mod data and does not replace the installed WP-620 owner-content
tree. Do not reinstall WP-620.

## Run and return the trace

1. Delete only these stale diagnostic files if either exists:
   `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt` and
   `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`.
2. Launch the XMB entry whose title is exactly
   `OpenMW PS3 WP660 Handoff Trace`.
3. Leave `VIDEO FILTER` at `OFF` and select `START GAME` once.
4. After the title menu appears, the console returns to XMB, or progress stops,
   retrieve `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`.
5. Also retrieve `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt` if it exists,
   but its absence no longer invalidates the run.

Return the WP-530 file, the optional WP-625 file, and the visible outcome. The
WP-530 file is the required one because it is now both the coarse startup trace
and the fallback channel for exact `OPENMW_PS3_HANDOFF_STAGE` records.

Decode either returned file without editing it:

```powershell
python tools/analyze_wp625_handoff_trace.py `
  C:\path\to\openmw_ps3_wp530_startup_trace.txt --pretty
```

The decoder accepts the companion WP-530 startup lines, partitions appended
handoff attempts, validates the exact WP-625 schema, and reports the first call
that failed or did not return. A hard return to XMB remains useful evidence
because each begin checkpoint is closed on disk before the risky operation.
