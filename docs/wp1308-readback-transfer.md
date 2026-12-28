# WP1308 — clean coast repeat and isolated readback comparison

The unchanged nearby renderer passed the terrain submission checks again. The
earlier duplicated horizontal band remains an intermittent, unresolved observation;
no game renderer, SDL controller code, or hardware package changed in WP1308.
WP1306 v2.36 remains the latest delivered hardware package.

## Coast repeat

`reports/runtime/wp1307-texture-pair-lifetime-rpcs3-0003` ran 318.538 seconds using
the same WP1306 unisolated EBOOT and WP1307 fixture. All 34 nearby and 15 strict
terrain checks pass. Every main frame 274–289 includes ten weighted terrain bases,
21 blends, one water draw, three sky draws, and zero lowering skips. There are
83 exterior update samples across 168.327684 seconds, with 22,323,200 bytes of
minimum available memory. All 409 payloads and six owner files reverify. The
temporary virtual-pad profile was removed and original controller settings restored.
Generic session_ready/session_finished remain false; the scene-specific gates pass.

Directly observed RPCS3 output and its separately captured guest image both lack
the duplicated band in this repeat:

- `artifacts/diagnostics/wp1308-control-displayed-coast.jpg` and its JSON sidecar
  archive the native window screenshot independently of the guest readback.
- `artifacts/diagnostics/wp1308-control-readback.png` converts the closed guest PPM.
- The images are not proven to show the exact same frame. Weather is not locked
  across runs. A clean repeat does not erase WP1307's failed visual observation.

Report: `reports/renderer/wp1308-coast-display-control.json`.

## Transfer comparison

The asset-free PPU probe uses the actual 1280×720 capture geometry, 7680-byte source
pitch, 7808-byte destination pitch, and a reused 1 MiB readback page: 134 rows per
band. A deterministic CPU-filled pattern in local RSX memory provides the expected
pixel values. Eight full-image rounds per mode check 7,372,800 pixels each.

| Mode | Copy and completion | Mismatches |
| --- | --- | ---: |
| image_backend | SetTransferImage, backend label, destination cache flush | 0 |
| image_finish | SetTransferImage, rsxFinish, destination cache flush | 0 |
| raw_backend | M2MF setup APIs, backend label, destination cache flush | 0 |
| raw_finish | M2MF setup APIs, rsxFinish, destination cache flush | 0 |
| image_backend_preflush | Image/backend path with an additional pre-copy flush | 0 |

The completed run `reports/runtime/wp1308-readback-transfer-probe-0006` took
7.909 seconds, checked 36,864,000 pixels, exited zero, and restored the original
RPCS3 config, logs, and probe-file state. The requested static PPU interpreter is
verified in the actual emulator log. No fatal/ENOMEM/trap condition occurred.
Five nonfatal CRT shutdown errors remain: closing unopened standard descriptors
0–2 and attempting to release the empty heap-region sentinel. Preserve them in
the log; this is not an error-free runtime claim.

The final build is `artifacts/diagnostics/wp1308-readback-transfer-probe-v8`.
Source and build-script snapshots, link map, hash list, and a passing zero-branch
inline-savres audit are retained there. EBOOT SHA-256:
`b829c88631e049a900353bcaaeffda6c794b52f8f2be2ebe4743f92626b9ff63`.
The probe uses the game's verified early runtime prefix, actual 1 MiB-backed
command memory, and the game's 1 MiB command / 2 MiB host buffer sizes.

Report: `reports/renderer/wp1308-transfer-comparison.json`.

## Failed setup controls retained

- Build v1 lacked PSL1GHT environment setup. Runtime 0001 used v2 without SFO and
  selected the deprecated root config instead of `config/config.yml`.
- Runtime 0002 used v3 with SFO and verified static decoding, but still exited
  before main. The missing early-runtime link prefix was corrected in v4.
- Runtime 0003 reached main with v4 but GCM rejected the malloc-backed command
  memory. The general heap has 64 KiB backing; alignment alone is insufficient.
- Runtime 0004 used v5 and passed both image modes, then timed out in the SDK's
  high-level SetTransferData helper. The pinned implementation compares unsigned
  pitches with a negative bound and uses `while (--rowCount >= 0)` with unsigned
  rowCount. The ELF disassembly confirms the unconditional row loop. The current
  repository renderer has no call to that helper. The probe instead uses the
  bounded public SetTransferDataMode/Format/Offset APIs; the SDK itself is unchanged.
- Build v6 caught the wrong time-header include; v7 corrected it. A mistyped
  expected EBOOT hash was rejected before launch, then corrected. Runtime 0005
  passed four modes, then stalled in the final image mode with the undersized
  64 KiB command buffer. Matching the game's buffer sizes in v8 let all five finish.
  Command-buffer rollover is implicated, not proven to be a game renderer defect.

The local pinned SDK source is
`/home/kevums/.cache/openmw-ps3/PSL1GHT-e965e3d8/ppu/librsx/commands_impl.h`;
the bounded disassembly is `artifacts/diagnostics/wp1308-sdk-transfer-data-disassembly.txt`.
The upstream [PSL1GHT command implementation](https://github.com/ps3dev/PSL1GHT/blob/e965e3d895e13f4d6118e14556e7791967060ce6/ppu/librsx/commands_impl.h)
is supporting source, not a replacement for the pinned binary evidence.

## Reproduction and limits

Build with `scripts/build-readback-transfer-probe-wp1308.sh` in WSL. Set
`OPENMW_PS3_WP1308_OUTPUT_ROOT` to a new directory for another build; make_self
signing is nondeterministic, so supply its verified EBOOT hash to the runner.
Run the existing final image with:

```powershell
./scripts/run-readback-transfer-probe-wp1308.ps1 `
  -Rpcs3Exe 'F:\DEV\OpenMW PS3\.cache\rpcs3-0.0.42-19745-2dc6cf01\portable\rpcs3.exe' `
  -EvidenceDirectory reports/runtime/wp1308-readback-transfer-probe-0007
```

The runner refuses a live RPCS3 instance, changed image/SFO, or reused evidence
directory. It copies guest evidence only after emulation stops. Complete execution
and pixel agreement are separate result fields; a differential test can complete
while detecting a mismatch.

This probe does not draw the source with the GPU, overlap draws with capture,
advance the source between rounds, or reproduce the complete game command stream.
Its timings are diagnostic interpreter timings, not hardware copy speed or FPS.
It rules out a deterministic pitch/tile-layout failure in this static fixture;
it does not clear GPU source ownership, command rollover, cache timing, or the
intermittent game capture. Do not add a global GPU finish on this evidence.

Next work remains nearby rendering: examine a changing GPU-produced source and
independent displayed output when investigating captures, then validate populated
buildings/actors/effects/hands and whole-frame cost with distant land off. The
physical controller timeout/reconnect issue remains uncorrected.
