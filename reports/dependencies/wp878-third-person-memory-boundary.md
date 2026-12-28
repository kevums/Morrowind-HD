# WP-875–WP-878 third-person memory boundary

The deliberate first-to-third-person camera path is now reproducible and
strictly gated, but it is not yet certified. A stage-only Lua trigger waits five
unpaused gameplay seconds and calls the same
`camera.setMode(MODE.ThirdPerson)` handoff used by a short manual POV press.
Every candidate still passes the three-master native-world and framebuffer
readback gates; each then raises one caught `std::bad_alloc` during the outer
player animation rebuild.

## What the tighter gate fixed

The generic runner considered the guest healthy because OpenMW catches the
frame exception and the process remains alive. WP-875 additionally requires the
third-person begin, animation-ready, tracking-node-ready, NPC rebuild, and
complete markers in order, with zero bad-allocation markers. It counts guest
failure lines from `TTY.log` only so RPCS3's mirrored copy does not double the
number.

## Candidate progression

- v1.54 reproduced the camera failure after normal bounded music opened.
- v1.55 limited OpenMW's cleaned base-skeleton template cache to one PS3 entry
  and added exact camera/NPC/memory telemetry. About 1,024,000 guest bytes were
  available before the switch; the outer rebuild still failed.
- v1.56 detached the obsolete first-person root and released its node/controller
  references before replacement allocations while preserving the state set.
  The failure remained after `old_root_released` and `old_parts_releasing`.
- A stage-only `stopMusic()` experiment was rejected: playlist logic reopened a
  new track immediately on every frame, producing churn without removing the
  failure.
- v1.57 also cleared the complete ResourceSystem cache after detaching the old
  root. Live world nodes retained their references, the
  `resource_cache_cleared` marker completed, and the outer rebuild still failed
  before `rebuild_complete`.

The 66,144-byte music PCM queue and the evictable model/resource templates are
therefore not the dominant remaining allocation by themselves. The next useful
instrumentation boundary is inside `NpcAnimation::rebuild` and `updateNpcBase`:
animation-source clearing, part removal, resource-path construction,
`setObjectRoot`, `updateParts`, animation-source loading, and
`forceStateUpdate`.

v1.55–v1.57 are RPCS3-only failed engineering candidates, not replacements for
the v1.54 first-person/audio checkpoint. No physical PS3 test is requested;
RPCS3 already reproduces the guest-side allocation failure deterministically.
