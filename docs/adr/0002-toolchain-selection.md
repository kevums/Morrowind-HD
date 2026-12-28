# ADR-0002: Evaluate the GCC 13 PPU toolchain before compatibility backports

- Status: accepted for evaluation
- Date: 2026-08-13
- Work package: WP-010

## Context

The installed Quake II toolchain is PPU GCC 7.2.0 with binutils 2.22. It cannot
be treated as an OpenMW 0.51 C++20 baseline. The current official ps3dev
`master` toolchain still selects GCC 7.2.0. ps3dev pull request 121 provides a
published, reproducible candidate with PPU GCC 13.2.0, SPU GCC 9.5.0, and PPU
binutils 2.42.

## Decision

Evaluate the PR-121 source at commit
`da9c7f75fad22e45b61fbdd286ae5de5d8ac28ce` first. Keep the toolchain bundle
outside the project repository, lock its SHA-256, and test the exact C++20 and
runtime capabilities required by the handover. Do not infer compatibility from
the compiler version alone.

The legacy GCC 7.2 environment remains a known-good Quake II reference, not the
selected OpenMW compiler.

## Consequences

- We can test the standard library instead of immediately backporting OpenMW.
- The candidate is not merged into ps3dev `master`; its source, binary, ABI,
  licenses, and runtime behavior require stricter recording.
- A failed capability gate may require a bounded newlib/libstdc++ patch or a
  different modern compiler build.

## Verification

The final toolchain lock, binary hashes, compiler macros, linker map, clean
rebuild comparison, RPCS3 results, and physical-console results are retained as
separate evidence.

## Revisit trigger

Revisit if the candidate cannot link or run required exceptions, RTTI,
threading, TLS, atomics, filesystem, locale, or large-file behavior, or if a
newer official ps3dev release provides equivalent modern support.
