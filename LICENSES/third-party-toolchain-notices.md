# Third-party toolchain notices

WP-010 records exact licenses and checksums before redistribution or use in a
published build environment.

Current evaluated components:

| Component | Pinned source | License/status |
|---|---|---|
| ps3toolchain PR-121 | `da9c7f75fad22e45b61fbdd286ae5de5d8ac28ce` | BSD-2-Clause orchestration; bundled GCC/binutils/newlib licenses must be inventoried |
| PSL1GHT | `e965e3d895e13f4d6118e14556e7791967060ce6` | MIT core with separately licensed components and samples; file-level notices still apply |
| GCC 13.2.0 | GNU source distributed by the toolchain bundle | GPLv3+ with runtime-library exception where applicable; verify bundle notices |
| binutils 2.42 | GNU source distributed by the toolchain bundle | GPL family; verify component files |
| newlib 1.20.0 | pinned PS3-patched toolchain build | BSD-family/mixed; verify bundle notices |
| NVIDIA Cg Toolkit 3.1 (`libCg.so` hash pinned separately) | not stored or redistributed | Proprietary host-only build dependency; redistribution and generated-output terms require separate review |

WP-120 keeps Cg compiler/runtime binaries local and does not track generated
VPO/FPO files. Its local RPCS3 package embeds generated microcode for testing;
publishing any build that contains this output remains gated on review of the
license shipped with the exact Cg 3.1 installation.

WP-440 locally derives a 28,488-byte `globals_io.o` compatibility object from
the pinned GCC 13.2.0 `libstdc++.a` and changes only its constructor-section
priority. The object is not tracked or redistributed by this repository. It
remains covered by GPLv3+ with the GCC Runtime Library Exception 3.1; release
packaging must retain the exact GCC runtime notices for the toolchain used.

WP-445 pins OpenAL Soft 1.23.1 and adds an LGPL-compatible native PSL1GHT
playback backend. OpenAL Soft, the backend, and the bounded upstream patch are
LGPL-2.0-or-later. The repository tracks only the port code and patch; it does
not track the upstream archive or built library. Any release that statically
links OpenAL Soft must retain the applicable notices and satisfy the exact
LGPL source/relinkability obligations selected for that distribution.

WP-450 pins official Lua 5.4.8 under the MIT license. The repository tracks a
Cell C++ limits compatibility header and a bounded OpenMW cross-configure
patch, but does not track the upstream Lua archive, source, or built static
library. Any release that embeds Lua must retain the Lua copyright and MIT
permission notice.

WP-455 pins the official SQLite 3.41.1 amalgamation. SQLite is dedicated to
the public domain; its source header contains the upstream copyright
disclaimer and blessing. The repository tracks a bounded pthread-selection
patch, native PS3 VFS, and OpenMW integration patch, but does not track the
upstream archive, extracted source, or built static library.

No Bethesda assets or third-party mod archives are covered by this notice.
