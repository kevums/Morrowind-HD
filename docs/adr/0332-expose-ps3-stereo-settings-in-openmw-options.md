# ADR-0332: Expose PS3 stereo settings in OpenMW Options

- Status: accepted for hardware interaction testing
- Date: 2026-09-02
- Work package: WP-1209

## Context

The PS3 presentation policy already supported 720p/60 and 1080p/30 mono,
720p frame-packed and frame-sequential stereo, 1080p side-by-side stereo, and
a 0.0x to 2.0x depth scale. Those controls existed only on the obsolete blue
pre-game selector, while production boot deliberately uses OpenMW's title and
main menu as the first interactive UI. WP1206 therefore needed an installed
sentinel to force frame-packed output and reset depth to 1.0x on every boot.

## Decision

Add a top-level `PS3 DISPLAY` tab to OpenMW's existing Options window. Present
all five display profiles in one combo box so choosing a 2D profile explicitly
disables stereo, and add a 21-position depth slider for 0.0x through 2.0x.
Disable the depth widget in 2D. Save changes to the existing 16-byte checksummed
PS3 preference record when OK is pressed, and state in the UI that a restart is
required.

Publish the headless boot selection to the Options window and provide a single
savedata transaction that preserves every non-display preference. Keep RSX
scanout and stereo targets immutable during a live engine session. Treat the
old frame-packed and side-by-side package sentinels only as fallback when no
valid saved record exists, so installed update files cannot override an
explicit user choice. Do not restore the legacy selector.

## Consequences

The Cell cross-build and signed import-table checks pass. RPCS3 loaded the new
layout, booted from a temporary valid side-by-side saved record, produced six
world draws per eye and 2,849 fixed-UI draws per eye, retained 108 distant
instances and a 77.7% resolved-model cache hit rate, and restored the emulator's
original preference record exactly. This proves the installed resource and
saved-record handoff without claiming that automated RPCS3 clicked each widget.

Display changes intentionally take effect after restart. On systems with a
valid preference record from an older build, that record now wins immediately;
the user may need to select Frame Packed in `PS3 DISPLAY` once after updating.
The v2.22 package retains all WP1208 loading work but introduces no additional
performance optimization, so the physical loading and frame-rate report remains
open.

## Revisit trigger

Revisit if physical controller navigation cannot reach or manipulate the tab,
saved changes do not survive restart, a display reports an unsupported-mode
failure without reaching the 720p fallback, live depth adjustment becomes safe,
or localization of the PS3-specific captions is prioritized.
