# WP-475 native RSX command-sink certificate

Status: native viewport, scissor, clear, and synchronization commands pass an
exact packaged RPCS3 readback probe; the complete OpenMW game shell links and
packages with the same runtime archive; first OpenMW entry/frame remains open

## Native command boundary

`LegacyGlRsxCommandSink` is a bounded adapter between OpenMW/OSG's retained
legacy OpenGL entrypoints and `RsxRenderDevice`. It currently forwards:

- viewport and scissor state, converting OpenGL bottom-left coordinates to RSX
  top-left coordinates;
- color, depth, and stencil clears, packed as A8R8G8B8 and Z24S8;
- `glFlush` as an RSX command-buffer flush; and
- `glFinish` as an RSX idle wait.

Both synchronization calls deliberately submit no flip. Presentation remains
owned by a separate explicit policy, which avoids hidden double-presentation
when frame-packed stereo is activated. Invalid rectangles, clear masks, and
device states fail closed. Draws, texture upload/copy, and readback operations
that have not been lowered still fail with `GL_INVALID_OPERATION` at the
compatibility boundary.

The adapter and native renderer compile into one reusable PPU archive. The
archive is 788,098 bytes with SHA-256
`23b8404272dea225ffe889d25d242904c6a302e0c247dbeb710f3bb024307f6b`.
The PPU archiver and index use deterministic mode so member timestamps cannot
change the rolling input. A forced member rebuild reproduced this hash; the
standalone probe and complete OpenMW game shell then reproduced their exact
ELF hashes while linking the refreshed archive.

## Exact RPCS3 readback proof

The refreshed `wp475-v0.58-native-rsx-sink` EBOOT has SHA-256
`70bd533dfe1b262096c0436b06d70c436d67a44d93c0d6b5066fa31861b3c4e6`.
RPCS3 `0.0.42-19745-2dc6cf01` completes probe schema 10 with zero failures.
The sink-specific result is:

```text
OPENMW_PS3_LEGACY_GL_RSX_RESULT passed=1 installed=1 coordinates=1 packing=1 readback=1 invalid_rejected=1 no_flip=1 gl_error=0x0000 forwarded=10 boundary_rejected=0 viewport=11,338,640,360 scissor=100,480,200,160 clear=0xff4080c0 depth_stencil=0x4000005a mask=0x000000f3 background=0xff102030 expected_background=0xff102030 scissor_pixel=0xff4080c0 expected_scissor=0xff4080c0 flushes=2 finishes=1 sink_rejected=2
```

The first clear produces `0xff102030` outside the scissor. A second scissored
clear produces `0xff4080c0` inside it. GPU-to-CPU readback matches both expected
pixels. The viewport becomes `(11,338,640,360)` and the scissor becomes
`(100,480,200,160)`, proving the 720-line vertical conversion. Two deliberately
invalid direct sink commands are rejected, while the compatibility boundary
rejects none of the ten supported forwarded commands. Render index and pending
flip state do not change.

The evidence is in `reports/runtime/wp475-native-rsx-sink-rpcs3-final`:

| File | SHA-256 |
|---|---|
| `result.txt` | `4b29dbbd894293a58d62e77b7e96ac4d1a41c03b08389d25113511d27d6fe055` |
| `TTY.log` | `9a3b7ee70e24fecaa030543eac17348b11ac145727ee69535ab62126879eab74` |
| `RPCS3.log` | `ad3052997b035b160b22f64f505dd4e03d4bf3e6683fa5a74609e60780609922` |

The same run also preserves all existing RSX probe regressions: shader pack,
frontend comparison, clear/triangle, textures and fixed state, native world,
native UI, three shadow cascades, render targets/eye surfaces, and segmented
upload epochs.

## Complete OpenMW game shell

`GameShellBootstrap` initializes the native RSX device and installs the command
sink before OpenMW logging, configuration, or OSG setup. Only after both steps
succeed does it emit:

```text
OPENMW_PS3_NATIVE_RSX_SINK_READY schema=1 installed=1 presentation=separate
```

The same proof is written to
`/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`. Shutdown uninstalls the sink
before releasing the device.

Linking the runtime exposed a narrow-TOC relocation in OSG `Quat.cpp`. All
selected PPU OSG libraries and eight plugins are now built with
`-mminimal-toc`; the complete certified OSG workflow passes 16 component tests,
links/packages the plugin probe, and the full OpenMW target then links without
TOC overflow.

The final debug OpenMW executable is ELF64, PowerPC64, big-endian, with entry
point `0x10000000`. It is 1,079,579,200 bytes with SHA-256
`f4e367ad98c33322c7f843e418bc78bb75b10ab048c66dfd74e29fad16fcd05b`.
Its symbol table contains `GameShell::begin/end`, `RsxRenderDevice::initialize`,
all five sink operations, and `glClear`; its string table contains both WP475
marker strings.

## Rolling game-shell baseline

The `wp475-v0.59-native-rsx-game-shell` payload contains exactly `PARAM.SFO`
and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| stripped/sprxlinked ELF | 61,153,544 | `ada3ddaa050a25dab4e5029a222bdfca5678e07db66309d852714fa4b771d842` |
| `PARAM.SFO` | 1,040 | `ec989ed5fe088229d8943c535b20efc2a686801ba55b5266d8f1ed90a36d4515` |
| `EBOOT.BIN` | 19,974,368 | `fc406a046e8f0f5c3cb5769acb93c958ed0e0c8deab7f8f7e98a9ab7e3022b3d` |
| raw update package | 19,975,984 | `6ab96f39200acdfb7e23aaff61a75d719eb8b27a8ad1beb8bb95355371fec749` |
| finalized update package | 19,975,984 | `f449dd71e83292aca2219302492bc772e5fa018d2cf663b16660fef9db7c91fb` |

RPCS3 accepts this exact SELF, reads its OPD, and enters PPU module
initialization. After the bounded cold-cache compilation pass, an exact
120-second run of the final repacked EBOOT reaches `cellProcessElf` and then the
repeatable `_sysProcessElf` HLE TODO at 29.982 seconds. It emits zero fatal
lines, makes no OpenMW `main` marker, and preserves the RPCS3 configuration SHA-256
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`.

This is classified as an RPCS3 loader limitation before OpenMW `main`, not a
physical-console failure and not evidence of a live OpenMW frame. Exact evidence
is in `reports/runtime/wp475-native-rsx-game-shell-rpcs3-repacked-final`:

| File | SHA-256 |
|---|---|
| `result.json` | `f883269a9fd130238dc1fcf7e4239c1c71876750b48c23f5bcdc637acd999086` |
| `TTY.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `RPCS3.log` | `8b6e894ec7b04ddb6004682144cbec5e77e325efc2edef5e3b7875d152d8fd48` |

## Claim boundary and next gate

WP-475 proves native viewport/scissor/clear/synchronization translation and a
complete game-shell link using the same RSX runtime. It does not prove OSG draw
translation, vertex/index/texture lowering, an explicitly presented OpenMW or
MyGUI frame, game-data loading, gameplay, final memory fit, target frame rates,
stereo, Move tracking, CECHA/B offload, or physical-console execution.

The next renderer gate is a bounded OSG draw/resource path followed by the
first explicit OpenMW frame presentation. Hardware is not required for that
implementation work. When a console check becomes useful, delete
`/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`, launch the exact v0.59 package,
wait 60 seconds, and preserve whether the marker was recreated plus the screen
state.
