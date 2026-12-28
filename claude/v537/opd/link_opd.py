"""A link of claude/v537/links/link537.py with a compact function descriptor table (5.37), and its proof (WSL).

  python3 -B claude/v537/opd/link_opd.py LABEL CONTROL KIND:FOLDER ...     link with the units, then compare with CONTROL
  python3 -B claude/v537/opd/link_opd.py LABEL CONTROL --check KIND:FOLDER ...

CONTROL is the label of a plain link of exactly the same units. The table of 24-byte function descriptors moves behind the
thread data to the end of the writable segment; entries that no stored address names are left out there. No instruction of the
game changes but the five that build the start-up pointer. Method, checks and the layout are Codex's (splitscreen/perf/lab/
descriptors, 5.28); this file only drops the pins to that link.
"""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import struct
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / 'claude/v537/links'), str(ROOT / 'splitscreen/perf')]
import link537
from memory import trim
from compact import DIAG, PREFIX, EW, EH, sha, require, Image, page, plan

ORIGINAL, STOCK = trim.script, trim.private_script
HOOK = HERE / 'hook.py'
LAYOUT = '366d041b2b9e3a06b6826974fb58d82216d4118191c5dc969e9c9fe61deb2b6b'


def script():
    """The linker script with the table behind .tbss; .branch_lt keeps its offset within the TOC alignment."""
    control = ORIGINAL()
    require(sha(control) == LAYOUT, 'Unexpected linker script')
    lines = control.splitlines(keepends=True)
    opd, = [s for s in lines if s.lstrip().startswith(b'.opd\t')]
    tls, = [s for s in lines if s.lstrip().startswith(b'.tbss\t')]
    require(lines.index(opd) < lines.index(tls) and b' : hdr_data : hdr_tls' in tls, 'Unknown link order')
    text = control.replace(opd, b'\t. = ALIGN(256) + 64;\n')
    return text.replace(tls, tls + b'\t. = ALIGN(64K);\n' + opd.rstrip() + b' : hdr_data\n')


def private(folder, meta):
    STOCK(folder, meta)
    u = meta['unwind_store']
    require(u['linker_script_sha256'] == sha(script()) and u['packer_sha256'] == EW and Path(u['packer']).resolve() == EH
            and sha(EH.read_bytes()) == EW, 'Unknown packing path')
    u.update(packer=str(HOOK), packer_sha256=sha(HOOK.read_bytes()))


def read(path):
    return json.loads(path.read_bytes())


def startup(image):
    """The start-up code builds a pointer to the last of the seven pinned entries."""
    v = image.lo + 6 * 24
    entry = image.desc(v)[0]
    require(v < 2**32 and [image.word(entry + i) for i in range(44, 64, 4)] == [
        0x38400000, 0x64420000, 0x784207c6, 0x64420000 | (v >> 16), 0x60420000 | (v & 65535)], 'Unexpected start-up code')


def headers(raw):
    require(raw[:8] == b'SCE\0\0\0\0\2', 'Unknown signed image')
    elf, phoff = struct.unpack_from('>QQ', raw, 48)
    require((elf, phoff) == (0x90, 0xd0), 'Unexpected signed header layout')
    h = struct.unpack_from('>16sHHIQQQIHHHHHH', raw, elf)
    require(h[0][:7] == b'\x7fELF\x02\x02\x01' and h[1:4] == (2, 21, 1) and h[5] == 64 and h[7:12] == (1, 64, 56, 8, 64),
            'Unexpected signed ELF')
    return h[4], [struct.unpack_from('>IIQQQQQQ', raw, phoff + i * 56) for i in range(8)]


def signed_layout(before, after, old, new, limit, savings):
    entry, a = headers(before)
    moved, b = headers(after)
    require(entry == old.entry == new.entry == moved, 'Entry point changed in the signed image')
    for i in (0, 2, 3, 4, 6, 7):
        require(a[i] == b[i], 'Another signed segment changed')
    for seg, img, n in ((a, old, old.writable[6]), (b, new, limit)):
        p = img.writable
        require(seg[1] == (*p[:5], n, n, p[7]), 'Wrong signed segment size or place')
        tls = seg[5]
        require(tls == img.segments[5] and tls[0] == 7 and p[3] <= tls[3] and tls[3] + tls[5] <= p[3] + n, 'Wrong TLS segment')
    require(b[5][3] + b[5][6] <= new.lo, 'Thread data overlaps the table')
    total = lambda parts: sum(page(p[6]) for p in parts if p[0] == 1)
    require(total(a) - total(b) == savings, 'Different signed size')


def header(folder):
    with (folder / 'EBOOT.BIN').open('rb') as f:
        return f.read(4096)


def got_read(img, ins):
    """ld r9,D(r2): the slot it reads, from the start of the GOT, and the value there."""
    require(ins & 0xffff0003 == 0xe9220000, 'Unexpected changed instruction')
    addr = img.toc + ((ins & 0xffff) ^ 0x8000) - 0x8000
    at = img.offset('.got', addr, 8)
    return addr - img.tab['.got'][3], struct.unpack_from('>Q', img.buf, at)[0]


def exception_tables(before, after, old, new, move):
    """Both unwind files are the same but for the C++ personality pointer, the checksum and moved GOT reads in the probes."""
    require(before[:8] == b'CLEH\0\0\0\1' and len(before) == len(after), 'Different unwind files')
    offset, size, count = struct.unpack_from('>III', before, 48)
    require((size, count) == (64, 2) and struct.unpack_from('>4H', before, 88) == (0, 32, 32, 32), 'Unexpected directory')
    record = offset + 32
    require(before[record + 9:record + 14] == b'zPLR\0' and before[record + 18] == 3, 'Unexpected personality encoding')
    pointer = record + 19
    original, = struct.unpack_from('>I', before, pointer)
    old.desc(original)
    expected = bytearray(before)
    struct.pack_into('>I', expected, pointer, move[new.lo + (original - old.lo)])
    expected[116:120] = after[116:120]   # the checksum covers the pointer
    probes, n = struct.unpack_from('>II', before, 60)
    require(n == 64 and probes == offset + size, 'Unexpected probes')
    moved = 0
    for pos in range(probes, probes + 8 * n, 8):
        pc, ins = struct.unpack_from('>II', before, pos)
        new_pc, new_ins = struct.unpack_from('>II', after, pos)
        require(new_pc == pc and old.word(pc) == ins and new.word(pc) == new_ins, 'Incorrect code probe')
        if ins != new_ins:
            require(got_read(old, ins) == got_read(new, new_ins), 'A probe reads something else')
            struct.pack_into('>I', expected, pos + 4, new_ins)
            moved += 1
    require(expected == after, 'The unwind data changed')
    return moved


def compare(label, control):
    base, folder = DIAG / (PREFIX + control), DIAG / (PREFIX + label)
    ref, info, audit = read(base / 'result.json'), read(folder / 'result.json'), read(folder / 'descriptor-audit.json')
    require(sha((base / 'game.elf').read_bytes()) == ref['candidate_raw_sha256'], 'Changed control image')
    require(sha((folder / 'game.elf').read_bytes()) == info['candidate_raw_sha256'] == audit['raw_sha256'], 'Changed image')
    u = info['unwind_store']
    require(u['linker_script_sha256'] == sha(script()) and u['packer_sha256'] == audit['hook_sha256'] == sha(HOOK.read_bytes())
            and u['fdes'] == audit['fdes'] == ref['unwind_store']['fdes']
            and audit['transform_sha256'] == sha((HERE / 'compact.py').read_bytes()), 'Different tools')
    require(sha((folder / 'eh-tables.bin').read_bytes()) == u['file_sha256'] == audit['unwind_sha256']
            and sha((folder / 'EBOOT.BIN').read_bytes()) == info['eboot_sha256'] != ref['eboot_sha256'], 'Changed signed file')
    allowed = {'allocator_object', 'candidate_raw_sha256', 'candidate_linked_sha256', 'eboot_sha256', 'eboot_bytes', 'unwind_store'}
    differ = {k for k in ref.keys() | info.keys() if ref.get(k) != info.get(k)}
    require(differ <= allowed and ref['allocator_object']['sha256'] == info['allocator_object']['sha256'],
            f'Other link inputs: {sorted(differ - allowed)}')
    old, new = Image((base / 'game.elf').read_bytes()), Image((folder / 'game.elf').read_bytes())
    startup(old)
    startup(new)
    oldrefs, _, original = plan(old)
    newrefs, move, result = plan(new)
    require(all(result[k] == audit[k] for k in result), 'The audit cannot be repeated')
    # 'far' and 'long' are the same jump through .branch_lt; which one it is depends on where the linker put that table.
    calls = lambda counts: {**counts, 'long': counts.get('long', 0) + counts.get('far', 0), 'far': 0}
    require(original['references'] == audit['references'] and calls(original['resolved_calls']) == calls(audit['resolved_calls']), 'Other calls')
    require(new.size == old.size and old.entry == new.entry, 'Different entry or size')
    normal = lambda img, refs: {(n, v - img.tab[n][3]): d - img.lo for v, (n, d) in refs.items()}
    require(normal(old, oldrefs) == normal(new, newrefs), 'A stored address names another function')
    require(new.part('.tdata') == old.part('.tdata') and new.segments[5][5:] == old.segments[5][5:], 'Changed thread data')
    require(all(new.desc(new.lo + i)[::2] == old.desc(old.lo + i)[::2] for i in range(0, old.size, 24)), 'Changed function entry')
    actual = new.writable[6] - result['table_bytes_removed']
    require(actual == audit['segment_after'] and actual > 0, 'Wrong segment size')
    saved = page(old.writable[6]) - page(actual)
    require(saved >= 1048576, 'Less than 1 MiB saved')
    signed_layout(header(base), header(folder), old, new, actual, saved)
    moved = exception_tables((base / 'eh-tables.bin').read_bytes(), (folder / 'eh-tables.bin').read_bytes(), old, new, move)
    return dict(control=control, link=label, writable_before=old.writable[6], writable_after=actual, bytes_saved=saved,
                entries=result['entries'], kept=result['kept'], pointers=result['typed_pointers'], moved_probe_reads=moved)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('control')
    cli.add_argument('units', nargs='*')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_intermixed_args()
    units = [(kind, DIAG / name) for kind, name in (item.split(':') for item in args.units)]
    with patch.multiple(trim, script=script, private_script=private), \
            patch.dict(os.environ, P537_DESCRIPTORS=args.label, OPENMW_PS3_KEEP_RAW='1'):
        if not args.check:
            link537.link(args.label, units, None)
        link537.check(args.label, units, None)
    print(json.dumps(compare(args.label, args.control), indent=1))


if __name__ == '__main__':
    assert __debug__
    main()
