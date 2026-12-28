# ADR 0312: Remove explicit file flushing from physical traces

## Context

WP1156 v1.92 still returned to XMB on physical PS3. Its surviving WP1143
header proves that the installed runtime root and EBOOT identity were correct,
but no diagnostic record was appended. WP1156 did not contain the retired
WP942 destination, so the result falsifies the destination-specific failure
hypothesis.

The remaining cross-iteration difference is the flush operation:

- the WP1143 header writes with `fprintf` and commits with `fclose`;
- WP1148 physically appended engine records with `fprintf` and `fclose`;
- WP1151, WP1153, and WP1155 explicitly called `fflush` before `fclose`, and
  their first diagnostic records were never observed on physical hardware.

## Decision

WP1157 writes all early engine, parse, settings, and exception records to the
existing WP1143 root trace using `fprintf` followed directly by `fclose`. It
does not call `fflush` on a file stream and does not contain the WP942 path.

WP1158 v1.93 packages that exact image for physical testing. It remains a
single-player-first update package, contains all four owner-provided branding
assets, and contains no Bethesda game data.

## Evidence boundary

RPCS3 accepted the exact image at
`reports/runtime/wp1157-fclose-only-rpcs3-0001`: renderer handoff, engine
entry/loop, Morrowind.esm loading, and the full close-only root sequence were
observed with no fatal lines. This is emulator evidence only. Main-menu and
world visibility on physical PS3 remain open until WP1158 is tested.
