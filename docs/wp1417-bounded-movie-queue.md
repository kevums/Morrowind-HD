# WP1417: bound decoded movie frames on PS3

WP1417 reduces the PS3 decoded video queue from 50 to two frames, retaining
the existing extra slot that protects the displayed image. At the original
intro's 640x480 RGBA size, the storage ceiling falls from 62,668,800 to
3,686,400 bytes. Desktop builds keep their original queue size. This fixes
the excessive queue storage exposed by the WP1416 intro integration; it does
not establish the cause or resolution of the original WP1400 hardware freeze.

All four consumers of the changed VideoState layout are rebuilt together.
Their unchanged controls reproduce the original objects exactly. The three
video objects change; the movieaudiofactory object remains byte-identical
after recompilation. The other 48 selected game objects and original source
tree remain unchanged. Four archive controls and all ordered member payloads
are verified. WP1417 does not perform another full control ELF relink; that
control was performed in WP1416 before changing FFmpeg libraries.

The finalized candidate has 585 imports, no unresolved savres branches, and
unchanged data/BSS sizes. Text decreases by 88 bytes. The runtime isolation
changes fixed-length data strings, retains all five code sections, and uses
settings profile OPENMWPS3-W1417. Its EBOOT SHA-256 is
`88d5f3de811b7309a1afdeb6e494d85b4facb7d7dc1205e6994b51d51b264866`.

Two closed RPCS3 static-interpreter observations use menu-driven New Game,
the original owned intro, and no automated character creation. Each passes
all 53 scoped checks, including actual `new_game_complete`, all three GOTY
masters/archives, no movie allocation error, and no fatal/ENOMEM error.
The inherited shell-session result remains false because its unrelated
session-completion contract is not fulfilled; it is preserved, not rewritten.

- Full playback lasts 59.345005 seconds. A native frame at host 245 seconds
  shows the red ashstorm intro sequence. New Game subsequently completes.
- Start at host 250 seconds ends playback after 30.788164 seconds. The
  estimated input-to-video-end interval is 0.027537 seconds, using the
  menu-sound/Cross alignment rather than independent clock synchronization.
  A later native frame shows Jiub, the ship interior, and the empty Name dialog.

Full session 86279 and Skip session 41149 exit 0 after 606.766 and 605.568
host seconds. Both emulator/controller processes are closed, the shared lease
is available, and settings/input/owned files are restored or unchanged.
Guest logs and captures are read only after closure. The exact runtime inputs
and evidence are bound by `reports/input/wp1417-completion-v1.json`.

Two tooling attempts failed before compiling/linking: the compiler checked
the wrong spelling of the PSL1GHT define, and the linker wrapper resolved a
relative archive path against the wrong directory. Both failures remain
recorded; corrected v2 tools succeed. Four verified temporary archives from
the rejected link attempt are removed, freeing 185,500,692 bytes. Failed
receipts and original archives remain. WP1416 stays rejected for hardware.

This work verifies intro playback and controller Start skipping in RPCS3.
Audible output, A/V synchronization, keyboard skipping, completed character
creation, current stereo modes, physical PS3 behavior, and FPS are not
established. Allocation-failure retry and exception cleanup behavior are not
changed by this queue bound. WP1414 v2.52 remains the delivered hardware
baseline until a separately audited update is produced.
