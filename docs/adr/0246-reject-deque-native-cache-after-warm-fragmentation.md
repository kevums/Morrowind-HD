# ADR-0246: Reject deque native-cache storage after warm fragmentation

## Context

WP-1070 replaced the native resource sink's full-capacity embedded arrays with
lazy `std::deque` storage.  It preserved the 4,096 geometry and 2,048 texture
maxima, kept world content enabled, and contained allocation failure at the
cache boundary.  The Cell image grew by only 9,536 bytes relative to WP-1068.

The cold RPCS3 route began the Census Office transition with 4,104,192 bytes
available, 393,216 more than WP-1068.  That run compiled PPU code, however, and
still recorded six `std::bad_alloc` lines, four ENOMEM lines, and two fatal
lines.

## Decision

Reject `std::deque` as the native-cache storage strategy.  Its allocator
behavior is not stable enough for this memory boundary.  The accepted warm
route retained 124 geometry and 59 texture residents and preserved 43.422 FPS,
but began the office transition with only 3,055,616 bytes available.  That is
655,360 bytes below WP-1068, followed by two `std::bad_alloc` lines, three
ENOMEM lines, and two fatal lines.

Replace deque storage with deterministic, fixed-size 128-entry pages allocated
only as residents populate them.  Keep the public capacity maxima unchanged and
release all pages when the native cache is cleared.

## Consequences

Cold-run heap improvement alone is not sufficient evidence for a retained
allocator change.  WP-1071 must pass both cold and warm RPCS3 routes without
allocation or fatal errors before the paged design can be retained.

No hardware package is created and no physical test is requested.  These are
RPCS3 implementation results only.  The office, exterior-world, ordinary
single-player, physical-PS3, and TES3MP gates remain open.
