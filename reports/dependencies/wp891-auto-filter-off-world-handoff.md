# WP-891 automatic filter-off visible-world handoff

A post-package trace audit found that WP-890 v1.70 was an automatic diagnostic
that selected CRT, contrary to its manual/filter-off hardware instructions.
WP-891 retires that ambiguous candidate.

The v1.71 automation changes only TES3MP selection and leaves the presentation
filter OFF. Its self-identifying generated-world package requires no base and
contains no Bethesda or third-party content. The raw inventory passes at 361
files and 64 directories.

Both the corrected diagnostic stage and exact final-package stage pass the
static PPU-interpreter RPCS3 gate. The final trace records DualShock profile 0,
TES3MP session 1, 720p60 display profile 0, presentation filter 0, generated
cell activation, one world draw, 116 geometry uploads, four ordered presentation
stages, post-session survival, and zero fatal lines.

The final generated-content, renderer-handoff, packaging, and historical-
evidence regression slice passes 88 Python tests with zero failures.

RPCS3 cannot establish whether that image reaches a physical PS3 display.
Kevin has not yet seen any in-game geometry on hardware, so the exact v1.71
package is ready for one clean automatic launch and no hardware success is
claimed yet.
