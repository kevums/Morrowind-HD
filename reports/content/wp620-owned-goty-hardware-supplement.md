# WP-620 owner-only GOTY hardware supplement

## Result

WP-620 produces a local, non-redistributable content supplement for Kevin's
owned Morrowind GOTY installation. It supplies Morrowind, Tribunal, and
Bloodmoon to the installed `OMWP00010` title without replacing the WP-615
v1.16 engine executable or its free runtime resources.

The finalized package is 969,249,696 bytes with SHA-256
`e5decc9f88669dd62065d1a314908fa7adc7c0b8f5090490728b5f6a70a719d0`.
It remains below `artifacts/owned-content/`, which is ignored by Git. No
Bethesda data is tracked or treated as a redistribution artifact.

## Locked owned source

The builder re-audits the selected `Data Files` directory and refuses to stage
it unless its identity matches the pinned WP-515 local audit:

- 7,212 files and 967,009,633 bytes;
- tree SHA-256
  `50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a`;
- individually pinned Morrowind, Tribunal, and Bloodmoon ESM/BSA hashes.

The generated configuration loads archives and masters in this order:
`Morrowind.bsa`, `Tribunal.bsa`, `Bloodmoon.bsa`, then `Morrowind.esm`,
`Tribunal.esm`, `Bloodmoon.esm`. The user-owned data lives at
`/app_home/userdata/openmw/owned-goty-v1/content`. Its configuration is
installed at `/app_home/config/openmw/openmw.cfg`, the user layer referenced by
the free runtime's `/app_home/openmw/openmw.cfg`.

## Package verification

Before NPDRM finalization, the verifier decrypted the raw package descriptor
and name tables and confirmed 7,347 entries: 7,216 files and 131 directories.
All six required ESM/BSA paths, the user configuration, and `PARAM.SFO` were
present. `/USRDIR/EBOOT.BIN` was absent, so installing this supplement cannot
replace the v1.16 engine. The raw container SHA-256 was
`149a4cc872f8579eb956e606b7b1a524bd0a4964a46dc72430d0c4afaf04d217`.
The SFO retains the existing `OpenMW PS3 Game Shell` title.

`PACKAGE-VERIFICATION.json`, `PACKAGE-CONTENTS.txt`, `PAYLOAD-SHA256SUMS`, and
`SHA256SUMS` are retained beside the local package. `SHA256SUMS` verifies using
only retained files after staging cleanup; `BUILD-INPUT-SHA256SUMS` separately
records the exact build-time inputs. The optimized packager is a single
mechanical `bytes`-to-`bytearray` transformation of the pinned host tool; its
output was first proven byte-for-byte identical using the complete WP-615
runtime package.

The installed-layout gate also passed against the actual WP-615 v1.16 engine
stage. It confirms that `/app_home/openmw/openmw.cfg` composes
`?userconfig?`, the WP-620 config is therefore loaded from
`/app_home/config/openmw/openmw.cfg`, and its data path maps to the packaged
GOTY directory. Every packaged file has a payload hash, and all six core files
match the pinned source sizes and SHA-256 identities. The v1.16 EBOOT remains
18,316,080 bytes with SHA-256
`1ec87d1861e7cbc1f93314b734085bae73bc9e4653d5fbc92e7b742e6903e73a`.
The only engine-file collision is the intentional `PARAM.SFO`; there are no
unexpected replacements.

## Hardware result and next check

On the existing hardware installation, install in this order:

1. the already-installed `OMWP00010` base;
2. WP-615 v1.16 presentation-filter engine update;
3. the WP-620 owner-only GOTY supplement.

Kevin completed that content-backed run. The retrieved `openmw.cfg` is an exact
match for the retained WP-620 config, proving that the installed selection
layer points at Morrowind, Tribunal, and Bloodmoon. The latest startup-trace
launch contains sequences 1 through 6, so pre-game passed readiness and the
renderer handoff began before the visible return to XMB. The earlier no-content
ambiguity is removed; the title-menu handoff failed before OpenMW engine
startup. The supplied files and decoded result are preserved in
`reports/runtime/wp620-physical-console-content-backed-handoff-20260820`.

WP-625 v1.17 is the next engine-only diagnostic. Install it over the existing
title without reinstalling this content supplement, attempt `START GAME` once
with the video filter off, and retrieve
`/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`. Its paired checkpoints will
identify the specific handoff call that did not return or reported failure.

This supplement is a GOTY hardware-smoke layer, not the certified Vanilla+
profile. WP-630 corrects Modern Gamepad UI to an OpenMW 0.51 engine feature;
it is not an owner-content mod. Patch for Purists, Morrowind Optimization
Patch, Project Atlas, and Expansion Delay remain missing and unreviewed.
Gameplay, performance, Move, presentation-filter visuals, and XMB OSK
acceptance remain open hardware evidence.
