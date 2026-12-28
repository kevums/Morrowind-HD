# WP1190 PlayStation controller-glyph checkpoint

WP1190 changes the PS3 build's controller presentation from the unknown-device
fallback to OpenMW's PlayStation presentation. SDL action IDs and gameplay
bindings are unchanged: A/B/X/Y actions now display Cross/Circle/Square/
Triangle, the D-pad uses the PSX asset, and shoulder/trigger prompts use
L1/R1/L2/R2. The gamepad-first input route remains enabled.

The accepted RPCS3 run is
`reports/runtime/wp1190-ps3-controller-glyphs-rpcs3-0011`, using EBOOT SHA-256
`75ffef12b8f0194bc24c0f856304b595b7197166bea51af2287456e48c4e149d`.
The controller overlay emitted the exact WP1190 PlayStation marker after
OpenMW entered guest execution. Morrowind.esm loaded, renderer handoff and the
engine loop were observed, and the run recorded no fatal lines. RPCS3's static
PPU interpreter is the default for this cold-cache UI check because the full
LLVM image needs multiple long cache-fill passes before guest execution.

The hardware update is version 02.04 for the existing `OMWP00010`
installation. It retains the accepted WP1188 water and distant-object baseline,
contains all stock OpenMW PlayStation glyph textures, and has controller menus
enabled. It includes no Bethesda ESM/BSA data and no saves; the existing owner
content and save files remain in place. Physical-PS3 UI confirmation remains
pending.
