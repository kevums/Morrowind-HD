# WP-660 self-identifying dual-channel handoff diagnostic

## Result

The expected WP-625 handoff file was absent after the physical Start Game
failure. WP-660 removes both remaining diagnostic ambiguities. Every one of the
32 paired checkpoints is closed to the dedicated WP-625 file and independently
closed to the already-proven WP-530 startup file. The XMB entry is now visibly
named `OpenMW PS3 WP660 Handoff Trace` with application/version `01.18`, so the
installed EBOOT can be checked before launch.

The host decoder now accepts valid coarse startup records beside exact handoff
records. It remains strict about sequence order, values, unknown lines, and
malformed records, and still selects the latest appended handoff attempt.

## Build and package

The pinned GCC 13.2 Cell toolchain compiled and linked the complete OpenMW ELF.
The debug ELF is 979,158,856 bytes with SHA-256
`7579591af7ba8972d859ebfb8e399467ef1a1ec9ebe7784ccb260100c5e93a52`.
Its `.got` is 51,520 bytes, leaving 14,016 bytes below the single-TOC ceiling.

The stripped ELF contains both trace paths, the exact handoff format, the
per-channel stdout status marker, and WP-655's transactional video-mode plan
marker. The packaged EBOOT is 18,325,296 bytes with SHA-256
`4eb74fa65e3c77c2162a60eb1e1ef2e8777b71813e6b859da35e49a058c7e181`.

The finalized v1.18 package is 20,746,384 bytes with SHA-256
`af68273f28a9bf9cd7f4a0c1d5ab9a27c3c451095e255d1904c01af2fc42b597`.
The raw-package verifier decrypted and checked 412 items: 353 files and 59
directories. All 353 staged hashes pass, the required EBOOT/config paths are
present, and `/USRDIR/userdata` is absent.

## Hardware boundary

WP-660 supersedes WP-625 only as the next bounded hardware diagnostic. It does
not supersede the installed WP-620 owner-content layer. The tester first checks
the exact XMB title, deletes both stale trace files, selects Start Game once,
and returns the WP-530 startup trace plus the dedicated file if it exists.

This build does not claim that the physical renderer handoff, video-mode
transition, title menu, OSK, gameplay, or frame-rate targets pass. It exists to
make the next failure boundary both durable and attributable to the intended
EBOOT.
