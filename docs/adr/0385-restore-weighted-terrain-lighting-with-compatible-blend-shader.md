# ADR 0385: Restore weighted terrain lighting with a compatible blend shader

Status: scoped RPCS3 correction retained; full renderer promotion remains open.

The weighted first layer introduced in WP1301 exposes the terrain blend vertex
shader's dynamic lighting loop. The pinned compiler reproduces two BRA and one
ARL instruction in the control. WP1303 applies the established base-shader
lighting policy to blend layers: seven literal point primary-light calls,
directional specular, and optional optimized-away point-specular reflection.
It preserves blend UVs and vertex alpha. The fragment shader is unchanged.

All eight compiler checks pass and the full executable contains the exact
checked shader. The 228-step build, 15 restoration checks, 585 imports and PPU
backend check pass. Fourteen analyzer tests pass. The stage changes only EBOOT
relative to WP1301; 409 payloads verify before and after runtime. It uses X8,
the 4096 far plane, and no distant terrain or object paging.

The RPCS3 coast capture restores rocky and soil/grass textures on the previously
dark terrain. Ten weighted bases and 21 later layers remain submitted, alongside
water, sky and ordinary geometry. No extra draw passes or textures are added.
The run lasts 321.223 seconds without faults and passes all 34 general checks.

Keep the initial-frame failure visible: its six weighted bases, no later layers
and one lowering skip fail four strict checks. Later counts and the restored
capture do not erase that failure. Retain the scoped lighting fix while
investigating the skipped draw and preparing populated nearby verification.
Point-light specular follows the existing base policy's omission; do not claim
full desktop lighting parity. No stereo, physical FPS, all-object rendering or
full-product acceptance follows from this one coast image.

Evidence: reports/renderer/wp1303-terrain-blend-lighting.json.
