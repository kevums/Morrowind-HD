# ADR 0259: Reject the skeleton attachment handle as the retained template owner

## Context

WP-1080 attributed about 3.18 MiB of the three required Census Office NPCs'
3.70 MiB body-part footprint to template lookup. WP-1082 recovered about 302
KiB by clearing the SceneManager cache after the third NPC was assembled, but
live attachment references retained the remainder. WP-1083 tested the narrowest
possible ownership hypothesis: omit the extra whole-template `TemplateRef` on a
PS3 skeleton attachment handle while preserving the `TemplateRef` installed on
every cloned node by `SceneManager::cloneNode`.

## Decision

Do not retain the PS3-only handle-reference omission as an optimization. Both
RPCS3 observations recorded 48 attachment handles, 48 cloned nodes, and zero
multi-node handles. `SceneUtil::attach` unwraps a one-child handle immediately,
so the handle and its whole-template reference already die before the function
returns. Removing that reference cannot shorten any live template lifetime.

The cold observation reclaimed 309,920 allocator bytes at the retained WP-1082
cache-clear boundary; the warm observation reclaimed 309,664. These values are
the same small cache benefit already established by WP-1082, not a new WP-1083
gain. Process-level available memory did not increase in either observation.
The warm route also fell below its inherited simulated-FPS threshold, and both
runs later recorded terminal allocation failures; neither is product evidence.

Preserve the upstream attachment semantics. The generic per-clone
`TemplateRef` remains safety-critical because `SceneUtil::CopyOp` shallow-copies
arrays and other non-node objects. Although `RigGeometryHolder` retains its own
source geometry and array references, an attached clone may include surrounding
nodes, state, callbacks, or non-rig drawables. Removing the generic reference
without an ownership proof would risk use-after-free.

The next bounded target is the separately measured base-animation source, which
accounts for about 3.64 MiB across the same three actors. Its keyframe template,
per-actor controller clones, supported-animation index, and blend rules must be
measured separately before changing lifetime or sharing policy.

## Consequences

WP-1082's early SceneManager cache clear remains the only retained optimization
from this sequence. WP-1083 closes a false lead and prevents further iterations
around a reference that has no live ownership effect.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. The Census Office, character creation, populated
exterior, native-menu load, ordinary single-player, physical-PS3 single-player,
and TES3MP start-to-visible-world gates remain open.
