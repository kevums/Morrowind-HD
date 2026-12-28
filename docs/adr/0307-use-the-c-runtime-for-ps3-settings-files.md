# ADR 0307: Use the C runtime for PS3 settings files

## Status

Accepted for the WP1147 implementation and WP1148 v1.88 hardware gate.

## Context

WP1146 v1.87 installed the intended EBOOT and title metadata but still went black
and returned to XMB. The copied installed EBOOT is byte-identical to the packaged
EBOOT for its full packaged length and differs only by 32 trailing zero bytes.
The supplied `wp951` parse and exception files are byte-identical to the WP1144
files, so they are stale and do not identify the current failure.

The physical WP1144 trace already proved that C `fopen` can read the exact
installed `defaults.bin` at 61,004 bytes. WP1145 forced that same installed path,
but `SettingsFileParser` then reopened it with `std::ifstream`. RPCS3 accepts that
C++ stream path; physical hardware has not proved it.

## Decision

On PSL1GHT, read settings files with `fopen`, `fseek`, `ftell`, and `fread`, then
parse the resulting memory buffer through `std::istringstream`. Keep the existing
`std::ifstream` implementation on other platforms.

Stamp build 1147 at the earliest game-shell entry and reuse trace filenames that
physical hardware has already demonstrated it can overwrite:

- `openmw_ps3_wp951_parse_options_trace.txt`
- `openmw_ps3_wp951_exception.txt`
- `openmw_ps3_wp665_combined_load.txt`

The recycled files carry schema 2 and build 1147 identity. The combined trace
records C-open, byte-count, memory-stream, parser, and settings-path stages.

## Consequences

The next physical run can distinguish the new executable even if creation of new
files in `/dev_hdd0/tmp` is unreliable. It also tests the only known difference
between the successful physical pre-read and the unobserved parser read.

RPCS3 remains implementation evidence only. A successful emulator run does not
prove a physical single-player menu or visible world. TES3MP remains excluded
from this image while base single-player is the active gate.
