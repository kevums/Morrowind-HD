# ADR 0022: Exact live shadow-cascade handoff

- Status: accepted for the native PS3 world replay probe
- Date: 2026-08-14
- Work package: WP-130M

## Context

WP-130L retained only one perspective OpenMW cull callback. Its world packets
carried three shadow matrices and sampler bindings, but the native probe filled
those borrowed surfaces with neutral white. It therefore proved the consumer
shape without proving an outdoor shadow producer.

A bounded callback census of the same Seyda Neen startup observed two adjacent
orthographic traversals of 859 accepted packets and 68,512 triangles each.
OpenMW clamps the active shadow maps per light to two in this configuration.
The two traversals have byte-identical geometry, textures, and packet state
except for projection element 10 and model-view element 11. The second pass
uses one constant projection value and adds the same float32 value to every
packet's model-view element 11.

## Decision

Keep schema 1 and capture each orthographic callback as a complete, separately
validated native-world fixture. Convert its accepted caster packets to the
finite `ShadowAlpha` program during capture: zero lights and shadow textures,
alpha test enabled, and alpha reference 0.5.

Reduce the two cache-only fixtures to one embedded base plus a build-time
finite transform only when the analyzer proves all resources byte-identical,
all other packet bytes identical, both changed values finite, and float32
reconstruction exact. CMake verifies that the selected base fixture SHA-256
matches the analyzer manifest before embedding it.

Replay the base twice through one native resource set. The first pass uploads
337 geometry and 93 texture resources; the second reuses the same handles and
applies projection[10] = `1.1022076250810642e-05` and modelView[11] +=
`30.48046875`. Render the passes into shadow slots zero and one and leave the
unused third finite slot neutral. Register all three color-encoded surfaces,
then replay the captured 232-packet perspective world pass with shadow sampling
enabled.

Long caster bins reserve command-buffer headroom through PSL1GHT's native
context callback. Bind immutable shadow microcode once per cascade rather than
once per packet. Until an asynchronous producer ring is proven, fence every 64
accepted shadow draws so the PPU cannot lap the 1 MiB RSX FIFO.

## Consequences

Pinned RPCS3 accepts 1,718 live caster draws and 232 perspective draws with zero
rejects. Both producer maps contain 19,275 non-white pixels, have distinct
hashes, and are resolved as frame textures by the perspective consumer. All
515 geometry uploads and 154 texture uploads are reclaimed after the frame.

The main world sample and image hashes are identical across three executions.
RPCS3's first-map hash differs between the first and warm executions while its
coverage, second-map hash, main sample hash, and main image hash remain stable.
This is recorded as emulator variability, not hidden behind a deterministic
shadow-map claim. The first execution completes the full probe; the next two
pass the active live-world gate and later fail the existing warm-cache render-
target stress test.

The 26 synchronous submission stalls are correctness scaffolding and preclude
a performance claim. The retained camera remains close to a wooden wall, so it
does not establish scenic coverage, distant terrain, shadow quality, or a
specific frame rate. The locally packaged probe embeds cache-only derived game
data and is not a redistributable build.

## Revisit trigger

Replace the synchronous producer fences with a measured asynchronous command
ring before evaluating 720p/60. Validate the same color-encoded handoff under
frame-packed stereo after the stereo presentation path exists. Physical-console
validation, visible shadow-quality evaluation, the third finite cascade, and
distant-terrain scalability remain later gates.
