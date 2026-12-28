# ADR-0247: Reject paged native-cache storage after the warm abort

## Context

WP-1070 showed that lazy cache storage could recover heap in one cold RPCS3
run, but `std::deque` produced unstable warm allocator behavior.  WP-1071
therefore used deterministic 128-entry `unique_ptr` pages.  It retained the
4,096 geometry and 2,048 texture maxima, reduced the host sink object to 90,200
bytes, kept all world content enabled, and grew the Cell image by only 1,624
bytes relative to WP-1068.

The compiler-cold route preserved 43.064 FPS but began the office transition
393,216 bytes below WP-1068.  It recorded 16 `std::bad_alloc` lines, three
ENOMEM lines, and two fatal lines.

## Decision

Reject paged native-cache storage as an active change and restore WP-1068's
embedded arrays.  The warm run did meet its narrow heap target: it began the
office transition with 3,973,120 bytes available, 262,144 more than WP-1068,
and allocator trimming returned another 262,144 bytes.  That gain was not a
safe product improvement.  The run averaged only 36.760 FPS, then produced two
`std::bad_alloc` lines, three ENOMEM lines, and two fatal lines without entering
the Census Office.

The next experiment targets a different live owner.  The exterior terrain
preloader keeps an independent `Terrain::View` after its synchronous preload;
that view can retain rendering nodes even after the normal terrain-view cache
is cleared.  Retire and measure those preloader objects before destination
interior assets are loaded.

## Consequences

Meeting a 256 KiB heap delta does not override runtime-safety or performance
regressions.  The exact paged implementation remains as a rejected overlay and
the WP-1071 binaries and RPCS3 transcripts remain negative evidence.

No hardware package is created and no physical test is requested.  RPCS3 is
implementation evidence only.  Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.
