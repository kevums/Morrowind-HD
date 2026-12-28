# WP-410 bounded Cell FFmpeg media-runtime certificate

Status: signed source, host contract, PPU footprint, and RPCS3 runtime passed;
OpenMW FFmpeg discovery passed; engine playback and hardware performance gates
remain open

## Pinned input and legal profile

| Input | Bytes | Identity |
|---|---:|---|
| FFmpeg 6.1.6 source archive | 10,497,884 | SHA-256 `d4fcb164028dd3beee5d92c0ac72e46aac6973c75ea12dc14de07bf8f407370a`; SHA-512 `3fdc98fb582d8ffc537848277e603917920d300a91b095a87190f89d8a6ba6f0d3e6a76172393662a38a26a58b42da0bd4843c2bd3d990ebf136b7b7084d5864` |
| Bounded-transform overlay | 2,609 | SHA-256 `20c26bf8e940e3bdeca0c8ff056d3a1808fc02c392e0c657cb4b863ee1f30983` |
| Contract implementation | 22,803 | SHA-256 `1811a2577941f1d5a33cdde56e4b2c458c2a69f806f72d5d3969f3b48d5b01e0` |
| Contract header | 1,002 | SHA-256 `0b3b47107e6cfa6c46584332ac79eb4d4ae05eb401c6f9b35725ca3628219987` |

The detached signature passes against the official FFmpeg release key with
fingerprint `FCF986EA15E6E293A5644F10B4322F04D67658D8`. The selected configuration
reports LGPL 2.1 or later and does not enable GPL or nonfree components. This
is a technical configuration record, not legal advice; distribution still
must retain the applicable license, notices, source/patch availability, and
static-link relinking obligations.

## Legal GOTY media inventory

| Class | Files | Bytes | Observed format |
|---|---:|---:|---|
| MP3 | 6,465 | 175,398,243 | Music and sound/voice; representative files are 44.1 kHz stereo and mono |
| WAV | 709 | 63,937,570 | 708 mono and one stereo PCM S16LE; 11.025, 22.05, or 44.1 kHz |
| Bink | 10 | 104,052,336 | Binkvideo 640x480 at 30 fps plus 44.1 kHz stereo Bink DCT audio |

All ten Bink files and every WAV `fmt` chunk were inventoried. The test uses
one owned file from each class. Their payloads remain outside Git and are
copied only to the ignored RPCS3 stage.

| External fixture | Bytes | SHA-256 |
|---|---:|---|
| `Video/bm_werewolf2.bik` | 2,727,204 | `ec22a3a97fda2ede6411b6b45f0e08673ff8845bc9f2d70dcd8ab3822ac0483b` |
| `Sound/Vo/a/f/Atk_AF001.mp3` | 17,137 | `bbdc5ada7d978b76b460f3c844abf35b8482ec3dceabbce01d16e5936ad31503` |
| `Sound/Fx/bm_pipe00.wav` | 31,844 | `972ac443d8160b5c1794d1b67372ac70381b32658a8e4b8df60766ad593c42f8` |

## Bounded static profile

The host and PPU builds contain only `avcodec`, `avformat`, `avutil`,
`swscale`, and `swresample`; Bink, Bink DCT audio, fixed-point MP3, and PCM
S16LE decoders; Bink, MP3, and WAV demuxers; and the MPEG audio parser. They
disable programs, docs, networking and protocols, avdevice, avfilter,
postproc, assembly, threads, runtime CPU detection, iconv, symbol versioning,
and autodetection. The PPU build is static, Cell-targeted, big-endian, and uses
`-O2`, function/data sections, and link garbage collection.

The overlay caps libavutil transforms at 2,048 points and rejects larger
requests with `EINVAL`. Bink DCT audio needs this exact ceiling because its
1,024-point inverse DCT internally creates a 2,048-point RDFT. The rejected
1,024-point prototype failed `avcodec_open2` on the representative Bink file.

| PPU contract footprint | Unbounded prototype | Accepted bounded build |
|---|---:|---:|
| Text | not retained | 1,564,621 |
| Data | not retained | 31,600 |
| BSS | 17,330,936 | 569,168 |
| Total text + data + BSS | not retained | 2,165,389 |

The BSS reduction is 16,761,768 bytes (96.716%). The workflow enforces a
1 MiB maximum BSS for this isolated contract.

An `-Os` build triggered a GCC 13.2.0 Cell internal compiler error in
`rs6000_savres_routine_name`; the accepted build uses `-O2`. An early PPU link
without explicit `rt` aborted before `main` with `CELL_ESRCH` during lazy lock
acquisition. Linking `rt` before `lv2` ensures newlib's metalock constructor
precedes librt's path constructor; the accepted RPCS3 run passes.

## Runtime contract

The contract uses callback-backed AVIO, explicitly rejects a transform above
2,048, decodes and bicubic-scales the first 30 Bink video frames to RGBA,
decodes/resamples 128 Bink audio frames, and completely decodes the small MP3
and WAV fixtures. Audio must have at least 1% nonzero samples and an absolute
sample sum at least as large as its sample count.

| Result | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Passed / API errors | yes / 0 | yes / 0 |
| Semantic hash | `04ec2db3328675a9` | `04ec2db3328675a9` |
| Bytes read | 2,246,169 | 2,246,169 |
| Bink video | 30 frames at 640x480 | 30 frames at 640x480 |
| Video hash | `039eb85b12c4f215` | `039eb85b12c4f215` |
| Bink audio samples / nonzero | 491,520 / 491,372 | 491,520 / 491,372 |
| Bink audio absolute sum | 2,905,978,865 | 2,905,978,818 |
| Bink audio hash | `2b8b3e75767665f5` | `500dbef8144a40b7` |
| MP3 samples / nonzero / absolute sum | 94,464 / 93,629 / 235,015,222 | same |
| MP3 hash | `d46a2d885366594c` | `d46a2d885366594c` |
| WAV samples / nonzero / absolute sum | 15,872 / 15,592 / 91,633,870 | same |
| WAV hash | `1217ac29bcbf2452` | `1217ac29bcbf2452` |

The 47-unit Bink absolute-sum difference is across a 2.906-billion aggregate;
sample and nonzero counts are identical. Bink audio uses floating-point DCT,
so the hash is diagnostic rather than an exact cross-architecture gate. The
fixed-point MP3 and PCM WAV outputs are exact.

## Observed build artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libavformat.a` | 480,432 | `e94942eae9170387c9ee500cc6d4ff86c55d546852eafb783da169e1a4513ecc` |
| Host `libavcodec.a` | 623,658 | `3b0781db2032d5201e8f6b88ee39e06febe5734a89a9672ab6f158b7c21d0e03` |
| Host `libavutil.a` | 1,076,070 | `a49ed80ebfdd3f1c051af87d97caffe2d0681ec8530f91acc49a5f2151261c6c` |
| Host `libswscale.a` | 622,616 | `53bb35665ff5e46adbd98e89c8001f7eceb11de60441ac709b93b22c3a0c3a7e` |
| Host `libswresample.a` | 157,214 | `909862fcad1cb2c0e9f3429a6aaa32d51630172c41ad0a797adeda585efebf59` |
| Host contract | 1,438,624 | `184b7744f3dfea1c723d3d4b87934b8829d26066b874dfa5ece9490d26c6368c` |
| PPU `libavformat.a` | 561,864 | `5cfc58a4ad29537c46db55d45beedfdf1ed58038c14975f0058955852cf6e318` |
| PPU `libavcodec.a` | 692,778 | `8418de4b6dd6a887b6f8b855b6ea9eb2ad9b9e33e10172704bb2729f72602409` |
| PPU `libavutil.a` | 1,206,526 | `f6d71ccb39aa63ac4e6d2c2b3995a3109d70f63d345f0e732dcb2a96090249af` |
| PPU `libswscale.a` | 725,368 | `b362546ad2551808b43e4064beefe63f121150945f4d366bac7d449526167dca` |
| PPU `libswresample.a` | 187,102 | `c9a3d0e935d5b92043aece7ee337b88b3db50e0b991314fbdcedec07b5255769` |
| Unstripped PPU contract ELF | 4,044,696 | `6634d16d9d4c6a8fc9fab1805bfefbbe3949bf4dc969b3ccd94a5eefdf903194` |
| Packaged linked ELF | 1,710,336 | `e01cdec43d3f01716bb2489d3f947074f77fe8760738360e2d925604e64f6a15` |
| EBOOT | 679,616 | `b257d7efb4df1c3fd6d665e288e727eaf7ffacd919a6db789bae8f81c9d42098` |

Archive and binary hashes are observations from the final build, not
path-independent reproducibility promises. NPDRM packaging can vary while the
linked ELF and guest semantics remain unchanged.

## RPCS3 and OpenMW configure evidence

RPCS3 0.0.42-19745-2dc6cf01 completed the exact final EBOOT before the
120-second timeout and reported zero guest failures. Evidence is retained in
the ignored `reports/runtime/wp410-rpcs3-20260814-175348` directory.

| Evidence | Bytes | SHA-256 |
|---|---:|---|
| `TTY.log` | 1,569 | `0869663cae719e216119d8fc967607bfba04f3373548745c63a65a4aaabb30ab` |
| `RPCS3.log` | 331,910 | `d7296d41c959efe2e4390e8ee377ab0733abc105f9135a781bf7dfeb55936bc2` |
| `result.txt` | 344 | `c1aa92532cb21ffe2b67c9d1cf20d545ac1025da57a86d64f229fa9a10b814eb` |
| Guest result | 461 | `a70b0427380820686a4e6cdb2000ce876b30cc1f6a9010b340e275ba934e5911` |

RPCS3 records unrelated PSL1GHT/newlib startup and post-success
`CELL_ENOENT`, `CELL_EBADF`, `CELL_EINVAL`, and `CELL_ESRCH` noise. The closed
guest result and TTY contract both report success.

A real OpenMW Cell configure with exact explicit static-library and version
variables finds AVCODEC 60.31.102, AVFORMAT 60.16.100, AVUTIL 58.29.100,
SWSCALE 7.5.100, and SWRESAMPLE 4.12.100. It proceeds to the next required
dependency and stops at missing Bullet dynamics, collision, math, soft-body,
and include paths, with minimum version 2.86. WP-415 should therefore port and
profile Bullet next.

## Regression and remaining gates

- The signed-source workflow and final host FFmpeg contract pass.
- The final PPU FFmpeg contract builds and stays below its 1 MiB BSS gate.
- 14/14 host Release tests pass.
- 14/14 host ASan/UBSan tests pass.
- Established Cell C++20, Move, and pre-game targets rebuild successfully.

Reproduce the build with `scripts/test-ffmpeg-wp410.sh`, package with
`scripts/package-ffmpeg-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind ffmpeg`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: OpenMW movie/audio backend integration, full-duration or arbitrary
mod-media playback, A/V synchronization, native PS3 audio output, threaded or
SPU decoding, physical-console timing, final linked-game memory footprint,
720p/60, 1080p/30, or frame-packed 3D performance.
