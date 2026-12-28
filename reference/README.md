# Read-only references

This directory contains pinned upstream donor checkouts used for inspection and
selective, provenance-tracked porting. They are not part of the default build.

- `openmw-vr/` is pinned by `config/reference-lock.json` and exists only as an
  interaction and motion-control reference.
- The local Quake II PS3 checkout is kept outside this repository and is audited
  in place through an explicit path. It must never be copied into this tree.

Any code reused from a donor must be recorded with its source path, source
commit, destination, local modifications, and license analysis.
