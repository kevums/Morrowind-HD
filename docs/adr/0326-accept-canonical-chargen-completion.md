# ADR 0326: Accept canonical chargen completion in RPCS3

## Status

Accepted as an RPCS3 single-player chargen and post-Review input checkpoint. This is not physical PS3 evidence and does not close the broader start-to-visible-world or sustained-gameplay gates.

## Context

WP1181 extends the authentic OpenMW title-menu New Game route through class selection, birthsign selection, Review acceptance, and controlled post-chargen movement. The route uses ordinary SDL controller events and does not call chargen callbacks, set class or birthsign directly, write player position, teleport, or use the console.

Initial runs completed Review but measured zero displacement. Two independent causes were isolated. The movement axis was neutralized at the beginning of the next frame instead of being sustained for the measurement interval. After that was fixed, post-Review state remained GUI-owned because the chargen script presented two chained one-button interactive messages. Repeated visibility updates could also register the same modal pointer more than once, leaving an invisible stale controller owner. Modal registration is now idempotent, and WP1181 acknowledges at most eight post-Review messages through ordinary A press/release events before attempting movement.

## Decision

Accept `reports/runtime/wp1181-canonical-chargen-completion-rpcs3-0037` as the authoritative WP1181 RPCS3 run. It uses EBOOT SHA-256 `9f3a24c564f2ba1ef8cc4fa8bfa52383b61f14b02b0aac2d7ce818804de74df6`, RPCS3 PPU Recompiler (LLVM), and a two-thread LLVM compile cap.

The run observes the authentic New Game click, Morrowind.esm load, native-world activity, ordered class/birthsign/Review progression, two one-button message acknowledgements, and a completion marker in `Seyda Neen, Census and Excise Office`. The selected class is `Acrobat`, the birthsign is `Elfborn`, and sustained left-stick input moves the player 61.100098 units. There are zero WP1181 failure lines, zero fatal lines, and no direct state shortcut.

## Consequences

WP1181 closes the RPCS3 canonical chargen-completion and immediate controller-movement gap. It does not claim a complete single-player start-to-visible-world product gate because this run does not independently certify the final visible framebuffer, broad world completeness, UI interaction after movement, save/reload, sustained gameplay, performance, or physical PS3 behavior.

No hardware package or hardware test request is created. TES3MP remains parked behind the single-player-first boundary. The next independently testable gap is a same-route post-chargen visible-frame and UI-interaction checkpoint, followed by save/reload and sustained gameplay stability.
