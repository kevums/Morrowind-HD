# WP-485 native OpenMW world-bridge certificate

Status: the production OpenMW scene root is wired to the bounded native RSX
world path; the exact packaged probe passes; the complete shell links and
packages; RPCS3 still stops before `main` at its large-SELF loader boundary

## Production scene-root bridge

`RenderingManager` now installs `OsgNativeWorldBridge` on OpenMW's named
`Scene Root` and treats installation failure as a startup error. The bridge
routes the root through the named native world render bin, owns one finite
shader-permutation cache, and owns one native resource sink bounded to 64 MiB
of geometry and 64 MiB of textures. It releases those resources and removes
the render-bin prototype during rendering-manager destruction.

The PS3 OSG build has no fixed-function GL surface, so its default shader path
would rewrite legacy vertex attributes and matrix built-ins before hashing.
The bridge selects the captured-compatibility source mode for finite lookup,
matching the WP-110 OpenMW corpus without mutating dormant desktop-GL dispatch
state.

`RsxRenderDevice` installs a generation-counted native world backend binding
alongside the existing UI and frame-lifecycle bindings. Before lowering each
world draw, the resource sink transfers the extracted OSG frame state to the
RSX backend. A state change is accepted only before the frame's constants or
fragment variants have been used; later changes fail closed.

Production shadow texture resolution is deliberately disabled at this bridge.
OSG shadow bindings are recorded as bypasses and submitted world packets sample
zero cascades until the live cascade producer receives an explicit handoff.
The separate three-cascade RSX probe remains passing.

## Host and exact PPU proof

The pinned OSG 3.6.5 host test passes bridge installation, scene-root routing,
shutdown, extracted frame-state delivery, and an unshadowed native world draw.

The clean PPU runtime build produces a deterministic 797,918-byte archive with
SHA-256
`2c5d892feafe800803094d08ffe5d416a441544459c10b6d3e65b1400dcbc12b`.
Its exact v0.62 EBOOT is 217,024 bytes with SHA-256
`5fb23cce292f73534dab4526e59af93ba253c9799741664b0b6615462afce18a`.

RPCS3 `0.0.42-19745-2dc6cf01` completes probe schema 11 with zero guest
failures. The relevant result is:

```text
OPENMW_PS3_NATIVE_WORLD_RESULT passed=1 initialized=1 geometry=1 texture=1 frame_textures=1 frame_state=1 late_state_rejected=1 valid_draw=1 invalid_rejected=1 stale_rejected=1 image=1 width=1280 height=720 clear=0x102040ff center=0x1020e040
```

The same run also passes the native UI lifecycle/readback and all three shadow
cascade targets. Evidence is in
`reports/runtime/wp485-native-world-bridge-rpcs3-v2`.

## Reproducible Cell TOC policy

The original apparent 2.1 GB archive failure was a final-link TOC overflow, not
a corrupt archive. The 369-member `openmw-lib` is structurally valid and now
links with the production bridge.

Pinned MyGUI 3.4.3, Lua 5.4.8, and ICU 70.1 were rebuilt from their existing
recipes with `-mminimal-toc`. Their host semantic hashes remain, respectively,
`56b0ab04be70abf5`, `6402ff7415297f97`, and `1683019bc849d934`.
The complete link retains `--no-toc-sort` and automatic multi-TOC handling.

The final debug executable is 1,080,395,520 bytes with SHA-256
`3cf4f76cde3eb549dd50ab475421113398191841ea9671da104e43692e6d5cb1`.
Its 369-member `openmw-lib` is 2,119,612,426 bytes with SHA-256
`343dfe04ed4ec3889e3ebb58689ca3fe654de9b2b76534b6483302148124ed49`.

## Rolling v0.62 and v0.63 updates

Both payloads contain exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| v0.62 probe EBOOT | 217,024 | `5fb23cce292f73534dab4526e59af93ba253c9799741664b0b6615462afce18a` |
| v0.62 finalized package | 218,672 | `bcd103ddddc1cfb97f4a82a40639904467cf8a85b5079342d7b790503caec078` |
| v0.63 stripped/sprxlinked ELF | 61,218,984 | `6607372fea7b4565fd4418d6ee646679bf9ed3b68c56b6720b2864975926be90` |
| v0.63 game-shell EBOOT | 19,989,376 | `c70916349129af8eccbd87b96dfc1543b20103f46efe427bf7760a04fa863113` |
| v0.63 finalized package | 19,991,024 | `3798f296c00978e51785ddeaa03778492ef636032d01c2442ea57358a6652b08` |

## RPCS3 complete-shell boundary

After the 1,201.083-second cold PPU-cache pass, the exact v0.63 SELF reads its
OPD at 2.588 seconds, enters module initialization, reaches `cellProcessElf` at
21.995 seconds, and reaches the repeatable `_sysProcessElf` HLE TODO at 22.046
seconds. The 60-second run emits zero fatal lines, does not create the
native-frame marker, and preserves RPCS3 configuration SHA-256
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`.

This is an emulator loader limitation before OpenMW `main`, not a
physical-console failure and not evidence of a live OpenMW frame. Evidence is
in `reports/runtime/wp485-native-world-game-shell-rpcs3-corpus-final`.

## Remaining boundary

WP-485 proves production bridge wiring and the native draw/state contract, not
a live draw from the complete OpenMW shell. The next renderer gate is the live
OpenMW cascade/scene traversal handoff. Game-data loading, a presented gameplay
frame, performance targets, stereo integration, Move gameplay, and physical
console execution remain open.
