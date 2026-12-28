# WP1362: combine menu, global-map and keyboard corrections

The hardware candidate combines WP1361's unchanged 34 game objects with the
audited WP1356 SDL archive. It includes the 640-entry UI cache, offscreen menu
clipping, CPU global-overlay publication, and ordinary name-entry focus fix.
The SDL archive differs from the reconnect baseline in only the events member;
147 members are retained. Reconstructed game archives must match WP1361
exactly before linking. No production source/object/archive is overwritten.

The native link and 3,641-file audit pass: 34 retained game objects, 147
retained SDL members, all 45 protected originals, 585 imports and zero inline
savres branches. Reconstructed archives matched WP1361 exactly and their WSL
scratch directory was removed after linking. Native identity:
`c4082bf71b76ba63af9a6532aa6319d6e2a3649732183b2a3d4148aa052f9b95`.
Raw ELF: `e2f44c240693612d9c70b5f7bd9237ddb31f4a47312dba85a754bd1da5d2000f`.
Linked ELF: `bb84a6ac1c14f8beabdbb2b96fbec026fe698689221eeffc8c8325dff87da90f`.

Hardware isolation/staging and independent reconstruction pass, preserving
all five executable sections and all 152 expected string edits. The stage is
`artifacts/diagnostics/wp1362-menu-map-hardware` (398 files, 63 directories).
Isolated EBOOT:
`5744e6478cc294bb58c3fa1bf07621fe1c099ada00a0e831b3b5ce54574f6777`.
Payload manifest:
`1b58cf8b70092a4220897b6f0b21e177c81008bd537fbc718a5c1cf2afc4474d`.
The exact hardware-image menu regression is CLOSED after 137.102 seconds.
All 36 independent scoped checks pass, including main-menu-first launch,
Options navigation and confirmation before/after simulated disconnect,
legacy diagnostic isolation, and restoration/audit of 398 payloads plus six
owner files. WP1363 is also CLOSED after 494.508 seconds with all 43 scoped
checks passing, the same restoration/audit and the shared lease released.
External controller input selects New Game, enters/accepts a keyboard name,
and confirms the name dialog. The captured textured ship interior, guard,
second NPC and tutorial are visible. Pixel FNV is `d3f4d7ce2cf3d039`; the
lossless PNG was viewed. No internal chargen automation is enabled.

Packaging and independent package audit pass. Hardware delivery is now WP1362
v2.40; production-source baseline remains WP1350. The package is 26,576,400
bytes, SHA-256 `f24c111d160a5ceb05254ab4cd40e4c21fc454f0e5c0dd075fd27fd0a97e5822`.
See [installation and scoped hardware checks](wp1362-hardware-check.md).

Prepared hardware staging retains title OMWP00010, uses version 02.40 and a
fresh OPENMWPS3-W1362 input profile, and starts at the main menu. It reuses the
398-file owner-content-free layout, with all 152 boot/log/probe string edits
independently reconstructable and all five executable sections unchanged by
isolation. Old enabled diagnostics stay inert under absent private w1362of
paths. The combined image's ordinary menu/reconnect test and WP1363 controller
name-entry/visible-ship regression both passed before packaging.

This candidate does not fix local maps or actor-preview rendering. Full
ordinary chargen, prison-ship exit, physical FPS and timeout recovery remain
unaccepted. The local-map producer also needs deferred global exploration
publication; see `docs/native-local-map-next.md`.
