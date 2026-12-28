# WP-465 native MyGUI-to-RSX bridge certificate

Status: the selected OpenMW 0.51.0 Cell component graph now links completely,
and the packaged native RSX UI packet backend passes in RPCS3

## Accepted engine surface

The accepted source is OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` with cumulative Cell overlays
through WP-465. The real MyGUI drawable no longer calls desktop OpenGL client
arrays on PSL1GHT. It sends MyGUI vertices, OSG textures, blend state,
viewport, scissor, and triangles through `OsgMyGuiBridge` to finite native
resource handles and the `UiTextured` RSX shader.

The bridge preserves the clip coordinates MyGUI already generates from its
render-target pixel scale, decodes MyGUI ABGR colours without depending on
host byte order, lowers OSG
images (including supported BC/DDS encodings) to native ARGB8, invalidates
modified arrays/images, and caps its resident caches at 64 geometry arrays and
128 textures. Unsupported geometry, texture state, blend modes, scissors, and
backend packets fail closed.

The Cell-only overlay also excludes the desktop fork/ptrace crash catcher,
supplies newlib C++ `cbrt`/`round` overloads backed by GCC builtins, and keeps
the gthread handle's pointer-plus-reuse comparison semantics while allowing
libstdc++ thread-ID formatting.

## Complete component archive

| Evidence | Result |
|---|---:|
| Configure/generate | pass |
| Component object files | 437 |
| Archive members | 437 |
| `libcomponents.a` produced | yes |
| Archive bytes | 730,057,848 |
| Archive SHA-256 | `295f273d3626331a52aad14fcd38abde9bb9823b5b15848355a6e45c6bcb62be` |
| Full OpenMW game-shell executable | not yet produced |

The archive includes the actual MyGUI renderer, `OsgMyGuiBridge`, and
`OsgResourceLowering` objects. It also includes the selected game and expansion
record readers, Lua UI/runtime components, terrain, NIF/OSG resources,
navigation, scripting, localization, VFS, and the previously accepted pinned
dependencies. The only emitted compiler warning is the pre-existing signed
character comparison in `components/debug/debugging.cpp`.

## RPCS3 native UI runtime

The exact rolling-baseline EBOOT ran in RPCS3
`0.0.42-19745-2dc6cf01` with the LLVM PPU and SPU recompilers. The runner
temporarily enabled Write Color Buffers for deterministic readback and restored
the original config exactly afterward.

```text
OPENMW_PS3_NATIVE_UI_RESULT passed=1 binding=1 geometry=1 texture=1 invalid_rejected=1 valid_draw=1 scissor=1 image=1 size=1280x720 clear=0x102040ff center=0x1030d0f0 outside=0x102040ff geometry_uploads=1 texture_uploads=1 ui_draws=1 rejected=1
OPENMW_PS3_RSX_PROBE_END failures=0
```

The ordinary native-world, shadow-cascade, render-target, and upload-epoch
gates also pass. Local runtime evidence is intentionally ignored under
`reports/runtime/wp465-native-ui-rpcs3-baseline`; its result, TTY, and RPCS3
log SHA-256 values are respectively
`fc98db625bc00d83e158ce0eecf1579ce101ae87e1c1350349d551eeefe9e936`,
`b8ddfc9cfe193c97fc35f1912e7f2c2f9b1305e8b33fa3233c8d37f72fd6846e`,
and `b07999ade7cd60a3776b9be5d8928cb54e5f709edcf40226977dbbe8b6a11611`.

An earlier launch of the unprocessed linker ELF failed before `main` while
resolving `sysSpinlockInitialize`. Packaging with `sprxlinker` fixed the
system-stub table; the runner now rejects RSX `.elf` inputs unless explicitly
overridden and refuses to reuse a non-empty evidence directory.

## Rolling update

The compact `wp465-v0.56-native-mygui-rsx-bridge` update contains exactly
`PARAM.SFO` and `USRDIR/EBOOT.BIN` in its install payload.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `PARAM.SFO` | 1,040 | `4d0c63190dc11d7452d542769bdb63cc23452edd6da94a405226451dbd6a8c5b` |
| `EBOOT.BIN` | 209,920 | `7e6906eec5f7407e7916e3fedb5d83de699811612e44adaf604d5fb73c894326` |
| raw update package | 211,568 | `022a4ceca6732cfb91729d32fb88d2b6a88f1847a7eb4c2c8b61a001dd5a517f` |
| finalized update package | 211,568 | `da129a9cee08b616b7ecf5be95565324609a9b36843709cbce9f0beba9520441` |

## Reproduction and boundary

Use `scripts/probe-openmw-components-wp465.sh` with the cumulative pinned
prefixes to reproduce the complete archive. Build and package the RSX probe
with `scripts/build-rsx-probe.sh` and `scripts/package-rsx-probe.sh`, then run
the packaged EBOOT with `scripts/run-probe-rpcs3.ps1 -ProbeKind rsx` into a new
evidence directory.

This certificate does not claim that a linked OpenMW game shell executed a
live MyGUI batch. It does not claim game-data loading, menu completeness,
gameplay, final memory footprint, 720p60, 1080p30, frame-packed 3D, Move/camera
tracking, CECHA/B offload, or physical-console timing. No hardware request is
needed for this emulator-answerable boundary. The next engine gate is the
first OpenMW game-shell link and a live UI frame through this bridge.
