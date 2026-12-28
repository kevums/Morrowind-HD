# WP1307 - terrain submission recovery and capture limitation

The WP1305 texture-pair lifetime fix now passes the previously failing live
first-terrain-frame checks. WP1307 reuses the unisolated WP1306 executable and the
same full-GOTY cabin-to-coast save, 4096 camera distance, standard fog, Balanced
mono 720p, distant terrain/object paging off. Only EBOOT differs from WP1304's
409-file fixture; all payloads and six shared owner files reverify after runtime.
No new hardware package or renderer change was made.

Runtime `reports/runtime/wp1307-texture-pair-lifetime-rpcs3-0002` ran 318.671 seconds
without faults. All 34 nearby checks and 15 strict terrain checks pass. Each of
frames 263-278 submits ten weighted bases, 21 terrain blends, one water draw,
three sky draws and 10-13 other draws, with zero lowering skips. Previously the
first frame submitted six bases, no blends and one failed draw. The initial-skip
diagnostic now remains absent, as required. Ninety exterior update samples span
181.210287 seconds; minimum available memory is 22,585,344 bytes. These are
instrumented RPCS3 observations and do not establish hardware FPS.

Direct image review prevents broader acceptance. The frame-270/buffer-1 PPM
contains a horizontal band around rows 402-535 with duplicated scene content and
crosshair. Foreground textures, rock, deck/rails and HUD are visible, but water/
terrain/sky composition is not accepted. The band aligns with the 134-row chunks
used by `RsxRenderDevice::captureNativeWorldFrameTo`: the 1 MiB readback page and
7808-byte destination pitch (7680 + 128). This suggests a transfer synchronization
or cache issue; it does not establish the cause. Check transfer completion and
compare with the displayed framebuffer before changing terrain based on this
image. Two earlier frame-state rejections and three extractor rejections per
main frame remain separate open issues.

The first attempt (`...-0001`) stayed in the cabin despite completed helper
input. RPCS3 listened to XInput #1; a separate live ViGEm query found the helper
on #2 while #1 remained occupied. The test runner now creates a temporary copy
of the Default profile that selects the actual ViGEm XInput user index. It uses
`vigem_target_x360_get_user_index`, not the bus index. Runtime v2 confirms #2 was
loaded and coast entry succeeded. Original controller bindings, active profile
and pregame record are restored; the temporary profile is removed. This repair
affects the host test harness and does not fix the owner's physical PS3 timeout
issue. The original failed evidence is preserved.

Reproduce with the existing WP1307 stage and a new evidence directory:

```powershell
./scripts/run-nearby-texture-pair-rpcs3-wp1307.ps1 `
  -Rpcs3Exe 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe' `
  -EvidenceDirectory reports/runtime/wp1307-texture-pair-lifetime-rpcs3-0004
```

Then run `tools/analyze_terrain_depth_routing_wp1300.py` with `--first-skip
--work-package 1307`, the same stage/evidence and EBOOT hash
`3d49a6465efadbe14ad9755a859af315f732dcd0cd44dd6341d76abf88389bc7`.
The work-package option changes evidence naming only; all strict checks remain.
Twenty-five targeted Python tests and PowerShell parsing pass. The result report
is `reports/renderer/wp1307-texture-pair-runtime.json`; capture
`artifacts/diagnostics/wp1307-nearby-readback.png`. Full nearby categories,
whole-frame cost, stereo, hardware behavior and controller timeout recovery
remain unvalidated. Continue nearby correctness before distant land.

WP1308 subsequently ran the same image and fixture as `...-0003`: all 34 nearby
and 15 terrain checks passed again. Its independently observed display and guest
capture were both clean, at different unproven frame times. This does not erase
the failed visual observation above or establish a fix. See
`reports/renderer/wp1308-coast-display-control.json` and
`docs/wp1308-readback-transfer.md` for the repeat and transfer-probe limitations.
