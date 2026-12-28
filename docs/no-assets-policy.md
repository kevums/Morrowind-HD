# No-assets policy

This repository contains engine/platform source, build metadata, synthetic
fixtures, and reports. It must not contain:

- Bethesda Morrowind, Tribunal, or Bloodmoon data;
- extracted `Data Files` trees, ESM/ESP/BSA files, or Bink videos;
- third-party mod archives or redistributed mod content without an explicit
  reviewed license decision;
- proprietary compiler/tool binaries such as NVIDIA Cg Toolkit components;
- local credentials, absolute user paths, save data, or runtime caches.

Small synthetic fixtures are permitted only below `tests/fixtures/synthetic`
and must have a text provenance manifest explaining how they were generated.
CI runs `scripts/check_no_assets.py` against the Git index. The host content
tool will consume user-owned data outside the repository and emit ignored local
artifacts.
