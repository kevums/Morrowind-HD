# WP1400 — PS3 menu navigation follows restored focus

The PS3 pause menu can reopen with Save highlighted while D-pad navigation
still treats Return as the current button. WP1400 makes the D-pad use MyGUI's
actual focused widget, which is also the target of Cross/Space activation.
The native candidate preserves the WP1398 map and save-preview corrections.
RPCS3 validation of this candidate is pending. The full port goal remains active.

## Cause and change

`MainMenu::updateMenu` seeds `mPs3ControllerFocus` and MyGUI focus with Return
when opening the pause menu. `WindowManager::pushGuiMode` then calls
`KeyboardNavigation::restoreFocus` after updating that GUI mode. This restores
the previously selected widget, without updating the separate PS3 string.
Consequently, Cross can activate Save while Down navigates from Return to New
Game. The WP1399 runtime observations exposed this disagreement.

The patch reads `MyGUI::InputManager::getKeyFocusWidget()` inside the existing
PS3 D-pad handler and compares visible button pointers to that widget. It
retains the button order, visibility filtering, wraparound, no-focus fallback,
Cross activation, and B/Start behavior. The existing member remains in the
class, so no header or class layout change is needed. Preprocessed desktop
source is unchanged.

The exact retained source comes from WP1398's `engine_applied_copies`, not the
parked working source. Its main-menu consumer was last changed in WP1375;
its SHA-256 is
`4388837748c708e958f5508182eca097fa4bb28ff0ac132d743acdecdab40060`.
See `overlays/openmw-0.51.0/wp1400-ps3-menu-focus.patch` and the control/candidate
copies under `artifacts/diagnostics/wp1400-menu-focus-source-v1`.

## Verification

The host test executes the complete actual `MainMenu::onControllerButtonEvent`
body with modeled GUI/focus services. Both retained and candidate variants
pass 22 scenarios with ASan/UBSan and warnings treated as errors. The retained
variant reproduces both mismatches:

| Actual focus, stale PS3 name | Input | Retained result | Candidate result |
| --- | --- | --- | --- |
| Save, Return | Down | New Game | Load |
| Load, Return | Up | Exit | Save |

The remaining scenarios cover both directions around the visible pause ring,
activation after movement, title menus with and without a save, null focus,
no visible buttons, one visible button, and B/Start behavior. The host test
models focus changes; it does not render MyGUI or prove native controller timing.
Its result is `artifacts/diagnostics/wp1400-menu-focus-host-v1/result.json`, SHA-256
`99a9697c75ccf9d432e68592ad878145211a9fee5f627f3a8e7b11401f0dd448`.

Native build tools are derived from WP1398 with recorded, reconstructible edits
in `reports/input/wp1400-native-tool-derivation-v1.json`. The first generator
attempt stopped on an optional name substitution before any native compilation;
the completed derivation verifies identical already-generated outputs.
One retained menu object reproduces byte for byte. One replacement compiles,
with the same 544 dependencies, while 44 selected objects remain unchanged.
The sole temporary source substitution is restored in a `finally` block.
ROOT stays parked at WP1350 and is not built directly.

`scripts/build-menu-focus-wp1400.sh` runs the control, replacement, link,
independent audit and boot-isolation checks under the shared PS3/RPCS3 lease.
The native audit checks the three reconstructed archive controls, preserved
PNG correction, shared renderer/preview bindings, 585 imports, zero inline
savres branches, and the existing 39-file restoration manifest. Isolation
reconstructs all 152 string edits and preserves all five executable sections.
The fresh profile is `OPENMWPS3-W1400`; existing w1372 wait, w1374 GPU-progress
and w1375 New Game diagnostic filenames remain available.

Native outputs are under
`artifacts/diagnostics/wp1400-menu-focus-nativepack-v1` and
`artifacts/diagnostics/wp1400-menu-focus-isolated-nativepack-v1`. Use the exact
identities in `reports/renderer/wp1400-menu-focus-native-audit-v1.json`,
`reports/renderer/wp1400-menu-focus-isolation-v1.json` and
`reports/input/wp1400-completion-seal-v1.json`. The seal records candidate
completion, not runtime acceptance.

The native identity SHA-256 is
`d585e8ccdeae4de43c0843655adc7a361f752197ccd1f3e1605cc153f06d173d`.
Only the engine archive changes; the other two reconstructed archives exactly
match their retained versions. The corrected WP1396 PNG archive remains
`06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580`.

The independent audit passes 5,296 file hashes and has SHA-256
`661134879b1375476ca06ac98b879c4e924687dfb739397d0b934faf6bc895dc`.
The isolated EBOOT SHA-256 is
`4a435b3bcb947bf138dcc46d0198614806e25186106d9c2d6fc7204e6cc25780`.
Native session 87193 exited successfully and runner PID 384 stopped. No RPCS3
was launched. The lease was released, an exclusive probe passed at
2026-09-22 00:20:45 UTC, and M.A.G. was notified that the slot was free.
The lock file remains in place. The native session output and independent
closure record are retained in `reports/renderer/wp1400-native-session-v1.out`
and `reports/renderer/wp1400-native-closure-v1.json`.

## Next runtime check

Use the WP1400 isolated executable with the private interior fixture and the
immutable payload/writable-runtime-copy approach from WP1399. Coordinate the
shared RPCS3 lease, record the actual session/PID, and inspect guest files only
after closure. Check Save focus after closing/reopening pause, Down to Load,
Up back to Save, both wraparound directions, Cross activation and B/Start return.
Match the visible highlight and actual dialog to the native `MENU_ACTION`
records; a log of the old seed alone is insufficient. Keep the normal save,
load and map paths available for regression checks.

The latest hardware update remains WP1385 v2.47. Physical New Game and stereo
freezes are still unresolved. This menu edit does not establish hardware
stereo support or performance. The existing hardware engine-log question is
pending and must not be repeated. Local-map presentation, ICU labels and the
native load-error path also remain open.
