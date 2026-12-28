# WP-100 native RSX render-target checkpoint

Status: `emulator_tested`; WP-100 status: `complete`

The original `RsxRenderDevice` now allocates, binds, renders, reads, and samples
offscreen color and Z24S8 depth targets. It also renders two independent
1280x720 color/depth eye surfaces and composites them through reusable left/right
composition hooks.

| Check | Readback | Result |
|---|---:|---:|
| Color RTT clear / draw | `0x10401020` / `0x107f5150` | PASS |
| Raw Z24 near / far / clear | `0x3fffffff` / `0xbfffffff` / `0xffffffff` | PASS |
| Sampled shadow near / far | `0x10404040` / `0x10bfbfbf` | PASS |
| Left-eye clear / draw | `0x10602020` / `0x10805150` | PASS |
| Right-eye clear / draw | `0x10202060` / `0x10805150` | PASS |
| Color RTT FNV-1a 64 | `0x1b57fcf0c22c62bc` | PASS |
| Shadow sample FNV-1a 64 | `0x435a2958fe80f01b` | PASS |
| Eye composition FNV-1a 64 | `0x3734b0b30f3940d3` | PASS |
| Clean-rebuild ELF SHA-256 | `ea83e55e6af0696fdaad970ab1bd202e4ae00d4c15e473c0c0549f8c39d20cb9` | MATCH |

The color and shadow probes each use a 256x256 X8R8G8B8/Z24S8 pair. The eye
probe uses two independent 1280x720 X8R8G8B8/Z24S8 pairs. The two eye targets
consume 14,745,600 bytes; all probe targets together consume 15,794,176 bytes.
Pitches are aligned to 64 bytes.

## RPCS3 evidence boundary

The successful run used pinned RPCS3 `0.0.42-19745-2dc6cf01`, `--no-gui`, and
temporary `Write Color Buffers: true`. The runner restored the emulator config
byte-for-byte. The canonical TTY and RPCS3 log hashes are recorded in the JSON
report; the runtime evidence directory remains ignored because it is bulky and
machine-specific.

This proves the native RSX render-target substrate in the emulator. It does not
prove HDMI negotiation, frame-packed stereo, physical Move tracking, or final
performance on a console. No hardware run is requested at this checkpoint.
HDMI mode negotiation and 720p frame-packed stereo remain the first material
physical-hardware gate.

## Rolling update and provenance

The v0.4 update contains exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its tested
final package SHA-256 is
`516ed356800e3c057ea48aee4f11a7b57514eb5fec45c3a28b23d573d04abc38`.
NPDRM encryption remains byte-variable across packaging runs, so this identifies
the tested instance rather than a reproducible encryption transform.

All implementation and shader sources are original. No Quake II source or
generated shader microcode was imported; the external local checkout remains
read-only and concept-only.

## WP-100 closure

The three retained checkpoints cover clear/triangle/present, texture/indexed
draw/state, and color/depth/eye render targets. WP-100 is complete. The next
native-RSX gate is WP-105: label-fenced segmented upload epochs with deliberate
wrap and stall verification.
