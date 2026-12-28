# WP-350 physical PS3 pre-game shell check

Use this after the v0.51 frame-packed and v0.53 Move-capability checks. All
three packages use title ID `OMWP00001`, so installing v0.55 replaces the
earlier probe while their package files and recorded results remain intact.

Install:

`artifacts/updates/wp350-v0.55-pregame-shell/openmw-ps3-wp350-v0.55-pregame-shell-update.gnpdrm.pkg`

SHA-256:

`9932ef0311cb8f7d35662b20fdc820f12dc9eda01681847b1ab3d11f785c4158`

## DS3 page and saved selection

1. Launch `OpenMW PS3 Pre-Game Shell` with a DS3 connected.
2. Confirm the first visible mode is `DUALSHOCK 3`, the page fits the current
   720p or 1080p output, and the status reaches `READY`.
3. Use D-pad Up/Down. Focus must wrap between `CONTROL MODE` and `START GAME`;
   holding a direction must not skip repeatedly.
4. Focus `START GAME` and press Cross. The page must report
   `GAMEPLAY HANDOFF READY` and remain visible. This is expected: v0.55 is the
   shell checkpoint and does not boot OpenMW yet.
5. Press Circle to exit, relaunch, and confirm the saved mode is restored but
   gameplay does not auto-start.

## Move preview

With the Eye and controllers connected, use Left/Right on `CONTROL MODE`:

- `MOVE + NAV` must expose tracked hand and look mode, require one calibrated
  Move plus the Navigation Controller, and show the missing/calibration gate;
- `DUAL MOVE` must expose dominant hand and look mode, require two calibrated
  Moves, and never require a Nav; and
- changing profile or hand assignment may briefly restart the camera/GEM
  preview, but must never silently change the selected profile.

For each ready Move profile, confirm Start and check for
`GAMEPLAY HANDOFF READY`. Exercise full reach toward/away from the camera and
turn each Move upside down while observing calibration stability; this is the
first physical Tumble-style behavior comparison, not a claim of code or asset
reuse.

Please report the console model, video mode, connected controller combination,
which gates appeared, whether save/relaunch restored the choice, and any freeze,
cropping, flicker, or lost-tracking behavior.
