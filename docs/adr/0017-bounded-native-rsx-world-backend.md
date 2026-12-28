# ADR 0017: Bounded native RSX world backend

- Status: accepted for the WP-130 live-world route
- Date: 2026-08-14
- Work package: WP-130H

## Context

WP-130G ended at a host recording backend. It proved that live OpenMW world
leaves can become finite `world_lit` packets with immutable diffuse resources
and three canonical shadow roles, but it did not allocate RSX memory, bind the
offline programs, or emit native draw commands.

The OSG lowering types were also declared inside OSG-facing headers. That made
the packet contract unnecessarily depend on desktop OSG headers and prevented
the PSL1GHT target from consuming it directly. Resource invalidation adds a
second constraint: an OSG object can change while an earlier RSX command still
references its previous allocation, so immediate `rsxFree` is unsafe.

## Decision

Move the OSG-independent resource and packet ABI to
`platform/ps3/renderer/NativeWorldBackend.hpp`; preserve the existing OSG API
with namespace aliases. Implement `RsxNativeWorldBackend` with:

- 512 geometry slots, 256 immutable-texture slots, and 8 frame-texture slots;
- independent 64 MiB geometry and texture allocation ceilings;
- generation-checked 32-bit handles that reject stale references;
- RSX-local vertex, 16-bit index, and linear A8R8G8B8 texture uploads;
- borrowed D24S8 shadow-target registration in three canonical cascade roles;
- strict reflection and binding of only the offline `world_lit` permutation;
- scene-global frame constants plus per-packet matrices, material, depth,
  culling, winding, sampler, vertex-array, and draw state; and
- a three-epoch, label-fenced retirement queue on labels 244-246. A release
  invalidates its handle immediately, but its memory remains charged to the
  hard allocation ceiling until RSX completes the associated epoch. A full
  queue or budget-pressure recovery may use an explicit finish; the ordinary
  validated path does not.

Frame textures borrow producer-owned memory and are cleared at frame end. They
do not enter immutable residency accounting. Unknown programs, incomplete
shadow sets, invalid ranges, out-of-range indices, and stale handles fail
closed before a draw command.

The rolling update continues to use `scripts/package-rsx-probe.sh`. Its
mandatory strip, `sprxlinker`, and NPDRM SELF sequence is part of the executable
contract; a raw linked ELF is not a runnable PS3 artifact.

## Consequences

The pinned RPCS3 probe now executes a native indexed `world_lit` draw at
1280x720, resolves three frame-texture handles, rejects an unknown program and
released handles, and verifies a non-clear center pixel. Both allocations stay
physically charged after logical release, then fall to zero after the RSX
retirement fence completes. The probe observes two queued retirements, two
fences, two reclaims, and zero forced stalls.

This is a synthetic backend validation, not yet a replay of all 721 live Census
Office packets. All three canonical roles intentionally borrow the same probe
depth surface, so this result does not establish distinct outdoor cascades,
shadow correctness, frame-packed stereo, performance, or physical-console
behavior.

## Revisit trigger

Connect `OsgNativeResourceSink` and the live world bin to this backend, render a
complete captured scene, then register three distinct outdoor shadow targets
and verify comparison direction and bias. Revisit slot and byte ceilings only
with measured PS3 memory and frame-time evidence.
