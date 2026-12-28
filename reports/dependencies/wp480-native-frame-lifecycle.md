# WP-480 native frame-lifecycle certificate

Status: an exact packaged RPCS3 probe passes the explicit native frame
lifecycle and one-flip invariant; the complete OpenMW target links and packages
with an external-RSX SDL; RPCS3 still stops before `main` at its large-SELF
loader boundary

## Single RSX and presentation owner

`RsxRenderDevice` now owns RSX initialization, video configuration, display
buffers, command submission, and flips. Its process-local
`NativeFrameLifecycle` exposes the active surface and four operations:

- `beginFrame` waits for the preceding flip, selects the next double-buffered
  surface, restores native draw state, and begins the native world/UI frame;
- a second begin while that frame is active succeeds idempotently;
- `presentFrame` ends the native world/UI frame and submits exactly one flip;
  and
- a present without an active frame fails closed.

Legacy `glFlush` and `glFinish` remain command-buffer submission and idle-wait
operations. Neither owns presentation. The validated mono probe surface is
1280x720, 32-bit color, Z24S8 depth/stencil, and double buffered.

OpenMW creates a visible SDL window without `SDL_WINDOW_OPENGL`, creates no
desktop GL context, and derives both the SDL window size and OSG traits from
the native frame surface. Desktop GL identification, extension discovery, and
format-selection realize operations are skipped on PS3. OSG realize/current
begins a frame; one swap presents it and begins the next frame. The RSX texture
image-unit capability supplied to OpenMW is 16.

After successful native initialization, the complete game shell writes:

```text
OPENMW_PS3_NATIVE_FRAME_LIFECYCLE_READY schema=1 installed=1 owner=game_shell presentation=sdl_swap
```

to `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`.

## External-RSX SDL 2.31.0

The pinned PSL1GHT SDL source commit is
`ff728706388b4cfa0bd666e3a8897987e1400681`. The WP-480 overlay keeps its PS3
window metadata, event, joystick, and audio linkage surfaces, but removes the
hardware renderer and disables private RSX initialization, video
configuration, flip-mode changes, display-buffer ownership, and flip
submission/waits.

The resulting `libSDL2.a` is 2,234,882 bytes with SHA-256
`e429d3e6174c65fd6fc8c443167262e593dce9ecdd965b00d86cb47f9967dd09`.
Its only video-service imports are the read-only metadata calls
`videoGetState` and `videoGetResolution`. Its undefined-symbol table contains
none of the forbidden RSX/video owner calls. SDL input and audio behavior are
not claimed by this work package; their runtime gates remain separate.

## Exact packaged RPCS3 proof

The `wp480-v0.60-frame-lifecycle` EBOOT is 216,592 bytes with SHA-256
`6eb5310a021391692e031411f43d5478ba094639bb1a5d05bef0ca836b607e0f`.
RPCS3 `0.0.42-19745-2dc6cf01` completes probe schema 11 with zero guest
failures. Its lifecycle/UI result is:

```text
OPENMW_PS3_NATIVE_UI_RESULT passed=1 binding=1 lifecycle=1 frame_begin=1 duplicate_begin=1 presented=1 inactive_present_rejected=1 one_flip=1 geometry=1 texture=1 invalid_rejected=1 valid_draw=1 scissor=1 image=1 size=1280x720 clear=0x102040ff center=0x1030d0f0 outside=0x102040ff geometry_uploads=1 texture_uploads=1 ui_draws=1 rejected=1
```

This proves the installed binding, one actual frame begin, one idempotent
duplicate begin, one presented flip, rejection of a second inactive present,
and GPU readback of the native UI packet. It also preserves all earlier RSX
probe stages.

Evidence is in `reports/runtime/wp480-frame-lifecycle-rpcs3-v1`:

| File | SHA-256 |
|---|---|
| `result.txt` | `d0c4832b6b287efb25f968cbdb0e3bfb6a49c4b1bde89042059e9aec51cad6a5` |
| `TTY.log` | `f35aa00e5e45f03060172c535a8259be9b21b045304c03b151b125bcd1613d27` |
| `RPCS3.log` | `872c2fd717e5575429ea4a7af5bb9cb9f746a0bda05e49255aa04639d197a6a5` |

The reusable RSX runtime archive is 795,930 bytes with SHA-256
`26b3542ad539ba3e9d9ce15113bdae9e4bf965a23b9249efd8763a6b32573323`.
A clean 56-step rebuild reproduced that exact hash; relinking reproduced the
2,030,600-byte probe ELF hash
`7d8f96dc93bfd5af4656777b89686ff05c72b1325f88a93c99834ff3c7450bef`.

## Complete OpenMW link and Cell TOC policy

The full OpenMW debug executable is ELF64, PowerPC64, big-endian, with entry
point `0x10000000`. It is 1,078,909,744 bytes with SHA-256
`feddd6f2c2e25bc2591a331ec8f27797d14708b5252d36b5eaefe0308a9b0af9`.
It contains the lifecycle begin/present methods, PSL1GHT SDL video driver, and
WP-480 marker. Its 369-member `openmw-lib` is 2,119,608,658 bytes with SHA-256
`dacc0e65c0fec0e2bef4652d2e32f09ddd4c3ce32f08218a4cefea4eb3c26a62`.

The added SDL platform surface exposed two finite Cell link constraints:

- pinned Recast/Detour is now rebuilt with `-mminimal-toc`; and
- the game shell uses GNU ld `--no-toc-sort`, retaining automatic multi-TOC
  handling while preventing default sorting from moving prebuilt `libstdc++`
  descriptors outside signed 16-bit reach.

These policies are encoded in the Recast builder, OpenMW overlay, and WP-480
probe checks. They replace the one-off commands that diagnosed the overflows.

## Rolling v0.61 game-shell update

The `wp480-v0.61-native-frame-game-shell` payload contains exactly
`PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| stripped/sprxlinked ELF | 61,087,912 | `30d7144dc6ca690f2f9741c67f73d2e43033444b10209b8717e5b70b0b3f5e05` |
| `PARAM.SFO` | 1,040 | `ec989ed5fe088229d8943c535b20efc2a686801ba55b5266d8f1ed90a36d4515` |
| `EBOOT.BIN` | 19,949,808 | `bb2d6772d7371a2487c1a449177f92fd8278594e3e3a7cca302bd785bbb00117` |
| raw update package | 19,951,408 | `4924db8ece683b632492897809b0195e091684ddbb9c07dca2a0508646a5fe2e` |
| finalized update package | 19,951,408 | `2822ced562192523a3d6c28a04bd7ebfab7f6109d5b295dbdc97b1b42ba3c141` |

## RPCS3 complete-shell boundary

After a cold PPU cache pass, an exact 60-second run of the v0.61 EBOOT reads
its OPD at 2.785 seconds, enters module initialization, reaches
`cellProcessElf` at 24.398 seconds, and reaches the repeatable
`_sysProcessElf` HLE TODO at 24.454 seconds. It emits zero fatal lines, does not
produce the native-frame marker, and preserves RPCS3 configuration SHA-256
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`.

This is classified as an RPCS3 loader limitation before OpenMW `main`, not a
physical-console failure and not evidence of a live OpenMW frame. Classified
evidence is in
`reports/runtime/wp480-native-frame-game-shell-rpcs3-robust-classified-final`:

| File | SHA-256 |
|---|---|
| `result.json` | `956ce859c206b258c84d2e6703fd8b8f3aee657ff8fe8755584ac7cf75917208` |
| `result.txt` | `2b39aadb15dcc15e2e24a73d0491e52b5974e18f1d54014d0671750531d0b470` |
| `TTY.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `RPCS3.log` | `c9e89da50c7a4de8c835d1563a17720d76fe7b6f306397cba5dd74f82e6db54f` |

## Claim boundary and next gate

WP-480 proves explicit native frame ownership and presentation in the
standalone UI packet path, plus a complete OpenMW link/package using the same
runtime. It does not prove OpenMW `main`, a live game-shell frame, general OSG
world-draw/resource lowering, game-data loading, SDL input/audio behavior,
gameplay, final memory fit, target frame rates, frame-packed gameplay, Move
tracking, CECHA/B offload, or physical-console execution.

The next renderer gate is bounded OSG world vertex/index/texture lowering into
the existing native packet backend. Hardware is not required for that work.
If a console entry check is later useful, delete
`/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`, launch the exact v0.61
package, wait 60 seconds, and preserve whether the marker was recreated plus
the observed screen state.
