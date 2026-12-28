# WP1441: menu spacing, cursor decoding and HDLoading

The hardware screenshots from WP1440 showed Continue overlapping the title art and a multicolored cursor. This revision keeps the earlier Mod Config, text-only OSK and draw-distance changes.

The title menu now starts at 64% of the viewport height, below the logo's approximately 60% lower edge. Six rows occupy at most another 30%, leaving a bottom margin. Labels use 60% of the row height: 14 pixels at 480p, 21 at 720p and 32 at 1080p. The seven-entry in-game menu remains centered. Host assertions cover 640×480, 848×480, 1280×720 and 1920×1080.

Cursor images now go through the existing native texture decoder before resizing/rotation. The old OSG `getColor` compressed-image path reads DDS fields through native integer structs; the native decoder explicitly reads little-endian BC endpoints and indices and produces packed ARGB. The new test checks known RGBA gold/alpha values and BC1 gold/transparent values, along with hotspot preservation. Physical confirmation of the reported rainbow cursor remains necessary.

All eleven stock-named loading overrides are replaced with artwork from the owner's `HDLoading-51074-1-0-1651409760.rar`. The 2048×2048 originals remain untouched. New 512×512 RGB TGA files preserve the authored square storage / 4:3 display convention, use 1 MiB per decoded ARGB texture, and are verified against the resized source pixels. These are four times the pixel count of WP1440's 256×256 loading textures. The loading implementation retains one wallpaper texture rather than all eleven.

Reproduction order:

1. Extract the owner's archive into a new private artifact directory. Run `tools/stage_hdloading_wp1441.py` with its `Data Files` directory and a new staging destination.
2. Run `tools/prepare_ui_refinement_wp1441.py` against the retained WP1440 source tree. This applies `overlays/openmw-0.51.0/wp1441-cursor-decoding.patch` and copies the current two UI headers.
3. Under WSL, run `tools/check_ui_refinement_wp1441.py`, then `tools/compile_ui_refinement_wp1441.py`. The latter rebuilds mainmenu and windowmanager only, preserving the other 17 coherent WP1440 objects.
4. Run `tools/build_ui_refinement_hardware_wp1441.py`, then `tools/package_ui_refinement_wp1441.py`. The native builder verifies the baseline executable byte-for-byte, every selected object's actual retained headers, archive replacements, 585 imports, and runtime data isolation. The packager verifies all 401 payloads.

The tools refuse to overwrite sealed candidates. Outputs use WP1441 / version 02.68, title ID OMWP00010 and fresh profile OPENMWPS3-W1441. No saves are packaged. No RPCS3 or hardware run is part of these checks.
