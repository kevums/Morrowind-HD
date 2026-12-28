# WP1386 controller tutorial prompts

The first movement tutorial and the post-review menu tutorial contain literal
mouse instructions in Morrowind's PC scripts. Existing action-token substitution
already describes movement with controller bindings, leaving a mixed message:
left-stick movement followed by mouse look. The menu tutorial still says Right
Clicking. These defects were observed in WP1382/WP1385.

The correction adapts these two messages in `InterpreterContext::messageBox`
under `__PSL1GHT__`. It requires controller-last-used, a local reference, one
message-box button, the original tutorial script ID, and the complete original
English message after action-token substitution. Other messages, modified or
translated tutorial text, global/no-reference messages, choice dialogs and
keyboard/mouse keep their text. The script opcode `Xbox` is not changed.

Look instructions query the active horizontal/vertical look bindings; the menu
instruction queries the inventory binding. No button or stick assignment is
hard-coded. With the host fixture's bindings, the endings read:

- `Look around with Right Stick X / Right Stick Y.`
- `Press Circle to open your menus. Press Circle again to close them.`

The native UI's own binding labels determine the actual rendered labels. The
message storage remains alive through dispatch, and the existing interactive
versus noninteractive routing is retained.

`overlays/openmw-0.51.0/wp1386-ps3-controller-tutorial-prompts.patch` is the
reviewable change. Source candidates live under
`artifacts/diagnostics/wp1386-tutorial-prompts-source-v2`. The prior candidate
identity is WP1383, used by shipped WP1385 v2.47. ROOT remains WP1350 and must
not be built directly.

## Content and host evidence

`reports/input/wp1386-owned-tutorial-content.json` verifies the exact owned
Morrowind master hash and the two source message branches. It verifies local
NPC script ownership: `chargen boat guard 2` uses `CharGenWalkNPC`, and
`chargen class` uses `CharGenClassNPC`. It retains script hashes rather than
proprietary script payloads, and the master is unchanged.

The host harness compiles the exact original/candidate message dispatch bodies
with the real action enum and `Misc::NotNullPtr` return wrapper. Four original
failures cover movement/menu instructions with default and remapped controls;
all 14 candidate cases pass ASan/UBSan. Desktop behavior is unchanged. The
environment, bindings, reference lookup and copying window sink are synthetic;
this is not rendered-UI or game-script runtime verification.

The first host attempt used a raw-pointer environment boundary. Native control
compilation reproduced the shipped object, but candidate compilation rejected
`auto*` because the real API returns `NotNullPtr`. The final candidate uses the
existing explicit `MWBase::InputManager*` idiom, and host v2 tests the real
wrapper. Initial source/host/native v1 evidence and the executed v1 preparer,
checker and harness snapshots are retained. Native v1 is a failed attempt and
is not a candidate for promotion.

## Native evidence and limits

Native v2 reproduces the shipped control object exactly:
`54ac80ea2896730d2f712c3b3eb538a39b70374b787354baf6d99a6651d2fbed`.
The candidate object is
`cedc02f749c75316edb74731afe226bb96e346fdbfdd42204467d0a45a84864e`.
Control has 491 dependency paths; candidate has 492, adding only the existing
`mwinput/actions.hpp` enum header. The only changed common dependency is the
interpreter source. Source overrides and protected build inputs are restored.
One rebuilt unit joins 43 retained selected game objects.

The link audit passes 4,804 file rehashes, all three archive controls, retained
main-camera clear context, source restoration, exact link identity and all 585
PS3 imports. Native identity SHA-256:
`34bb638a1485664f278d24fc49611d4ceed866a587db16c39c433eb190633b1d`.
Audit: `reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json`, SHA-256
`754ca6a1998b93421f3cc2e7255a4f6e43ab91329e4c21418b59691881e73861`.

The initial native-tool derivation is retained as history. Revision v2 targets
the successful compiler attempt and updates the independent audit's recipe
reference; four tools reconstruct from the prior checked workflow. Three boot
isolation tools are separately derived and reconstructed.

Boot isolation reconstructs all 152 fixed-length string replacements with five
executable sections unchanged and 148 compiled probes accounted for. Candidate:
`artifacts/diagnostics/wp1386-tutorial-prompts-isolated-nativepack-v1/EBOOT.BIN`,
SHA-256 `016658a7c08af143503010a9a46a14b8e7571d075a3179fade1bb46d395fd7fe`.
Isolated linked ELF SHA-256:
`1556f6862a100dadf6e4aa889892fbaacb10f29130e8e6627c66f152423f8d4f`.
Fresh profile/startup names use W1386; private capture suffix is `.w1386of`.
New Game w1375, GPU progress w1374 and RSX wait w1372 are retained. See
`reports/input/wp1386-tutorial-isolation-v1.json` and
`reports/input/wp1386-tutorial-candidate-summary-v1.json` for sealed evidence.

No hardware package is changed by this work. The latest install-over package
remains **WP1385 v2.47**. In-game observation must confirm the two adapted
messages and their layout, including a keyboard/mouse check. The same ordinary
controller route should continue through release papers and save/reload.
Physical New Game/stereo freezes, map/menu correctness and the full remaining
performance, Move, content and multiplayer requirements remain open. No added
distant-land workload or hardware performance claim is made.

All sessions are terminal: source 88938 (runner 6840), initial host 65122
(26604), failed native v1 14200 (7680), corrected source/host/native 94648
(34344), link/audit 23632 (36620), isolation/seal 90918 (32804). No RPCS3 was
launched. Independent shared-lock probe passed with no RPCS3 process, and MAG
was notified. The unrelated WP1182 edit remains 6 additions/4 removals.
