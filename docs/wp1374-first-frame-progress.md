# WP1374 first-presentation diagnostic candidate

The received sequential-mode hardware trace stops in the first flip wait,
after CPU submission and flush. See `wp1374-hardware-freeze-evidence.md`.
This candidate adds observations to the exact WP1372/v2.43 renderer, retaining
the other 38 native replacement units. It is not a freeze fix and does not
include the separately prepared WP1373 menu optimization.

## Observations

The first ordinary frame arms two private labels: command consumption at 248
and backend completion at 249. Existing upload labels are 240..242, resource
retirement uses 244..246 and the device idle fence is 250. Arming clears only
the two new labels, once, before they are submitted. No diagnostic milestone
is polled, no label satisfies an existing fence, and draw/presentation calls
are retained in their original order. Backend markers add GPU ordering and
can change timing; this candidate is unsuitable for performance comparison.

At most 32 milestone pairs and 32 persistent records are emitted. The normal
first frame uses fewer. Logging stops after the first observed successful
flip; original WP1372 stall/resume observations can still snapshot the saved
state, explicitly marked inactive. Null label/register pointers and file-open
failure are handled. Snapshots read volatile registers once each; they are
not atomic and do not prove simultaneous queue/backend/flip state.

The additional console file is:
`/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt`.
Existing WP1372 wait logging remains in its original file. Each label value
encodes `(milestone_sequence << 8) | stage`. Decode the low byte as:

| Stage | Commands preceding this marker |
|---|---|
| 10 | Frame begin, before target clears |
| 20 / 21 | Left / right eye target clear |
| 30 | Ordinary UI/world draws submitted |
| 31 | End-world-frame resource retirement submitted |
| 40 | Start display composition |
| 41 | Display target clear |
| 42 | Composition program binding |
| 43 / 44 | Left / right composition draw |
| 50 | Composition and draw-state restoration |
| 60 | Presentation filter and pacing; before flip submission |

Command and backend values can differ. A stalled wait with stage 60 complete
would narrow investigation toward presentation; earlier progress would narrow
it toward preceding GPU work. Neither alone proves a root cause. Monoscopic
frames omit eye/composition stages. Frame-sequential observation intentionally
ends on the first eye's completed flip, before its second eye is submitted.

## Host verification

`wp1374-first-frame-host-v1` passes ASan/UBSan and rehashes 281 files. It executes
the actual candidate helper, wait and present bodies with mocked SDK status,
and retains every WP1372 wait regression. Tests cover four profile contexts,
different command/backend progress, permanently pending flip status, real
completion conditions, no rearming, null labels/registers, failed file opens
and bounded commands/logs. Entire frame methods and GPU rendering are not
executed by these host tests. Hook placement is reproduced from the pinned
source using unique method/statement anchors.

Source SHA-256:
`e0327b254c1d8b002620fb2a7948f721b0d80bd15003d7b9846096251b9492ec`.
Native compile/link/SELF passes: exact control reproduction, one rebuilt and
38 retained units, 585 imports, zero savres and full source restoration.
Raw ELF `49def79593a2f749b11241e03a66a4787d63509eaec46d54cebbbb8e33cda869`;
linked ELF `846f9c97631dd41acd689d240686eae1e65a90e6cec21a11f69f06a7abfce2f8`;
unisolated EBOOT `9e82f04c771ac32c17da7b3fcf43401667de7b3ba904defb63946b1c2d5c102b`.
Independent native audit passes with 4,569 rehashed files in
`reports/renderer/wp1374-first-frame-native-audit-v1.json`. Native identity:
`6b351d0394193b7a670bef939a2368fe70789a21b67f77eb40f138ecae61b37d`.
Runtime and package results below supersede this source-build checkpoint.
No physical PS3 acceptance exists for this candidate.

## CLOSED runtime and v2.44 package

The isolated SELF preserves all five executable sections after reconstructing
152 fixed-length boot/probe string replacements. Eleven compiled sentinel
paths remain from the inherited feature allowlist; other compiled diagnostic
paths are disabled. The new independent verifier initially expected every
path disabled, rejected that expectation, and was corrected to verify the
existing allowlist and exact replacement set. Native/isolated code did not
change to satisfy that check.

Isolated EBOOT `6bb8745a7189256b147caeaf2fd38d2357d5cbb37662c617a593640a167b4465`;
fresh profile `OPENMWPS3-W1374`; stage has 398 files/63 directories, no owner
content or save fixtures. Existing v2.43 configuration is byte-identical.

Three static-PPU RPCS3 observations are CLOSED:

| Mode | Seconds | GPU records | Wait records | Scoped checks |
|---|---:|---:|---:|---:|
| Mono | 154.371 | 7 | 7 | 42/42 |
| Sequential | 184.289 | 13 | 7 | 42/42 |
| Frame-packed | 184.170 | 14 | 11 | 42/42 |

All end their first-frame GPU trace in `flip_complete`, with command/backend
labels equal to the final queued milestone. No slow wait is observed. The
398+6 payload/owner checks, existing input/config/profile/capture/diagnostic
file restoration, helper/process shutdown and shared-lease release pass.
Executed runner/helper/base-runner copies match the sources. Guest files were
read only after the owned emulator closed. Zero fatal/ENOMEM lines. Generic
inherited session gates remain false; these are scoped menu observations.

All native PPM hashes and lossless PNG conversions pass; all three images were
opened with view_image. Mono and the sequential first-eye capture show the
readable title menu. Frame-packed has two matching menus and a black 30-row
gap. Their RGB pixels match v2.43. Sequential shutter synchronization, second-
eye native capture, world depth, interaction, New Game and physical FPS remain
unverified. See `reports/input/wp1374-menu-visual-v1.json` and the three reviews.

The signed v2.44 diagnostic update is 26,615,840 bytes, SHA-256
`b33ac0b20a7db2e06f990d77ae419f81e447c124217c60f9aa74d52f27f41127`.
Installation/log collection is documented in `wp1374-hardware-check.md`.
This remains a diagnostic update; no freeze fix is claimed.

Reproducible tools:

```
python3 tools/prepare_first_frame_progress_wp1374.py --output artifacts/diagnostics/wp1374-first-frame-source-v1
python3 tools/probe_first_frame_progress_wp1374.py --source-root artifacts/diagnostics/wp1374-first-frame-source-v1 --output artifacts/diagnostics/wp1374-first-frame-host-v1
bash scripts/build-first-frame-progress-wp1374.sh
python3 tools/audit_first_frame_progress_wp1374.py --native artifacts/diagnostics/wp1374-first-frame-nativepack-v1/candidate-identity.json --output reports/renderer/wp1374-first-frame-native-audit-v1.json
```

Outputs must be new. Native build requires the shared build/RPCS3 lease and
no running RPCS3 process. Do not boot an unisolated nativepack. Staging uses
`scripts/stage-first-frame-hardware-wp1374.sh`; isolation is independently
checked by `tools/verify_hardware_isolation_wp1374.py`. Runtime uses
`scripts/run-first-frame-menu-rpcs3-wp1374.ps1`, with assessment by
`tools/assess_first_frame_menu_wp1374.py`. Packaging and independent audit use
`tools/package_first_frame_hardware_wp1374.py` and
`tools/audit_hardware_package_wp1374.py`. Physical compatibility remains
unverified until a console retest.
