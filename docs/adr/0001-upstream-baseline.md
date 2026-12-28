# ADR-0001: Pin OpenMW 0.51.0 as the functional baseline

- Status: accepted
- Date: 2026-08-13
- Work package: WP-000

## Context

OpenMW 0.51.0 is the required stable baseline in the validated handover. It
provides the modern gamepad and Lua behavior needed by the final console port,
while requiring a C++20 toolchain that must be proven before engine work.

## Decision

Pin `https://gitlab.com/OpenMW/openmw.git` tag `openmw-0.51.0` at commit
`f4bec41444214a7903bebd178389ca22ca13f646`. Do not refactor or patch the
upstream tree during WP-000/WP-010. Later PS3 integration remains narrow and
reviewable from the `ps3-main` branch.

## Consequences

- The port starts from current gamepad/Lua behavior rather than an obsolete
  portable fork.
- Modern C++ and dependency gaps become explicit bootstrap gates.
- Upstream updates are selective after the PS3 baseline is stable.

## Verification

`config/reference-lock.json` records the immutable identity. The checkout must
report the same HEAD and a clean status before it is used.

## Revisit trigger

Revisit only after a stable PS3 port exists or a newer upstream release fixes a
measured blocker without expanding the port surface materially.
