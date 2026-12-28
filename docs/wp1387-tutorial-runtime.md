# WP1387 tutorial and full New Game observation

The WP1386 native candidate completed ordinary controller-driven chargen in
RPCS3, including final release from Sellus Gravius. Its two corrected tutorial
prompts display the active look and inventory bindings and fit their dialogs.
Saving and loading preserved the quest journal, but nearby scenery disappeared
after reload. **The visual reload check fails.** Physical New Game and stereo
freezes remain unresolved. No hardware package or native code changed in WP1387.
The full port goal remains active; ROOT remains WP1350, never built directly.

## Image and route

The private 398-file stage derives from WP1385, changing only EBOOT. Its manifest
is `6f71a2b16fd5fcdd1e8b0ebd4063ec3f0ad5854b47b6a4bbc13d6bd473134a27`.
Candidate EBOOT SHA-256 is
`016658a7c08af143503010a9a46a14b8e7571d075a3179fade1bb46d395fd7fe`;
native identity is
`34bb638a1485664f278d24fc49611d4ceed866a587db16c39c433eb190633b1d`.
It retains 720p mono, gamepad, menu-first, conservative fog and disabled distant
terrain/object paging. This diagnostic stage is not a signed hardware update.

The observed route used external controller input: New Game, OSK name `1`,
ship, race/class/birthsign/review, release-paper pickup, dagger pickup/equip/draw,
courtyard ring, Sellus dialogue, Caius package and 87 gold, then the final exit.
No engine chargen automation or live guest log/memory reads were used.

Key owned-window captures in `reports/runtime/wp1387-tutorial-rpcs3-0001`:

| Capture | Observation |
| --- | --- |
| host-0011 | Movement prompt shows Right Stick X / Right Stick Y; text fits. |
| host-0061 | Menu prompt shows Circle to open and close; text fits. |
| host-0067/0068 | Release Identification taken through ordinary input. |
| host-0114/0117 | Dagger equipped and drawn; preview and first-person hand render. |
| host-0130 | Ring pickup succeeds. |
| host-0146 | Caius directions/package and gold awarded; journal updated. |
| host-0150 | Final release tutorial: player is on their own. |
| host-0164/0165 | Gameplay resumes after loading, but nearby buildings are absent. |
| host-0166 | Journal opens after loading and retains Caius orders. |

Five later prompts still use mouse instructions: inventory manipulation (0069),
equipping (0110), attack (0114), magic menu (0132) and casting (0133). Those lie
outside the two WP1386 substitutions. Actual attack/casting and runtime KBM
preservation were not tested; WP1386 host coverage for unchanged KBM still stands.

## Save/reload failure

The ordinary menu save is 90,524 bytes, for character `1`, level 1, in Seyda Neen.
It contains one player record, quest/journal records, `CharGenState=-1`, and the
base-game plus Tribunal/Bloodmoon dependencies. The save has no preview image;
the logged memory-reserve policy deliberately skipped it. Parsing these records
does not establish that every saved state is correct.

Nearby scenery was incomplete at some earlier stages, appeared after race
selection, and was again incomplete around street signs before loading. The
reload made this substantially worse: visible buildings disappeared while
terrain, hand/weapon and responsive UI remained. The inspected final native
1280x720 journal frame confirms the same state; its pixel FNV is
`045f2df980b381e0`, and lossless PNG conversion was verified.

Closed TTY evidence records:

- Save preview skipped with 7,577,600 bytes available and an 8,388,608-byte reserve.
- Global-map image restore skipped with 5,087,232 bytes available.
- Loaded-save exterior settling armed; the primary-cell insertion retained nine
  references and deferred 307 using the existing 2,048-unit near setting.
- All 1,176 subsequent residency updates report `memory_blocked=1`, `activated=0`
  and 2,990,080 available bytes (about 2.85 MiB). Resident/dormant counts move from
  8/1,841 to 7/1,842. The recorded native-cache clears, unref flushes and allocator
  trimming remain zero on these updates.

This establishes a memory gate preventing object activation. It does not yet
identify which allocations are retained or prove a cache leak. Next work should
trace memory recovery across chargen, cell changes, save and reload, then restore
nearby object residency. Keep nearby buildings/actors ahead of distant land;
simply lowering the reserve without accounting for allocations is not a fix.

## Harness failures and evidence boundaries

The original frozen runner remains **failed: 48/50 checks**. Its failures are
`controller_helper_completed` and `capture_ready_emitted`; the generic session
gate also remains false. Successful independent review does not overwrite those
results or turn this into a successful visual reload.

The original helper dispatched commands 1-14, then hit `PermissionError` reading
command 15 before dispatch. A separately derived helper adds bounded retries only
for this access error, validates the completed prefix, reuses the same XInput
index 1 / Pad #2 profile read-only, and resumes at command 15 without replay.
Its 140 receipts explicitly identify a new monotonic clock epoch. Recovery tests
cover transient denial, persistent denial and altered completed-command hashes.

The recovery helper reached its own 5,500-second deadline after command 154.
Command 155 was queued after it exited and has no receipt. Thus host-0167's
unchanged journal is not a game input failure. No second recovery was attempted.
A separately recorded host capture request followed by an eight-second wait and
stop closed the run. The original helper's missing capture marker stays a failure.

The closed run lasted 6,909.278 seconds. Forty durable New Game checkpoints match
stdout in order; dispatch took 249.944424 seconds under static interpretation,
which is not hardware timing. Zero fatal/ENOMEM lines does not negate the observed
low-memory condition. All 398 payload files, six owner files and restoration
checks passed. Twenty-nine sealed inputs remain unchanged; five original tools
reconstruct from their derivation report. The independent review checks all 154
completed command receipts, the one pending command and all 167 owned-window
capture hashes. Large screenshots and raw runtime files remain local evidence.

Reports: `reports/input/wp1387-tutorial-recovery-review-v1.json`,
`wp1387-visual-observations-v1.json`, `wp1387-tutorial-runtime-inputs-v1.json`,
`wp1387-observation-tool-derivation.json`, `wp1387-pad-recovery-derivation.json`
and `wp1387-completion-seal-v1.json`.

RPCS3 PID 36428, main session 47532 and recovery session 68464 are closed.
The runner restored configuration, input profiles, title junction, temporary
selection profile and diagnostics. An independent shared-lock probe succeeded;
MAG was notified the emulator slot is available. Unrelated WP1182 edits and old
scratch remain untouched.

Latest hardware package remains WP1385 v2.47 (OMWP00010), SHA-256
`314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02`.
No physical FPS, New Game, stereo, Move or complete content success is claimed.
Do not repeat the pending installed engine-log request.
