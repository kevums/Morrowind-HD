# WP-550 single-TOC runtime-bootstrap evidence

WP-550 closes the post-shell ABI failure from WP-545. Rebuilding SQLite 3.41.1,
libpng 1.4.4, and the bounded FFmpeg 6.1.6 profile with `-mminimal-toc` reduces
their per-object global TOC sections to at most eight bytes. The complete
OpenMW image then links under `--no-multi-toc` with a 51,504-byte `.got`, about
14 KiB below the architectural ceiling. An archive-member audit now prevents
stale dependency build directories from silently losing this property.

## Runtime paths and payload

PS3 crash logs use `/dev_hdd0/tmp`. Executable, global config, and global data
paths use RPCS3/PS3's `/app_home` mount, with OpenMW files under
`/app_home/openmw`. CMake cache entries are forced on the PS3 branch so the old
relative `USRDIR` values cannot persist.

The v0.82 rolling update contains 353 files: `PARAM.SFO`, `USRDIR/EBOOT.BIN`,
and 351 generated OpenMW runtime files. Those runtime files are `openmw.cfg`,
`defaults.bin`, and 349 upstream resources. The packager rejects proprietary
game masters, archives, mod plugins, media, and distribution archives; no
Bethesda or third-party mod data is present.

The exact diagnostic ELF is 978,951,832 bytes with SHA-256
`43136256502eb3343a47af433af60ca86a30f484f3604ea9c3d284fc5bbe1230`.
An immediate no-op build matched. The exact EBOOT is 18,315,088 bytes with
SHA-256 `8963371fa0383f96bb8538508bf832146c51fed7c78cac773f1b76aca757b478`.
The finalized package is 20,736,208 bytes with SHA-256
`24301f6b02a25d55e5e0cd0c6671065b8c3da8fd792e14c0e15ff7a8e8a06bfe`.

## RPCS3 boundary

RPCS3 0.0.42's static interpreter reaches all schema-5 shell readiness fields,
loads `/app_home/openmw/openmw.cfg`, loads `/app_home/openmw/defaults.bin`, and
opens `/app_home/openmw/resources/version`. There is no emulator fault,
`CELL_ENOMEM`, or hard OpenMW startup error. OpenMW then reports that no
content file was supplied and exits peacefully with guest status zero.

The WP-550 runner records `abi_stability_observed=true` and
`runtime_bootstrap_gate_passed=true`, while deliberately recording
`engine_running_observed=false`, `post_shell_stability_observed=false`, and
`strict_shell_gate_passed=false`. This corrects the older runner's ambiguous
classification of any clean post-marker exit. Owned-content loading, a first
game frame, live gameplay, and physical-console entry remain unproved.
