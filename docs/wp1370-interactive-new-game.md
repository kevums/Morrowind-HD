# WP1370: ordinary New Game with visible checkpoints

The previous goal turn made progress: v2.42 was built, independently audited,
delivered and committed as 11650fd1. Full ship exit/character creation remains
unverified. This follow-up uses the same v2.42 hardware executable unchanged.

## Host observation changes

The new base runner is an additive copy of WP705. Its observation loop reads
no guest TTY, session marker or handoff trace. It stops at a bounded host timer
or a host-owned observation.stop file, then copies/evaluates the CLOSED guest
evidence. The historical runner remains unchanged. The loop's session=0 output
is expected and makes no statement about guest handoff progress.

The external ViGEm helper retains the already-tested menu/name/tutorial input
sequence through 490 seconds. From 495 seconds onward it accepts one bounded
host-authored command at a time. Buttons, sticks and triggers are held at most
three seconds and then neutralized. Command bytes and receipts are hashed.
Capture and finish commands request the existing native renderer capture and
end observation. There are no player-position writes or internal chargen hooks.

The Computer Use skill was read, but node_repl/sky tools are not exposed in this
session. The first Pillow HWND capture unexpectedly included occluding desktop
windows and is REJECTED as game evidence. It is window-0001.png; do not use it
for navigation or publish it. Direct Win32 PrintWindow with PW_RENDERFULLCONTENT
and DPI awareness captures the selected live RPCS3 window correctly, without
focus changes or a desktop fallback. The tool checks the host-recorded PID,
executable path and ordinary unlocked input desktop before capture. Images from
this host path are navigation evidence, not native framebuffer acceptance.
The final native PPM still requires post-shutdown pixel-hash verification.

## CLOSED run

Runtime stage: artifacts/diagnostics/wp1370-interactive-new-game-rpcs3-v1
Evidence: reports/runtime/wp1370-interactive-new-game-rpcs3-0001
The 1800-second observation bound stopped RPCS3; reported elapsed is 1805.239
seconds. Owned helper stopped, shared lease released and configuration/input/
title/capture-file restoration passed. All 398 payloads and six owner files
passed their audit; zero fatal/ENOMEM log lines. No native compilation occurred.

The timed Start press missed OSK acceptance. External Start then accepted the
keyboard and Cross confirmed the displayed five-byte name `11111`. The original
one-byte name check remains false. Twenty-five externally issued controller
commands reached the upper ship room near the exit ladder. The first staircase
approach returned to the lower corridor; the second completed the stairs and
walked around the opening. There is no ship exit or race selection evidence.

The observation bound ended before kind=capture was sent; both capture checks
remain false. Window 0033 failed because the recorded process had stopped.
The independent assessor's explicit navigation-only mode verifies closed log,
identity and command integrity without converting these failures into a pass.
The separate host-window review seals 31 direct PrintWindow images and excludes
rejected image 0001. No native framebuffer acceptance is claimed by this run.

Preserve executed runners/helpers and all raw failures. A future interactive
run must reserve time for native capture before its host deadline. Hardware
feedback now takes priority: the user reports New Game and 720p frame-packed
freezes in latest v2.42. See `docs/wp1370-hardware-freezes.md`. No new package or
full character-creation/hardware claim is made. Full goal remains active.
