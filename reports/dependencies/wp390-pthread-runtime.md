# WP-390 pinned pthread runtime certificate

Status: PPU/RPCS3 semantics passed after one Cell ABI fix; production
performance gate remains open

The dependency is pinned to `pthread-emb-ps3` commit
`cf4111050d03b5a580832c58ca98adbee508a07e`. Its 584,642-byte archive has
SHA-256 `ece856ec7e17b01f09aa2a3e66a83f6ff3efd1978c51a44551621f77e03ad18f`
and SHA-512
`b4aa38ad046b2adaa5c33a22f733c91478d726f19444c35e387d9d60e7de72c4b024926b405a3cb545ce2c320c3b50e31c147c798e6ef32afeeb7d4f1624548c`.
PTE source headers state LGPL version 2 or later; the repository also carries
the LGPL 2.1 license text.

The installed toolchain archive was not accepted as the certified input. The
`ps3libraries` installer fetches a moving `master`, so its 1,096,980-byte
`libpthread.a` (SHA-256
`537f75428edb777fe12f80ea569932f0b6917064c091a5fbc8b3781bc3b94327`)
lacks a complete source identity. Its header does match the pinned commit, but
its RPCS3 contract returned zero of four expected join values. Every other
tested primitive completed.

The root cause is `src/pthread_join.c`: the original code writes a `void*`
through `int*`. The 417-byte tracked overlay (SHA-256
`a42eef701238669df2ff568fe5323cc0f7ac1eb73c2445943a3db442a37ef67f`)
changes that store to a correctly typed pointer assignment. The audit downloads
and verifies the archive, applies the overlay, builds a private archive, and
links the Cell probe explicitly against it. It never replaces the installed
toolchain library.

## Contract result

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Threads created / joined | 4 / 4 | 4 / 4 |
| Exact non-null join values | 4 / 4 | 4 / 4 |
| Protected increments | 16,384 / 16,384 | 16,384 / 16,384 |
| Critical-section overlaps | 0 | 0 |
| Once calls | 1 | 1 |
| TLS checks / destructors | 4 / 4 | 4 / 4 |
| Distinct worker identities | 4 | 4 |
| Condition signal/wait | pass | pass |
| Trylock / recursive mutex / rwlock / yield | pass | pass |
| API errors | 0 | 0 |
| Semantic hash | `a5d63ae2e85497b2` | `a5d63ae2e85497b2` |

The observed private archive SHA-256 is
`46944c33bff5b7e34be6c411b268664fe5fbdceb54d35685d0a853f91069303b`.
This is a build observation, not a general bit-reproducibility claim: upstream
enables debug information, so object bytes include build paths. The linked PPU
ELF is 1,094,816 bytes with SHA-256
`198a053cf664135188d8812aa32338eaaa4718a5136699e98f4f9be0df8173cb`;
`ppu-size` reports 134,510 text, 7,328 data, and 271,072 BSS bytes. The packaged
63,680-byte EBOOT has SHA-256
`377e94100f68d2aa049c642b03f249b3973e325a1d2514d61e7884305ae0d9d1`.

Pinned RPCS3 `0.0.42-19745-2dc6cf01` reached the success marker with zero guest
failures. Evidence SHA-256 values are:

| Evidence | SHA-256 |
|---|---|
| `TTY.log` | `d8f1d315a4c7a136543297e09e040ff15ec835655bfb7331c3611e3f9e8a4068` |
| `RPCS3.log` | `84853e4d8c585b2452f2451275fc4a21d0f9c1c682e065dff95f8272402a5dfb` |
| `result.txt` | `21e659dc9fe0701dc06978aab173fa91a7d6a2b738bd2cba23a7c73a2acb0366` |
| guest result | `ba8c21d4de442ebbb56eba36855378bb440feb89872c5fb001b9f47d1f896a79` |

## Open gate

The same run reports 6,165 `sys_ppu_thread_yield`, 6,165 semaphore-value
queries, 3,184 semaphore try-waits, and 2,990 thread-priority queries. That
matches PTE's polling implementations for cancellable waits and joins. The
build also emits several 64-bit pointer/integer conversion and OSAL atomic
pointer-type warnings. The one-line join fix proves the required tested
semantics, but it does not make unbounded PTE waits suitable for a 60 fps game.

Use this archive only as the bounded compatibility substrate for the next
gthread/ICU experiment. Production acceptance requires blocking or bounded
native LV2 waits, resolution of relevant 64-bit warnings, a representative
contention benchmark, and preservation of this contract.

Reproduce with `scripts/test-pthread-wp390.sh`, package with
`scripts/package-pthread-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind pthread`. No physical-PS3 check is
required yet.

Not claimed: a complete libstdc++ gthread backend, successful target ICU,
production engine-thread suitability, physical-console timing, final linked
footprint, or 720p/60 performance.
