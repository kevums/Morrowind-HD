# ADR 0216: Classify exterior actor allocation as sustained

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1037
- Production target behavior changed: no

## Context

WP1036 proved the exact current TES3MP image can create, submit, update, submit
again, and remove a remote actor in `Unknown Shipwreck, Cabin`. A late control
that followed the local player through the WP961 door into exterior cell
`16,4` created, updated, and removed the actor, but native submission was absent
after `Scene::addObjectToScene` logged `std::bad_alloc` for `"player"`.

That control attempted actor creation about four seconds after the exterior
transition. It did not distinguish a transient transition peak from a sustained
exterior memory shortage.

WP1037 reused the exact WP1035 stage and WP1028 EBOOT without any payload
change. Its external LAN peer waited 165 seconds, 15 seconds longer than the
first exterior control. The target again passed the visible-world gate, joined
cell `16,4`, and completed the remote network/engine lifecycle. It again logged
exactly one `std::bad_alloc` for `"player"`, with zero initial and updated actor
submissions.

At the ordinary exterior-load boundary the existing cache trim released zero
bytes, and the region-sound policy later reported only 6,135,808 bytes
available against its 25,165,824-byte reserve. The retained native readback was
released before actor creation, so its one MiB allocation is not the remaining
cause.

## Decision

Classify current-image exterior remote-actor rendering as a sustained
allocation-pressure failure, not a transition-timing race. Accept the WP1037
diagnostic gate while leaving the actual exterior actor render gate failed.

WP1038 will add bounded, target-side stage and memory tracing around the three
operations hidden by `Scene::addObjectToScene`'s catch boundary: rendering
insertion, physics/navigation insertion, and scale application.

## Consequence

Further peer-delay experiments are not justified. The next useful evidence
must identify the failing allocation stage before any memory policy or renderer
behavior is changed.

No hardware package or test is requested. This result is RPCS3 implementation
evidence and does not close sustained TES3MP or either physical visible-world
gate.
