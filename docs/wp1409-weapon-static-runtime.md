# WP1409 drawn weapons and fixed-actor renderer observations

This closes the two validation gaps left by WP1408 before hardware packaging.
No native object or executable is rebuilt. The candidate is the same isolated
WP1408 EBOOT, SHA-256
`06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee`.
The control is the current WP1406 executable.

## First-person weapon observations

Fresh mono and frame-packed runs both pass 53 scoped checks. Square draws the
equipped iron dagger at 140 seconds; a later command requests sheathing at
175 seconds. These use normal gameplay AI. The captured native frame shows
the first-person hand and dagger in mono and in both frame-packed eye regions.
The positive `kind=hands` extraction samples contain color and depth leaves,
with no unsupported or aborted extraction. Inventory preview is not used as
evidence for the first-person path.

Five native captures per run pass independent FNV, dimensions, byte-count and
lossless PNG checks. Two captures per run were visually inspected. In mono,
the later-third native capture still shows the dagger: its trigger is a frame
ordinal, not wall time, and it must not be cited as proof of sheathing. In
frame-packed mode the later-third image shows the restored sheathed world/HUD
in both eye regions. Physical stereo signaling and perceived depth remain
unverified.

## Fixed-actor comparison

The diagnostic fixtures add only `ToggleAI` before the existing deterministic
Seyda Neen setup, preserving its dagger inventory. Startup SHA-256 is
`ed73379a41466283ea251e2ef2c14d2cb50f2782f4321a3324a49d81de106362`.
Both fixtures contain 402 payload files and share immutable data by hard link;
the changed startup file is independently written. Neither is distributable.
Ordinary fixtures and hardware payloads keep normal gameplay AI. The runtime
AI flag itself was not read directly.

The same timed inventory open/close schedule is used for both executables.
Comparisons retain all workload histograms, warmup exclusions, residency/cache
events and accepted frame numbers. Common cohorts require at least 20 samples
in each run and are selected by sample support, never by fastest timing. Equal
counts do not establish identical per-draw geometry. This is one interpreter
pair per mode, not a physical PS3 FPS measurement or a whole-game benchmark.
Inclusive profiling scopes overlap and cannot be added together.

In mono, both runs pass 53 scoped checks. The complete menu and recovery
workload histograms match. Both finish with 142 residents and 1,707 dormant
objects, with zero retirements or explicit geometry/texture cache clears.
Menu samples are 50 control and 66 candidate. Median combined uniform setup
(bindings, lighting and view) falls from 43.8705 to 13.1605 ms. Median engine
time falls from 163.752 to 127.0655 ms (22.40%). Recovery engine time falls
from 168.249 to 144.3875 ms (14.18%). The common stable pre-menu cohort has
51/74 samples; its engine times are 168.414/138.9175 ms.

In frame-packed mode, both runs also pass 53 scoped checks. Complete menu and
recovery workload histograms match, with the same final residency and zero
retirements/cache clears. Menu samples are 24/34; combined uniform setup is
90.783/26.8275 ms and engine time is 299.061/221.4205 ms (25.96% reduction).
Recovery samples are 195/165; engine time is 303.455/239.683 ms (21.02%
reduction). The control has only 19 pre-menu samples and there is no eligible
pre-menu common cohort. Its unmatched warmup timing remains in the comparison
report and is not presented as a controlled result.

Inventory and later-third native images from all four static runs were visually
inspected after closure. Character/dagger preview, three fixed NPCs, buildings,
ground, fence and restored HUD are present; both frame-packed eye regions were
inspected. Thirty native frames across all six observations pass byte/FNV/PNG
checks; twelve were visually inspected. The two previous AI-enabled WP1408
pairs remain separate functional evidence with mismatched workloads.

## Closure and limits

All six observations and their review commands have exited. Emulator, owned
runners and timed controller helpers are stopped; the exclusive shared lease is
available and its lock retained. All fixture payloads, six owner content files,
input profiles, configurations and capture markers pass restoration checks.
No guest logs, guest memory or native captures were inspected during a run.
The inherited generic session gates remain false because bounded observations
stop from the host before ordinary session completion; 318 scoped checks pass.

The completion record reconstructs all derived tools and freezes the original
inputs, runtime reviews, comparisons, visual record and this document. It
requires eligible common cohorts in the menu and recovery; pre-menu coverage
is explicitly reported even when insufficient. This is a validation checkpoint
for packaging, not production acceptance. The original physical New Game and
stereo freezes remain unconfirmed, and the full port goal remains active.
