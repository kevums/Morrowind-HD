# ADR 0020: Epoch-owned world fragment constants

- Status: accepted for the native PS3 world path
- Date: 2026-08-14
- Work package: WP-130K

## Context

WP-130J's three color-encoded shadow passes and WP-130I's 280-draw Census
replay each worked in isolation. Running them in one process made the live
world almost entirely black. The RSX geometry, textures, draws, frame state,
material constants, and vertex-program reflection all remained valid. Directly
forcing a white fragment fog constant produced a white scene, proving that the
draw stream and fragment stage were active.

PSL1GHT represents fragment constants as inline words in fragment microcode.
Updating one RSX-local program while an earlier draw can still consume it is a
race. RPCS3 also did not deliver the otherwise correctly decoded vertex-stage
global ambient reliably after the shadow-to-world transition. The result was a
valid scene with near-zero effective lighting.

## Decision

Own eight immutable `world_lit` fragment-program copies in each of the three
existing retirement epochs. A frame selects only its current, fully retired
epoch. It prepares a copy once for each bounded `(alphaTest, alphaRef)` state,
patches every fragment constant directly into the inactive RSX-local copy,
executes a PowerPC `sync`, and then binds that copy. More than eight fragment
variants in one frame fail closed.

Do not reclaim an epoch merely because it contains no resource allocation.
The epoch fence also protects fragment microcode. If a three-frame wrap reaches
an incomplete epoch, force retirement progress before reusing its copies.

Add a PS3-only `ambientFloor` fragment constant. `world_lit` computes
`max(vertexLighting, ambientFloor)` and receives the captured frame's global
ambient through the direct fragment patch route. Real point and directional
lighting remains effective wherever it is brighter. The fixed NIF probe uses
the same constant so both native consumers retain one shader ABI.

## Consequences

The live Census replay now renders after the three native shadow producer
passes in three consecutive RPCS3 executions. Every execution accepted all
280 packets, rejected none, and produced 2,304/2,304 non-clear samples. The two
warm-cache executions matched exactly; the first execution after relinking had
a different image hash while its complete visible-coverage gate still passed.
Exact cold/warm pixel identity is therefore not claimed.

The fragment-copy pool consumes 62,592 bytes with the current 2,608-byte
program (`3 * 8 * 2608`). It removes per-draw inline mutation and bounds all
storage. Captured Census packets use one variant because all have alpha testing
disabled, but the eight-entry policy retains bounded support for future finite
alpha states.

The ambient floor is a compatibility fallback, not a claim of exact OpenMW
material lighting. It can overstate ambient contribution for materials whose
ambient factor is below the frame ambient, because material ambient and vertex
tint are still produced in the vertex stage. The current capture overwhelmingly
uses unit material ambient. This fallback must remain documented and scalable
shader work should not silently extend it to arbitrary desktop permutations.

The older RPCS3 native-depth-as-texture stress probe remains warm-cache flaky
after the active live-world gate. Production shadows do not use that path;
ADR 0019 selected color-encoded depth. One final binary execution passed the
entire regression chain, while two later warm executions passed the shadow and
live gates before failing only that legacy depth sample. This is emulator
evidence, not physical-console timing evidence.

## Revisit trigger

Revisit the ambient floor after physical PS3 testing or a smaller reproducer
establishes reliable vertex ambient delivery. Replace it with an exact bounded
material-aware fragment input when outdoor captures show a visible mismatch.
Revisit the eight-variant ceiling only when captured gameplay contains more
finite alpha states. Outdoor caster traversal, real cascade matrices, sampled
non-neutral shadow contents, frame-packed stereo, and performance remain later
gates.
