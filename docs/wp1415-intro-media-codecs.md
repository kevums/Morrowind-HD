# WP1415: Bounded intro-movie audio support

The owned `Video/mw_intro.bik` uses 640x480 Bink video and 44.1 kHz stereo
Bink RDFT audio. It contains 1,678 video frames over 57.5 seconds. The FFmpeg
libraries currently linked into WP1414 enable Bink DCT audio but omit RDFT.
Their transform guard also rejects the intro's required 4,096-point inverse
RDFT. Correcting the missing filename and VFS mapping alone would not restore
the movie's audio.

## Candidate change

WP1415 adds the existing `binkaudio_rdft` decoder to an isolated FFmpeg 6.1.6
build. One source change permits exactly a 4,096-point **inverse float RDFT**.
That operation uses a 2,048-point FFT internally. The original FFT table limit
remains 2,048; no larger table family is restored. Forward RDFT at 4,096,
double/int32 RDFT at 4,096, FFT at 4,096, and inverse RDFT at 8,192 remain
rejected with EINVAL.

The candidate shares immutable source storage with the original 8,173-file
source tree. The edited `libavutil/tx.c` hardlink is broken before writing.
All original source files and the five archived libraries bound by the WP1413
native audit remain unchanged. Host and PPU builds retain the existing
thread/network/assembly restrictions and pass the native TOC audit.

The summed BSS of each library's archive members is unchanged:

| Library | Baseline bytes | Candidate bytes |
| --- | ---: | ---: |
| avformat | 20 | 20 |
| avcodec | 241,598 | 241,598 |
| swscale | 33,065 | 33,065 |
| swresample | 0 | 0 |
| avutil | 47,220 | 47,220 |

These archive sums are not whole-game memory measurements. The linked PPU
probe has 1,571,189 text bytes, 34,128 data bytes and 569,168 BSS bytes. Its
processed ELF has 119 verified imports.

## Tests and limits

The probe extracts the existing FILE-backed AVIO decoder/scaler/resampler
functions. The new harness distinguishes EOF from demux errors, drains audio,
checks that same-rate conversion has no residual samples, and frees the custom
AVIO buffer. Owned media stays in private, ignored staging; no game media is
added to tracked files or a distributable package.

Two host controls reproduce the separate failures: the original profile has
no RDFT decoder; the new decoder linked with the old avutil guard fails to open
the intro audio with EINVAL. The candidate passes both. A complete host decode
produces all 1,678 intro video frames and 1,321 audio frames comprising
5,072,640 interleaved sample values. Original Bink DCT, MP3 and WAV fixture
results remain identical across both controls and the candidate.

The PPU probe runs through RPCS3's static interpreter, exits normally with
status 0, and reports no codec errors. It decodes the full intro audio through
EOF and 30 sampled video frames. Sample counts and video hashes match the host.
MP3 and WAV results match exactly. Bink audio hashes differ: the intro's total
absolute sample sum differs by 179 out of 7,724,355,161, with one fewer nonzero
sample; the DCT fixture differs by 47 with equal nonzero counts. These satisfy
the recorded aggregate floating-point consistency bounds. They are not a
bit-exact PCM or full waveform comparison.

The native run finished in 7.916 seconds. This is an offline codec probe,
not playback speed or gameplay FPS. All guest output was inspected only after
the emulator stopped. Configuration, previous logs, owner fixtures and stage
files were verified restored or unchanged, and the shared lease was released.

The first contract build stopped because its builder omitted the PSL1GHT
environment variable. Its receipt and source/tool copies remain in contract-v1.
The corrected contract-v2 is authoritative. Library builds themselves passed.

Host/PPU library sessions 41899/56175, contract-v2 session 96450, host tests
95033, and independent audit 60758 all exited 0. The native invocation returned
terminally without a session ID (exec chunk 7b913f; lease runner 15120).

**OpenMW has not yet been relinked with these libraries.** The intro fallback
and owned-video VFS mapping remain to be corrected and tested through the actual
engine. Audible output, A/V synchronization, native full-video presentation,
gamepad/keyboard skip, movie teardown under game memory pressure, and physical
PS3 compatibility remain unverified. WP1414 v2.52 remains the latest hardware
package, and the reported console freeze is not claimed fixed by this work.

The isolated libraries are under
`/home/kevums/.cache/openmw-ps3/wp1415-intro-media-v1/prefix-ppu`.
The authoritative native probe is
`artifacts/diagnostics/wp1415-intro-media-contract-v2/stage/USRDIR/EBOOT.BIN`,
SHA-256 `7eed69e9c71020c90e2eea246908337a43a0cb48d179ffb4b0a7bc8a752be260`.
The full audit is `reports/input/wp1415-native-media-audit-v1.json`.
