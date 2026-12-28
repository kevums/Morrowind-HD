# WP-100 native RSX clear/triangle checkpoint

Status: `emulator_tested`; WP-100 status: `in_progress`

The original `RsxRenderDevice` initialized a two-buffer 1280×720 scanout, loaded original
vertex and fragment shaders, cleared a Z24S8/X8R8G8B8 target, drew a colored triangle,
presented 16 frames, and copied the final target into guest memory for deterministic
verification.

| Check | Result |
|---|---:|
| Clear pixel | `0x102040ff` |
| Frames presented | 16 |
| Readback grid | 64×36 (2,304 samples) |
| Triangle/non-clear samples | 729 (31.640625%) |
| Readback FNV-1a 64 | `0x6d512b1841c3fc6f` |
| ELF SHA-256 | `0068f9a130ac97ff6f1def18eb50c9aefdca9f049a5013174ceb506d772154b5` |
| Clean rebuild ELF match | PASS |
| Tested rolling-update EBOOT SHA-256 | `a1d8f75aea4a68d844c2b357c28c72298ea1632b87d117f62d09a76a23564609` |

## RPCS3 evidence boundary

The successful run used pinned RPCS3 `0.0.42-19745-2dc6cf01`, `--no-gui`, and a
temporary `Write Color Buffers: true`. The runner preserves and restores the emulator
configuration byte-for-byte. RPCS3's true `--headless` path services flip commands but
does not execute the host color-render path needed by guest render-target readback, so
it is not used for RSX visual probes.

The ELF and shader outputs are byte-reproducible. The pinned NPDRM tools introduce
per-run encrypted-byte variation, so EBOOT/PKG hashes identify the tested package
instance rather than a deterministic packaging transform.

This is emulator evidence, not physical-console evidence. No hardware run is requested
for this checkpoint; HDMI mode negotiation and frame-packed stereo remain the first
material hardware gate.

## Shader and donor boundary

Both Cg sources are original and their source/output hashes are recorded in
`config/shader-toolchain-lock.json` and the JSON report. The separately installed NVIDIA
`libCg.so` is never bundled; redistribution and generated-output terms remain a separate
review gate.

No Quake II source or shader microcode was imported. Public direct-RSX behavior informed
a clean-room platform-API implementation; the mutable local Quake II tree remains
concept-only and read-only.

## Remaining WP-100 work

Texture/mipmap sampling, indexed draws, the state matrix, render-to-texture/shadow
targets, and eye-target hooks are not covered by this checkpoint and keep WP-100 open.
