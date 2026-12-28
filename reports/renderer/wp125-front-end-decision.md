# WP-125 renderer-front-end decision

## Outcome

Select **direct render records**. Keep OpenMW/OSG content construction, update,
culling, and RenderBin ordering where practical, then emit PS3-oriented records
at the resolved render-leaf boundary. The bounded GL-shaped membrane remains a
differential oracle and is not the permanent runtime front end.

This selection is conditional on the WP-130 one-NIF/lit-interior image gate. In
particular, WP-125 measures record replay, not the future OSG-to-record extraction
cost.

## Evidence

Two new pinned OpenMW 0.51.0 captures supplied complete asset-free frames nearest
the locked WP-110 medians. Raw traces are cache-only.

| Measure | Lit interior | Dual-eye exterior |
|---|---:|---:|
| GL draw calls / submitted draws | 226 / 225 | 388 / 386 |
| Compatibility events | 4,231 | 7,957 |
| Direct records | 226 | 388 |
| Compatibility/direct input bytes | 135,392 / 10,848 | 254,624 / 18,624 |
| Input reduction | 12.48x | 13.67x |
| Shader-mapped submitted draws | 209 (92.89%) | 296 (76.68%) |
| Canonical command hash | `0xd3a7d73e1e9a68d1` | `0xdbf46a7677b0aca1` |

Both paths produce the exact expected command hash. Legal zero-count draws become
no-ops, while an unknown compatibility opcode and an invalid direct record fail
closed. The guest ABI uses 32-byte compatibility events and 48-byte records; the
record route still wins because it uses one item per draw instead of replaying
roughly 19-21 state events per draw.

The complete WP-110 corpus contains 118 unique GL calls plus eight WGL calls.
Even these two selected frames exercise 49 GL calls. That makes the compatibility
route increasingly resemble a general OpenGL implementation.

## PPU replay comparison

Pinned RPCS3 ran 128 iterations per route:

| Scene | Compatibility | Direct | Ratio |
|---|---:|---:|---:|
| Interior | 936.44 us/frame | 9.43 us/frame | 99.31x |
| Stereo exterior | 2,630.88 us/frame | 16.23 us/frame | 162.06x |

These are emulator-relative translated PPU measurements. They exclude
OSG-to-record extraction, RSX execution, and real-console performance, so they
must not be presented as PS3 frame times.

The fixed compatibility state object is 3,640 bytes versus one byte for the empty
direct adapter object. More usefully, route-specific PPU object code is 2,492
bytes for the membrane and 428 bytes for the direct adapter. The fixture itself
is common test data and is not part of that route comparison.

## Runtime and rolling baseline

The schema-7 probe passed the comparison and every WP-100/WP-105/WP-120 RSX
regression with zero guest failures. Two clean PPU builds produced ELF SHA-256
`13c803dc6e7a3e34b1c6249fba7104a164082eefae8730bfe79a13fb993c9347`.

The v0.8 rolling update still contains exactly `PARAM.SFO` and
`USRDIR/EBOOT.BIN`; its tested final package SHA-256 is
`6aab7c125608c7ffc52f49dfed105313438c17a398aa0158d5746978a7275e49`.

No physical-hardware request is justified at this checkpoint.

## WP-130 gate

WP-130 must implement the real OSG resolved-state/render-leaf extractor, include
its cost in the comparison, complete the selected scene's missing shader
permutations, and compare one NIF plus one lit interior against desktop reference
images. A failure there reopens this ADR rather than silently expanding the
adapter.
