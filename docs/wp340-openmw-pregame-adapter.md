# WP-340 OpenMW pre-game adapter checklist

This checklist binds the portable pre-game controller to the future PS3 title
frontend without changing the gameplay input boundary.

## Boot and saved selection

1. Load exactly one `PreGameSelectionRecord` through the PS3 transactional
   savedata API. Do not use a partial `fread` result as a record.
2. Call `PreGameInputMenu::load`. A missing file is equivalent to `reset`.
   Any non-`Ready` record result must leave the visible selection on DS3.
3. Keep the menu in `Editing`; loading a record never auto-starts gameplay.

## Fixed pre-game page

Render fixed panes from `PreGameMenuView`:

- `Control mode`: always visible;
- `Tracked hand`: only for Move + Navigation;
- `Dominant / attack hand`: only for Dual Move;
- `Look mode`: only for either Move profile;
- device/calibration status: derived from `readiness` and
  `calibrationRequired`; and
- `Start`: enabled only when `canStart` is true.

DS3 is the preferred UI navigation source. Standard frontend UI events may
also map Move/Nav buttons to the same `PreGameCommand` values; this mapping is
not gameplay routing and must remain active regardless of the highlighted
profile.

## Device preview and calibration

1. Build a tentative configuration with `configurationForSelection`.
2. Stop Move tracking while DS3 is selected.
3. For a Move profile, start/pump `MoveTrackingPipeline` before gameplay so
   `RawInputFrame` exposes Eye, controller, Nav, and calibration readiness.
   Its existing hardware path requests native calibration and tracking hues.
4. When a command returns `restartTrackingPipeline`, stop and recreate that
   preview using the new tentative configuration. This is mandatory after a
   profile or hand-map change because Move count and shoulder mapping may have
   changed.
5. Merge the ordinary PS3 pad connection sample into the pre-game raw frame;
   do not start `InputRouter::route` merely to operate the menu.

Show the exact gate returned by `profileReadiness`: DS3 required, Eye required,
primary/secondary Move required, primary/secondary calibration required, or
Navigation Controller required. Do not silently substitute another profile.

## Confirm and gameplay handoff

1. Apply `Confirm` only from the Start action.
2. Continue only when `launchGameplay` is true and the returned configuration
   passes `isValid`.
3. Encode the current selection and request a transactional savedata update.
   Keep the configuration unpublished until the exact record write succeeds.
   On failure, abort the unpublished commit, retain the selection, show
   “setting not saved,” and allow retry.
4. Pass the successfully persisted, exact immutable configuration to tracking, motion-input,
   hand-presentation, and ArcDash components. Do not rebuild it independently.
5. To change mode later, stop those consumers, reset the pre-game menu, and
   return to this page.

## Evidence boundary

WP-350 completes the fixed native page, DS3 UI translation, CellSaveData
binding, and live native Move-preview pump in a standalone title shell. The
remaining adapter work is to replace the shell's explicit probe boundary with
the real OpenMW boot/runtime consumer and to complete physical calibration and
usability checks.
