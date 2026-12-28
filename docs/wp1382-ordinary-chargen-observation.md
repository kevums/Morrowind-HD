# WP1382 ordinary character creation observation

The unchanged WP1381 v2.46 hardware payload reached character review acceptance
through ordinary controller input in RPCS3. The full port goal remains active.
This is emulator evidence, not confirmation of either reported hardware freeze.
No native code, executable, package or production baseline changed.

`wp1382-chargen-rpcs3-0001` is CLOSED after 3570.075 seconds. The EBOOT is
`e303a73788b536ed98d2a15cf0f40403dfefcbac2ea6d5931edc407485f47623`, identical
to shipped v2.46. All 50 scoped checks pass; all 398 payload and six owner files
are preserved and temporary installation/configuration state is restored. The
generic session gate remains false. Zero fatal/ENOMEM lines and no New Game
exception were observed. One 2.007-second RSX idle wait warning later resumed
at 2.342 seconds; this run did not reproduce the hardware sequential flip stall.

The 40 durable New Game checkpoints match stdout. Dispatch took 252.707790
seconds in the static interpreter. This timing does not predict hardware FPS
or establish the cause of the user's New Game freeze. The fixture still lacks
`video/new_game.webm`, so intro playback is untested.

The 87 externally authored commands followed visible owned-window observations.
The controller helper has no bootstrap input schedule, and there were no live
guest-log/memory reads, console commands or internal chargen automation. The
route completed name entry, ship traversal, hatch activation, dock race selection,
census-office entry, class-list selection, birthsign selection and review
acceptance. Chosen values were name `1`, Dark Elf, Acrobat, The Apprentice.
The birthsign trace uses the internal record `Elfborn`. The inherited report
parser truncates the race at its space; the visual report additionally checks
and preserves the full raw line `race=Dark Elf creation_stage=2 next_mode=world`.

The final FNV-verified, losslessly converted 1280x720 native frame shows Socucius,
the furnished office, HUD bars and release-papers tutorial. Ninety-three host
capture receipts/images are sealed. These support navigation and dialog
observations; only the final native readback has framebuffer proof. The papers
were not taken, release was not completed, and save/reload, alternate creation
paths, full character appearance and later gameplay are unaccepted. This was
mono 720p; there is no new stereo, map or performance acceptance.

Two controller issues remain:

- After the hatch tutorial, movement and camera rotation continued despite the
  test helper's neutral-stick receipt. Command 40 moved/turned into the trigger;
  command 41 dismissed it. Host images 0046 and 0047 show continuing viewpoint
  changes without an intervening command. A fresh reverse/right stick pulse,
  command 42, followed by neutral stopped it (0048/0049). Root cause is not yet
  confirmed and no fix has been shipped.
- Host 0092 still instructs "Right Clicking" while gamepad is active. The hatch
  and papers prompts correctly say Cross. The earlier mouse-look wording also
  remains open.

Read-only source inspection found a plausible stale-axis path in the cached
engine `apps/openmw/mwinput/controllermanager.cpp`: `axisMoved` returns when
`gamepadToGuiControl` consumes the event; the GUI handler consumes near-zero
events for windows that disallow a gamepad cursor. `BindingsManager` forwards
axis events into ICS, whose axis control ignores automatic reverse. Thus a
consumed neutral event can retain the previous stored axis. Separately, the
controls-disabled early return can discard releases. These are investigation
leads, not a verified attribution to this executable: map the relevant sources
and linked object to the candidate identity, then exercise actual routing and
binding state before changing it. Preserve trigger/menu behavior, rebinding,
keyboard/mouse input and joystick deadzones in any correction.

Early navigation mistakes are explicitly excluded from defect claims: the
player fell back into the staircase opening, then the original solid-backed
stairs were mistaken for the exit ladder. After correcting the route, ordinary
hatch activation worked. Exterior lighting and character preview appearance
remain unaccepted.

Evidence and reproducible tools:

- `reports/input/wp1382-chargen-inputs-v1.json`: 27 frozen inputs.
- `reports/input/wp1382-chargen-tool-derivation.json`: counted derivation of the
  longer runner/assessor; no native changes.
- `reports/input/wp1382-chargen-review-v1.json`: closed runtime, command receipts,
  trace order, preservation and native pixel audit.
- `reports/input/wp1382-chargen-visual-v1.json`: manual findings, full raw chargen
  records, native image and 93 host-image hashes.
- `tools/seal_chargen_visual_wp1382.py`: validates the closed evidence before
  sealing the manually inspected results.

Runtime session 44100, runner 15108 and RPCS3 1780 are terminal. Helper reports
`bootstrap=0 commands=87 captured=1 finished=1`; stderr is empty. The shared lock
was probed available with no RPCS3 process, and MAG was notified. Read-only WSL
sessions are terminal. Unrelated WP1182 edits and old scratch are preserved.
Latest install-over update remains WP1381 v2.46; see `wp1381-hardware-check.md`.

Next: reproduce and fix the lost neutral-stick transition, correct remaining
controller tutorial wording, then continue ordinary release/save/reload and
menu/map work. Inspect fresh hardware traces when available; the installed
engine-log request remains pending and should not be repeated. Keep object
correctness ahead of additional distant-land workload.
