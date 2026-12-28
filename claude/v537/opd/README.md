# Compact function descriptor table (5.37)

PS3 programs call C++ functions through a table of 24-byte records (`.opd`). The loader keeps the whole table in memory, 2.6 MB
in this game. Half of its records are never used through a stored address: the linker resolves those calls directly. This link
step puts the table last in the writable part of the program and leaves the unused records out.

| Program part in memory | `count536a` | `opd537b` |
| --- | ---: | ---: |
| Writable segment, bytes | 4,940,868 | 3,661,656 |
| Records | 108,223 | 54,265 |

1,310,720 bytes (1.25 MiB) more free memory on the console, for the whole session. Codex worked the method out on 5.28
(`splitscreen/perf/lab/descriptors`) and measured the same amount in RPCS3. Nothing of the game's code changes.

* `compact.py`: finds every stored address and every call, checks that each names a record, rewrites the image.
  `python -B claude/v537/opd/compact.py --audit LABEL` only analyses a finished link.
* `hook.py`: stands in for the packer of the unwind tables during the link and calls the original packer afterwards.
* `link_opd.py`: makes the link and proves it against a plain link of the same units. `run_opd.sh` calls it.

There is no switch file, because the table is part of the program. The way back is the plain link of the same units.
Numbers that only look like addresses (sound samples, Unicode tables, powers of ten) are listed by name in `compact.py`. A new
layout can turn up another one: the link then stops and names it.

`full537h` was the first link whose plain twin (`full537g`) has its table of far jumps more than 32 KB from the TOC pointer. The
linker then uses `addis r12,r2,HIGH; ld r12,LOW(r12); mtctr r12; bctr` in place of the three-instruction form. The check stopped at
it ("Unverified branch"). It now verifies that form too, the same way: the slot must lie in `.branch_lt` and hold the called function's
address. The proof wants a link made with the same tool version, so the link was made again as `full537i`.
