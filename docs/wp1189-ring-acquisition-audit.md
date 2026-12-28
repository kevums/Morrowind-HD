# WP1189 ring acquisition audit

WP1189 closes the early-game Engraved Ring of Healing milestone without changing
the executable. The accepted WP1181 controller run already acquired the ring.

## Provenance

The owner-supplied `Morrowind.esm` has SHA-256
`5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647`.
It defines:

- `ring_keley` as the Engraved Ring of Healing;
- one `ring_keley` in `chargen barrel fatigue`; and
- `CharGenDoorEnterCaptain` on `chargen customs door`.

The vanilla door script checks the player's `ring_keley` count. With a count below
one it displays "Check the barrel to your left" and does not activate the door.
Only the other branch activates the door.

## Runtime proof

The authoritative evidence is
`reports/runtime/wp1181-canonical-chargen-completion-rpcs3-0037`. Its TTY log has
SHA-256
`c87f50c3c3a887eff47d2d148fca20b07108d2a9f871032dde0783b0b238a717`.
It records ordinary controller activation of `chargen customs door`, followed by
loading `Seyda Neen, Census and Excise Office`, canonical chargen completion, and
61.100098 units of post-Review movement.

That transition is possible under the owner's vanilla script only after the player
has at least one `ring_keley`. The route used no direct inventory add, direct player
position write, direct teleport, or console command. The ring acquisition milestone
is therefore already met by the current cumulative executable and remains present
in the WP1188 v2.03 hardware update package.

The machine-readable audit is
`reports/gameplay/wp1189-ring-acquisition-audit.json`.
