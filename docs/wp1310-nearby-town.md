# WP1310: populated nearby rendering baseline

The fixed Seyda Neen view exposes scenery gaps and sustained memory starvation.
It is a reproducible diagnostic, not a renderer acceptance or hardware package.
Full evidence: `reports/renderer/wp1310-nearby-town-baseline.json` and closed
runtime `reports/runtime/wp1310-nearby-town-rpcs3-0001`.

The fixture keeps the verified WP1309 V2 executable, 4096-unit far plane,
disabled distant terrain/object paging, mono 720p and balanced quality. An
ordinary startup console script moves the player to Seyda Neen at noon and
positions existing Fargoth ahead. The source save is unchanged. All 410 payloads
and six owner-content files reverify after the run; controller state restores.

The runtime collected 16 main frames (178–193), each with seven weighted terrain
bases, 16 blend layers, one water and three sky draws. NPC bodies are visible.
Seven additional terrain layers are rejected each frame: third, fourth and
later layers still fall outside the historical diagnostic selection. The other
three rejections are DebugCustomDraw and two special render-bin callbacks.
No main-frame lowering skips occur. The 26 steady geometry uploads need separate
attribution; the counters alone do not establish duplicate work.

Two 128×128 orthographic passes at frame 177 each submit 155 draws / 51,306
triangles, including 31 terrain bases. This is measurable startup work, but the
bounded census does not show these passes repeating every gameplay frame.

Residency stops at 43 references, with 564 of 568 updates memory-blocked and a
minimum 8,167,424 available bytes. The remaining 1,806 dormant references span
nine cells; they are not all expected to be visible. One allocation requests
5,111,808 bytes with 5,021,696 available and fails. Its caller is unresolved.

The color capture is complete and depth remains nonconstant. However, a vanilla
map tutorial message obscures the center and large scenery gaps are visible.
This view does not establish visible water correctness or every actor's identity.
Static-interpreter callback times are not PS3 whole-frame performance.

The popup is now attributed to the ordinary `CharGenFatigueBarrel` script in the
owner's Morrowind.esm: the fixture is within its 400-unit trigger, and activating
that reference starts its first-use map tutorial. Keep this fixture unchanged
for WP1311's first comparison, then move the next gameplay fixture outside that
trigger or dismiss the message through normal input. Changing the global
character-generation state alone does not address this local script condition.

The runner returned exit 1 because the inherited menu-action gate was not met.
Its own result records successful collection and restoration. The wrapper now
returns zero explicitly for collection; rendering acceptance remains a separate
decision. WP1306 v2.36 is still the latest hardware package, and physical
controller timeout recovery is still unresolved.
