# WP-100 native RSX texture/index/state checkpoint

Status: `emulator_tested`; WP-100 status: `in_progress`

The original `RsxRenderDevice` now samples a three-level linear texture through
original Cg shaders, submits three quads through the 16-bit indexed path, and
verifies scissor, blend, depth, cull, viewport, and alpha-test state through
guest-memory render-target readback.

| Check | Readback | Result |
|---|---:|---:|
| Mip 0 / red | `0x10ff2020` | PASS |
| Mip 1 / green | `0x1020ff20` | PASS |
| Mip 2 / blue | `0x102020ff` | PASS |
| Scissor inside / outside | `0x10ff0000` / `0x102040ff` | PASS |
| 50% red over blue blend | `0x10800080` | PASS |
| Near green over rejected far red | `0x1000ff00` | PASS |
| Cull accepted / rejected | `0x10ff0000` / `0x102040ff` | PASS |
| Reduced viewport inside / outside | `0x10ffff00` / `0x102040ff` | PASS |
| Alpha-test rejected / accepted | `0x102040ff` / `0x1000ff00` | PASS |
| Texture-grid FNV-1a 64 | `0x4024d73df2a7c60f` | PASS |
| State-grid FNV-1a 64 | `0xa5df2d8489100ee7` | PASS |
| Clean-rebuild ELF SHA-256 | `d9241623406e36ad4006afd371348e118a75fa549a6def1e47684ca798aa7b12` | MATCH |

The X byte in the X8R8G8B8 render target remains `0x10`; color comparisons use
the R, G, and B bytes. Mip draws use explicit shader LOD plus the RSX sampler's
native 8.8 min/max LOD clamp, with the three levels stored at fixed-pitch linear
offsets.

## RPCS3 evidence boundary

The successful run used pinned RPCS3 `0.0.42-19745-2dc6cf01`, `--no-gui`, and
temporary `Write Color Buffers: true`. The runner restored the emulator config
byte-for-byte. The canonical TTY and RPCS3 log hashes are recorded in the JSON
report; the runtime evidence directory remains ignored because it is bulky and
machine-specific.

This is emulator evidence, not physical-console evidence. No hardware run is
requested for this checkpoint. HDMI mode negotiation and frame-packed stereo
remain the first material physical-hardware gate.

## Rolling update and provenance

The v0.3 update contains exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its tested
final package SHA-256 is
`3fd3bcda43ba186c3d432601de8c639d89af38051d6ac8aba82e5c11b1014742`.
NPDRM encryption remains byte-variable across packaging runs, so this identifies
the tested instance rather than a reproducible encryption transform.

Both new shader sources are original and locked with their compiled outputs in
`config/shader-toolchain-lock.json`. The separately installed NVIDIA `libCg.so`
is not bundled. No Quake II source or generated shader microcode was imported;
the external local checkout remains read-only and concept-only.

## Remaining WP-100 work

Render-to-texture, shadow/depth texture targets, and eye-target/stereo-composition
hooks remain open.
