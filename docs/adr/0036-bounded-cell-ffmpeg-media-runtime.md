# ADR 0036: Bounded Cell FFmpeg media runtime

- Status: accepted
- Date: 2026-08-14
- Work package: WP-410

## Context

OpenMW requires FFmpeg's `avcodec`, `avformat`, `avutil`, `swscale`, and
`swresample` APIs for music, sound, voice, and Bink video playback. The legal
GOTY data set in scope contains MP3, PCM S16LE WAV, and Bink media with
Binkvideo plus Bink DCT audio. A generic FFmpeg build carries many codecs and
facilities that this data does not use, while FFmpeg 6.1's generic transform
tables alone produced 17,330,936 bytes of BSS in the first PPU contract.

OpenMW reads media through its virtual filesystem, so a target contract also
has to prove callback-backed AVIO rather than relying on FFmpeg protocols or
host filesystem assumptions. Finally, decode success without meaningful
output is insufficient: a wrong-endian or partially stubbed port can return
frames while producing silence or invalid samples.

## Decision

Pin the signed FFmpeg 6.1.6 release and build a static, big-endian Cell PPU
profile containing only:

- `avcodec`, `avformat`, `avutil`, `swscale`, and `swresample`;
- Bink video, Bink DCT audio, fixed-point MP3, and PCM S16LE decoders;
- Bink, MP3, and WAV demuxers; and
- the MPEG audio parser.

Disable programs, documentation, networking, protocols, device/filter
libraries, assembly, threads, runtime CPU detection, iconv, symbol versioning,
and automatic dependency detection. Use custom FILE-backed AVIO in the
contract to model the OpenMW VFS boundary. Keep LGPL-only configuration and
retain the release signature, notices, source identity, build configuration,
and local overlay identity as compliance evidence.

Apply a zero-fuzz overlay that caps generic libavutil transforms at 2,048
points, removes larger transform tables and codelets, and explicitly returns
`EINVAL` for a larger request. The limit is not arbitrary: Bink's 1,024-point
inverse DCT internally requires a 2,048-point RDFT. A rejected 1,024-point
prototype showed that a lower ceiling prevents the real GOTY Bink audio stream
from opening.

Use `-O2` rather than FFmpeg's effective `-Os`: GCC 13.2.0 for Cell triggers an
internal compiler error in `rs6000_savres_routine_name` on this source at
`-Os`. Link `rt` explicitly before `lv2` so newlib's equal-priority metalock
constructor runs before librt's path constructor uses `strdup`.

The contract must reject a transform above the bound; decode and bicubic-scale
30 Bink frames to RGBA; decode and resample 128 Bink audio frames; completely
decode representative MP3 and WAV files; require non-silent audio; and emit
endian-stable semantic counts and hashes. Owned game fixtures remain external
and are copied only into ignored runtime staging.

## Consequences

The bounded PPU contract reports 1,564,621 text, 31,600 data, and 569,168 BSS
bytes. The overlay removes 16,761,768 bytes, or 96.716%, of the first
unbounded contract's BSS. Host and RPCS3 agree on the semantic hash, dimensions,
frame/sample counts, bytes read, error count, video hash, MP3 hash, and WAV
hash. The Bink floating-point audio aggregate differs by 47 sample units out
of 2,905,978,865 on the host while retaining identical sample and nonzero
counts; this is accepted cross-architecture floating-point variance.

The real Cell OpenMW configure now finds FFmpeg AVCODEC 60.31.102, AVFORMAT
60.16.100, AVUTIL 58.29.100, SWSCALE 7.5.100, and SWRESAMPLE 4.12.100. Its next
missing required dependency is Bullet 2.86 or newer.

This decision closes a bounded media decode/scale/resample correctness gate,
not final playback integration. It does not certify A/V synchronization,
complete-movie playback, arbitrary mod codecs, native audio output, engine
memory pressure, physical-console timing, or any display frame-rate target.
FFmpeg threading remains disabled until representative playback profiling
justifies a bounded PPU worker, SPU job, or native PS3 decoder path.

No physical PS3 run is required for this correctness gate. Hardware becomes
necessary for representative decode cost, audio scheduling, memory pressure,
and gameplay/frame-rate measurements.

## Revisit trigger

Re-run WP-410 if FFmpeg, compiler, toolchain, decoder set, legal game-data
inventory, VFS adapter, transform ceiling, optimization flags, link order, or
contract changes. Reopen the policy if supported mods require another codec or
larger transform, if linked-engine footprint exceeds budget, or if physical
hardware cannot meet the playback and gameplay performance gates.
