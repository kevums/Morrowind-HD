# The small map: pictures thrown away, pictures with parts missing, and finished pictures lost (5.37)

The game draws the small map as a picture from above and keeps it. Three faults left it black or half black.

**A. The whole picture thrown away** (console and emulator). One object with a shader that is not in the PS3's catalogue made the
drawing bridge call the picture incomplete, although the resource sink had drawn that object with a substitute shader (since v4.26).
The map then took three new pictures every four seconds for as long as the player stayed, and never showed one.
`edits.resource_sink` (component 438) reports that the substitute was drawn; `edits.shader_sink` (component 436) no longer counts
such an object as left out. `edits.local_map` (game member 18) also accepts the third picture of a round with something left out,
unless there is nothing on it. The picture of the inventory figure goes through the same count and is kept too.

**B. Parts missing from a kept picture** (seen in RPCS3 only). Whole objects are missing, grouped by texture and mesh, although the
game sent the same commands as for a good picture. The missing places still hold the clear colour with its full opacity, so nothing
was drawn there; it is not drawn in black. The same place shows the same gap in every run, and the next picture is right in nearly
every case. Excluded by runs or by reading: vertex cache, strict rendering, shaders compiled late, order of commands, clearing of the
depth buffer, refused draws, conditional rendering, state left by the frame before, the texture limit. Cause not found.
`edits.local_map`, second part: outdoors land and sea cover the map, so a picture without an untouched pixel is complete and is
published at once. Any other is held with the publication record and taken again on the next frame, up to three times, and the one
with the fewest untouched pixels counts. Indoors a map always has black around the rooms, so there it costs one more picture for
each part of the map, or two. `mapslow-1` (eight raw pictures for each of 25 places) shows that this is enough: a good picture
was among the first two in every hall whose pictures are not refused. Later pictures are no better (one hall alternates between good
and bad from frame to frame), so waiting longer is no cure.

**C. A finished picture lost on its way to the screen** (seen in RPCS3 only). The picture was complete and published, and the map
on the screen stayed black in halls 4, 5, 8, 9 and 10 (`full-maps3`), wherever the player stood (`mapstep-1`, `mapstep-2`). The device took two blocks of video
memory for each picture and gave them back at once, and the texture of the finished picture has exactly the size of one of them. It
came to lie where the surface had been, and RPCS3 went on showing what it remembered of that surface. `build_device.py` keeps the
surface for the next picture (colour and depth, 64 KB each at 128x128, 103 KB at 160x160, once per session).
Proof: with it all seven halls of `mapkeep-1` show their map (5, 8, 9, 10, 4, 2, 3), before and after a step; without it five were black.

Switch for all of it: an empty file `config/local-map-original`.

In the session log, `map_capture` has `published` = 0 (thrown away), 1 (shown) or 2 (good, compared with another one).

| File | What it does |
| --- | --- |
| `edits.py` | The text changes |
| `build_sinks.py`, `build_map.py`, `build_device.py` | Build components 438 and 436, game member 18, and the display device; each reproduces the shipped object first |
| `stepsheet.py`, `corner.py`, `black.py` | Pictures of the small map from a run, and what the raw pictures hold |
| `raw.py`, `shots.py`, `lost.py`, `big.py`, `order.py`, `survivors.py`, `traits.py`, `diag.py`, `build_diag.py` | Diagnosis of fault B, never in a package |

Units: `claude-pose-sink-v537-a` (438), `claude-shader-sink-v537-a` (436), `claude-local-map-v537-c` (18), `splitscreen-device-537-map-a`
(RSX member 5, takes the place of `splitscreen-device-526-shift1`).
