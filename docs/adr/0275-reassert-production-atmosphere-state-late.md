# ADR 0275: Reassert production atmosphere state late

## Decision

Accept the WP1111 RSX ordering repair for the native atmosphere pass in RPCS3.
Pass 0 remains lowered to a two-sided opaque packet. After its texture is bound
and immediately before its ordinary draw, reload the sky fragment program and
reassert culling disabled, alpha test disabled, blending disabled, depth test
enabled, LEQUAL comparison, and depth writes disabled.

Keep the established cloud pass-2 late path and all non-sky packet paths
unchanged. Do not claim broad-world completion, foliage, clean session exit, or
physical-PS3 validation from this result.

## Evidence

Two RPCS3 runs record exactly one packet-lowering marker and one late-reassert
marker. Both complete the scoped WP1111 panorama gate with no fatal or
allocation failures. The accepted warm-cache panorama contains 48,223 exact
sky-blue pixels, only 49 black pixels, and preserves the Census office, dock,
terrain, NPC, and crosshair. The cold run independently contains 50,586 exact
sky-blue pixels and only 38 black pixels.

Both wrappers timed out with the game session still active rather than
observing a clean session finish. That is retained as a separate open runtime
gate. The panorama also retains 3,618 off-white pixels in a visible opening on
the right, so the next renderer/content question is the residual blank region
and broader world coverage—not whether atmosphere pass 0 can produce output.

RPCS3 is implementation evidence only. No WP1111 hardware package is created
or requested. Physical single-player start-to-visible-world remains open, and
TES3MP-specific work remains deprioritized.
