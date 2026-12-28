# WP-610 physical keyboard and XMB OSK text input

## Result

WP-610 completes the native SDL bridge required for OpenMW text entry on PS3.
The existing PSL1GHT USB keyboard and mouse drivers remain active. When OpenMW
focuses a MyGUI edit field and calls `SDL_StartTextInput`, SDL now reports
screen-keyboard support and opens the PS3 XMB on-screen keyboard only when USB
keyboard 0 is absent.

The bridge was built from pinned SDL source commit
`ff728706388b4cfa0bd666e3a8897987e1400681` with the locked GCC 13.2.0
toolchain. The resulting SDL archive SHA-256 is
`ce1328e2cfb836787cf1659cceb9a43c842b8709d280a151fab8eef516d729b1`.
OpenMW links the bridge and all OSK services; its debug ELF SHA-256 is
`56da51fd8c100d39b369db7de5556845d4cbec2a5f0a81fc5cec2a08d4daeb2f`.
The final `.got` remains 51,512 bytes (`0xc938`), 14,024 bytes below the
single-TOC limit.

## Runtime behavior

- Query `ioKbGetInfo` before allocating OSK resources. A connected physical
  keyboard suppresses the OSK and preserves ordinary keyboard input.
- Allocate the OSK's 4 MiB memory container only on demand and destroy it only
  after the asynchronous unload event, or immediately if initial load fails.
- Use the pad-driven full keyboard panel, centered on screen, with a maximum of
  255 UTF-16 code units.
- Handle loaded, done, canceled, input-entered, and unloaded sysutil events on
  SDL's existing callback slot.
- Convert UTF-16 surrogate pairs safely to UTF-8 and submit committed text via
  `SDL_SendKeyboardText`, preserving OpenMW's normal insertion semantics.
- Abort on `SDL_StopTextInput`. If an asynchronous unload request fails, retain
  all live callback storage rather than freeing it prematurely.

The production bridge does not open the OSK at startup. SDL's startup hint
continues to suppress that behavior, and an OSK appears only while OpenMW has a
real text-input focus.

## Build and emulator evidence

The SDL builder now verifies the locked toolchain before compiling, applies
and hashes the WP-610 overlay, gates the physical-keyboard check and async OSK
lifecycle in source, and verifies the OSK symbols in the archive. The focused
WP-605/WP-610 contract suite passes 23 tests.

Diagnostic v1.15 was linked against that archive and run from the owned full
GOTY runtime using RPCS3 0.0.42's static PPU interpreter. The schema-5 gate
observed the full startup trace, a 1280x720 renderer handoff, all native RSX
marker files, installed runtime resources, a live engine, no emulator fault,
no `CELL_ENOMEM`, and zero fatal lines. The bounded run lasted 28.706 seconds.
RPCS3 configuration was restored byte-for-byte, and the owned runtime was
restored to production v0.97 EBOOT SHA-256
`e759b93b64881e27ff72fd64e122bc6ef64dfa824bba93fc84d702098010df4f`.

The normal automated startup never focuses a text field, so the absence of a
`WP610_OSK_OPEN` marker is expected. This run proves that the linked bridge does
not regress startup; it is not positive evidence that RPCS3 or a real PS3 drew
the OSK.

Runtime evidence:

- `reports/runtime/wp610-owned-goty-rpcs3-0042-interpreter-v4`
- EBOOT SHA-256:
  `cdf22c3cd8b259080d9342da69c6511c60d8e58f2531a0817214e6db7185d122`
- Finalized v1.15 package SHA-256:
  `bb1e586a1d3af7d8c59dd5082802c6f0155208e6ab08127831507c22a89e13a1`
- The update contains only `PARAM.SFO` and `USRDIR/EBOOT.BIN`; it contains no
  proprietary game data.

## Real-PS3 observation (2026-08-20)

Kevin installed the base/update sequence on real hardware. The OpenMW PS3 Game
Shell launched and rendered its native pre-game page. Selecting `START GAME`
then returned to XMB, and the player-name field was never reached. The installed
engine package contained only free OpenMW runtime files and no Bethesda content
or content-selection layer. OpenMW can exit at that explicit no-content
boundary, so this observation does not establish a crash or localize a fault to
the renderer handoff. It confirms the native pre-game surface on hardware and
blocks, but does not fail, the OSK acceptance check. The old C++20 bootstrap
probe did not launch and is not a runtime dependency of v1.15.

## Real-PS3 acceptance check

Install diagnostic v1.15 over title `OMWP00010` and use a real DualShock 3.

1. With no USB keyboard attached, start a new game and advance to the player
   name edit field. The XMB OSK must open. Enter `Nerevar-é`, accept it, and
   confirm the edit field receives the text.
2. Repeat and cancel the OSK. The edit field must not receive canceled text,
   and the game must remain responsive.
3. Restart with a USB keyboard attached before launch. Advance to the same edit
   field. The XMB OSK must not open, and typing `Nerevar42` on the physical
   keyboard must populate the field. Mouse behavior should remain unchanged.

After the check, reinstall the v0.97 production update if the console should
return to the rolling baseline.

## Remaining boundary

A content-backed real-console run must reach the title menu before the
player-name field is reachable. Positive XMB OSK presentation, commit/cancel
behavior, physical-keyboard suppression, and USB mouse retention remain
unobserved rather than failed. Gameplay, performance targets, Move modes, and
the other project-wide requirements remain separate work packages.
