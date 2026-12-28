# ADR-0248: Reject interior preloader retirement as the office memory fix

## Context

WP-1072 tested whether the exterior terrain preloader retained a large rendered
node graph after the canonical route unloaded Seyda Neen.  It waited for every
preloader producer, released its cell entries, independent terrain views, and
position storage, and measured allocator-used and system-available memory
before any other transition cache was cleared.

The Cell image grew by 2,080 bytes relative to WP-1068.  It preserved the full
native resource-cache limits, all content, and the normal controller route.

## Decision

Reject preloader retirement as an active memory optimization and restore the
WP-1068 source before the next experiment.  The hypothesis was false at the
required scale: one terrain view and its position records were present, but
retiring every preloader owner reduced allocator-used memory by only 1,488
bytes in both cold and warm runs.

The warm run remained nonfatal and averaged 42.132 FPS, but began the office
transition with 3,448,832 bytes available, 262,144 below WP-1068.  It produced
four `std::bad_alloc` lines and three ENOMEM lines without entering the office.
The cold transcript localized ordinary failures to `CharGenClassNPC` and
`CharGenDagger` compilation plus a later audio load.

The next experiment precompiles the normal `CharGen*` scripts while the initial
ship transition still has approximately 34 MiB available.  This preserves
script semantics while moving compiler peak allocation away from the exhausted
office boundary.

## Consequences

An obsolete owner is not assumed to be a material leak merely because its type
can retain a graph; direct measurement controls the decision.  The exact
WP-1072 implementation, image, and transcripts remain negative evidence.

No hardware package is created and no physical test is requested.  RPCS3 is
implementation evidence only.  Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.
