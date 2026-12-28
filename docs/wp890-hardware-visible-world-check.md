# WP-890 v1.70 retired hardware candidate

Do not use WP-890 v1.70 for the first visible-world hardware check. It is
superseded by WP-891 v1.71 and retained only as historical evidence.

The v1.70 payload and its two RPCS3 world-presentation passes were valid, but a
post-package trace audit found that its EBOOT was built with diagnostic pre-game
automation enabled. It automatically selected TES3MP, changed the presentation
filter from OFF to CRT, and started the engine. The original instructions
incorrectly described a manual, filter-off launch. That mismatch makes v1.70 a
poor physical scanout discriminator even though its generated world path passed
RPCS3.

Use `docs/wp891-hardware-auto-visible-world-check.md` and its exact v1.71
package instead. WP-891 is explicitly titled as an automatic diagnostic and
retains `presentation_filter=0` in both its diagnostic-stage and exact
final-package RPCS3 traces.
