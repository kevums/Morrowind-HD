import sys, os, json, struct, mmap, hashlib
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
def inspect(link):
    folder = os.path.join(DIAG, link)
    info = json.load(open(os.path.join(folder, 'result.json'), 'r', encoding='utf-8'))
    unwind = info['unwind_store']
    with open(os.path.join(folder, 'game.elf'), 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        raw_ok = hashlib.sha256(data).hexdigest() == info['candidate_raw_sha256']
        hdr = struct.unpack_from('>16sHHIQQQIHHHHHH', data)
        assert hdr[0][:6] == b'\x7fELF\x02\x02'
        ph = [struct.unpack_from('>IIQQQQQQ', data, hdr[5] + i*56) for i in range(hdr[10])]
        loads = [p for p in ph if p[0] == 1 and p[6]]
        sections = [struct.unpack_from('>IIQQQQIIQQ', data, hdr[6] + i*64) for i in range(hdr[12])]
        def name(strings, offset):
            pos = strings[4] + offset
            return data[pos:data.find(b'\0', pos)]
        by_name = {name(sections[hdr[13]], s[0]): s for s in sections}
        sizes = [p[6] for p in loads]
        filesz = [p[5] for p in loads]
        flags = [hex(p[1]) for p in loads]
        raw0 = sizes[0]
        sizes[0] -= unwind['removed_bytes']
        sec = {k.decode(): by_name[k][5] for k in (b'.text', b'.rodata', b'.data', b'.bss', b'.eh_frame', b'.gcc_except_table', b'.toc', b'.toc1', b'.opd', b'.got', b'.ctors', b'.tbss', b'.tdata', b'.sbss', b'.sdata') if k in by_name}
        iana = b'IANAports' in data  # crude symbol presence
        return dict(link=link, raw_sha_ok=raw_ok, eboot_bytes=info['eboot_bytes'], elf_bytes=len(data),
                    eh_tables_bytes=unwind['file_bytes'], removed_bytes=unwind['removed_bytes'], fdes=unwind['fdes'],
                    text_segment_bytes=unwind['text_segment_bytes'], load_flags=flags, load_memsz_raw0=raw0,
                    load_filesz=filesz, load_bytes=sizes, total_bytes=sum(sizes),
                    rounded_64k_bytes=sum((n + 65535) & ~65535 for n in sizes), sections=sec, iana_symbol=iana,
                    linker_script_sha256=unwind['linker_script_sha256'])
out = {}
for link in sys.argv[1:]:
    r = inspect(link)
    out[link] = r
    print(json.dumps(r, indent=1))
json.dump(out, open('elfsize.json', 'w'), indent=1)
