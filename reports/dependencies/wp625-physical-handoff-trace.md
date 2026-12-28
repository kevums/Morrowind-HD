# WP-625 physical renderer-handoff checkpoint trace

## Result

The physical-console evidence supplied after WP-620 removes the earlier
no-content ambiguity. The installed `openmw.cfg` is byte-for-byte the retained
owner config, and the latest startup trace contains sequences 1 through 6.
Pre-game therefore completed its readiness gate and entered the renderer
handoff before the observed return to XMB. The OpenMW engine had not yet begun
content startup, but the coarse WP-530 trace could not identify the failing
handoff operation.

WP-625 records 32 ordered checkpoints around the handoff. Each begin record is
appended, flushed by close, and therefore on disk before the risky call. The
paired completion record contains the call or readiness result. Coverage
includes legacy sink clearing, boundary reset/stat reads, native runtime
construction, transferred-context adoption, presentation-filter setup, RSX
device initialization, command-sink installation, frame binding/surface reads,
marker writes, resolved state, and failure cleanup. The trace path is
`/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`.

## Build and package

The locked GCC 13.2 Cell toolchain compiled and linked the complete OpenMW ELF.
The debug ELF is 979,139,960 bytes with SHA-256
`6fc805f8d34befc0b31a971a5c9eb1c18b3f987f6cad368c03c6b00f3e0a8cdb`.
Its `.got` remains 51,520 bytes, leaving 14,016 bytes below the required
single-TOC ceiling.

The engine-only v1.17 diagnostic package is 20,738,448 bytes with SHA-256
`99badff14b4ca3e813a3253eb7752c4b951fcaea3c02e0fa218f65c11118acc3`.
It contains 353 free runtime payload files and no `/USRDIR/userdata` tree. The
raw-package verifier decrypted its inventory and confirmed 412 items, 353
files, 59 directories, the EBOOT and runtime configuration, and absence of the
user-data path. Bethesda and mod data are not included.

The complete renderer evidence suite passes 160/160 tests. The production
pre-game remains interactive; diagnostic navigation automation is disabled.

## Hardware boundary

Install v1.17 over the existing title and leave the already installed WP-620
owner-content layer in place. After one `VIDEO FILTER=OFF` / `START GAME`
attempt, return only the new handoff trace plus the visible outcome. The last
checkpoint will either identify the operation that did not return or show a
reported failure and its cleanup path. Title-menu, OSK, gameplay, and visual
filter acceptance remain open until this renderer handoff is stable.

`tools/analyze_wp625_handoff_trace.py` performs that interpretation
deterministically. It separates multiple appended launches, validates the exact
schema-1 path, selects the latest attempt, distinguishes an operation crash from
a returned failure and cleanup crash, and emits machine-readable JSON. This host
tool's 9 focused cases and the current 170-test renderer evidence suite pass. It
does not change the already finalized v1.17 hardware package.
