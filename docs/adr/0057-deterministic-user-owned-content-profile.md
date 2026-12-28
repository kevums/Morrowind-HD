# ADR 0057: lock user-owned GOTY and mod content before staging

## Status

Accepted for WP-515.

## Context

The engine and rolling EBOOT cannot become a complete product without a legal,
repeatable content layout. The required product includes Morrowind, Tribunal,
Bloodmoon, Modern Gamepad UI, Patch for Purists, Morrowind Optimization Patch,
Project Atlas, and Expansion Delay. Bethesda data and third-party mod payloads
must not enter Git or be redistributed by the engine repository.

The available local installation contains all six GOTY masters and archives,
but no source for the five required mod layers. Guessing mod versions, plugin
names, asset-only status, or load order would create a superficially complete
profile that cannot be reproduced or defended.

## Decision

- Define the required ordered component set in
  `config/content-profile-v1.json`. Every component remains
  `user_supplied_only`.
- Use `tools/ps3_content_tool.py audit` to resolve either an installation root
  or a `Data Files` root, reject symlinks and installer/archive payloads, NFC
  normalize target paths, reject within-layer case/Unicode collisions, and
  hash every file. Audit JSON never contains a source path.
- Treat the audit as an immutable content lock. A release stage requires every
  required component, a reviewed `explicit` or `asset_only` content mode, an
  unchanged profile hash, and exact component file count, byte count, and tree
  hash. A `review_required` component makes the lock incomplete even when a
  source directory is present.
- Merge layers in their explicit numeric order. A later layer may intentionally
  replace the same case-folded target; the stage manifest records the previous
  and replacement component. Ambiguous duplicates inside one source are fatal.
- Build into a new UUID-named sibling directory, hash every copied file, write
  the exact `openmw.cfg` archive/content order, then atomically rename the
  completed tree. Never replace an existing destination.
- Use `verify` to reject missing, changed, unmanifested, unsafe, or symbolic
  staged files and a changed generated configuration.
- Keep generated content and locks outside source control. This work package
  copies exact reviewed inputs only; later cache/version work may add verified
  PS3-specific conversions without weakening semantic fixture gates.

Typical incomplete audit:

```sh
python3 tools/ps3_content_tool.py audit \
  --profile config/content-profile-v1.json \
  --source goty=/path/to/Morrowind \
  --output artifacts/content/content-lock.json \
  --allow-incomplete
```

After each required mod source and its load-order declaration is reviewed, the
same tool stages and verifies the complete lock:

```sh
python3 tools/ps3_content_tool.py stage \
  --profile config/content-profile-v1.json \
  --lock artifacts/content/content-lock.json \
  --source goty=/path/to/Morrowind \
  --source patch_for_purists=/path/to/extracted-mod \
  --output artifacts/content/openmw-ps3-certified-v1
python3 tools/ps3_content_tool.py verify \
  --stage artifacts/content/openmw-ps3-certified-v1
```

All other required `--source` bindings are omitted from the example for
brevity; stage remains fail-closed until they are present.

## Consequences

The real local GOTY audit covers 7,212 files and 967,009,633 bytes. All six
Morrowind/Tribunal/Bloodmoon master and archive files have recorded SHA-256
identities, and the complete `Data Files` tree has a deterministic tree hash.
No proprietary payload or local path is committed.

The certified profile is deliberately `release_ready=false`: all five required
mod sources are missing and their content order is still `review_required`.
No combined content stage, PS3 transfer, OpenMW content load, expansion smoke
test, or mod compatibility claim follows from this audit. Those boundaries
remain after the exact user-owned mod inputs are supplied.
