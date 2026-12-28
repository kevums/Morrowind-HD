# WP1358: ordinary New Game screen observation

WP1356 accepts a controller-entered name and advances creation_stage to 1.
That does not establish that the player can see the prison ship. WP1358 uses
the exact same isolated EBOOT and external four-button sequence, adding one
timed renderer readback request at 465 seconds. No native compilation or game
code change is required for this observation.

The renderer's historical WP1182 capture key is independent of character
creation. InputManager only enables its corresponding automatic sequence when
the race, class and chargen diagnostic prerequisites are enabled. All those
private `.w1353of` keys remain absent. The runner permits exactly one private
key, `wp1182-post-chargen-visible-ui.w1353of`, in its disposable test stage.
The old `.enabled` fixtures stay inert because the executable uses isolated
paths. The hardware package stage is never changed.

The helper writes a fresh ready marker after its ordinary name-confirmation
input; it does not read guest logs or framebuffers. The runner collects the
image only after shutdown, restores prior capture files, verifies the 398
payloads and six owner content files, and checks that chargen automation did
not run. The capture's historical filename includes “post_chargen”, but this
experiment makes no claim of completed character creation. The image must be
verified against its native pixel hash and visually inspected before reporting
scene visibility.

The run `reports/runtime/wp1358-new-game-visible-rpcs3-0001` is CLOSED after
498.274 seconds. All 398 payloads and six owner files pass the audit; config,
input and prior capture files are restored, the temporary profile/title
junction removed, and the shared lease released. No fatal/ENOMEM occurred.

The original runner reports one failed check: its broad WP1182 `CONFIG` regex
mistakes `WP1182_RENDERER_READBACK_CONFIG` for input automation. The CLOSED log
contains only that renderer configuration, no automatic-name or chargen
actions. The additive assessor records the original failure and checks the
exact input-automation configuration names. The executed runner evidence is
unchanged; the future runner's expression has been narrowed accordingly.

The native image hash `2aed2f57cb3748dc` verifies, and its lossless PNG was
visually inspected. It shows the textured prison-ship interior, two NPCs and
the movement tutorial after ordinary controller name entry. Scene visibility
at this point is accepted. The tutorial incorrectly displays “None” for
movement bindings and refers to the mouse; gamepad tutorial labels need work.
The test does not dismiss this message, leave the ship or finish chargen.
Evidence: `reports/input/wp1358-new-game-visible-review.json` and
`reports/input/wp1358-visual-review.json`. Hardware and full New Game flow
remain unaccepted; no package or production baseline is promoted.
