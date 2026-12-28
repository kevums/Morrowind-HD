# 5.41 source snapshot

The Git snapshot preserves the tracked port workspace plus selected 5.36–5.41 development files. The versioned directories contain sources and historical build and release procedures. They rely on local staging data and toolchain inputs described in those files.

The engine is the 5.40 script540q link. The checked-in [link recipe](../../claude/v540/links/run_540.sh) records the component variants for that executable. The [5.41 reader recipe](../../claude/v541/reader/build_reader.py) records the two Lua changes and revised 24-mesh generation step. The supplied PKG preserves the verified executable.

OpenMW and the OpenMW VR reference are linked at their original revisions in the Git tree. See the [port history](../../PORT-HISTORY.md) and [third-party notices](../../LICENSES/third-party-toolchain-notices.md) for upstream and toolchain information.
