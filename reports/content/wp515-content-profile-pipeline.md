# WP-515 deterministic user-owned content profile certificate

WP-515 implements the missing host-side audit, lock, transactional stage, and
verification pipeline for legal OpenMW PS3 content. It does not claim that the
required content profile is complete.

## Implemented contract

- `ps3-content-tool audit` scans user-owned layers without extraction or source
  mutation, rejects symlinks and installer/archive debris, normalizes target
  paths, detects case/Unicode ambiguity, and records file, byte, extension,
  plugin, SHA-256, and deterministic tree identities. Local paths never enter
  the audit JSON.
- A stage accepts only a release-ready audit made from the exact unchanged
  profile and unchanged component trees. Missing components and unresolved
  mod content order fail closed.
- Later ordered layers may replace an earlier asset, with the override recorded
  in the manifest. The tool copies into a new temporary sibling, verifies each
  copy, writes exact OpenMW archive/plugin order, and atomically publishes only
  the completed tree.
- Verification rejects missing, changed, unmanifested, unsafe, or symbolic
  content and a changed generated `openmw.cfg`.

## Real GOTY audit

The read-only local scan found 7,212 files totaling 967,009,633 bytes. It
validated all six Morrowind, Tribunal, and Bloodmoon masters/archives and
produced tree SHA-256
`50ad65b9755edbfe46a7a1fa5c811b22f3aa08f3312601105a639636ffcbcd6a`.
The committed audit contains hashes and aggregates only, not game data or an
absolute installation path.

## Gates

| Gate | Result |
| --- | --- |
| Synthetic content pipeline suite | 11/11 passed |
| Renderer/evidence suite | 106/106 passed |
| Python compile gate | passed |
| No-assets policy | passed |
| Real GOTY scan | 7,212/7,212 files hashed |
| Morrowind/Tribunal/Bloodmoon core files | 6/6 present |
| Required Vanilla+ mod sources | 0/5 present |
| Certified release content lock | correctly refused |
| Destination after refused stage | absent |
| Real content stage | not created |

## Remaining boundary

The certified profile stays `release_ready=false`. Exact user-owned sources
and version/load-order review are still required for Modern Gamepad UI, Patch
for Purists, Morrowind Optimization Patch, Project Atlas, and Expansion Delay.
No PS3 content transfer, live GOTY load, expansion smoke test, required-mod
runtime test, or Tamriel Rebuilt certification has occurred.
