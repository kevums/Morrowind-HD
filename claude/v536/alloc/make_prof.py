"""A measuring allocator: 5.35's slab.cpp built with owner sampling, plus openmwPs3MemoryMark (WSL).
Usage: python3 -B make_prof.py NAME   -> claude/v536/alloc/NAME/{slab.cpp,LargeBufferAllocator.cpp.obj,allocator-build.json}
Never for a package: the tables take about 7 MiB of the kernel's memory."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
ROOT = WORK / 'openmw-ps3'
SHIPPED = WORK / 'claude/v456/alloc/build-504-v515interpb'

MARK = r'''
#ifdef OPENMW_PS3_ALLOC_PROFILE
// Claude v5.36, measuring builds only: core.ps3Mark(text). Totals, size classes and holders at this moment, on the
// caller's thread (the main thread's own periodic dumps stay away meanwhile).
extern "C" void openmwPs3MemoryMark(const char* text)
{
    using OpenMWPS3::Diagnostic::SessionLog;
    while (Profile::dumping.test_and_set(std::memory_order_acquire)) sysUsleep(500);
    const auto s = slab.stats();
    const auto p = pool.stats();
    const struct mallinfo libc = __real_mallinfo();
    std::size_t available = 0;
    Pages::available(available);
    char name[64];
    std::snprintf(name, sizeof(name), "%s", text ? text : "");
    // a: kernel free, b: arena, c: live objects, d: page buffers (live and idle)
    SessionLog::event("memory_mark", name, available, s.backedBytes, s.liveBytes, p.live + p.idle);
    SessionLog::event("memory_mark_more", name, s.spanBytes, static_cast<std::uint64_t>(libc.arena),
        static_cast<std::uint64_t>(libc.uordblks), p.live);
    census(6);
    Profile::owners(6);
    Profile::tinyOwners(6, 0, "small_owners", "small_owner", 400);
    SessionLog::event("memory_mark_end", name, 0, 0, 0, 0);
    Profile::dumping.clear(std::memory_order_release);
}
#endif
'''


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def main(name):
    out = HERE / name
    assert not out.exists(), out
    meta = json.loads((SHIPPED / 'allocator-build.json').read_bytes())
    raw = (SHIPPED / 'slab.cpp').read_bytes()
    assert sha256(raw).hexdigest() == meta['candidate_source_sha256']
    text = raw.decode()
    assert '\r\n' not in text
    text = once(text, 'std::atomic<std::uint32_t> tinyUntracked {0};\n',
                'std::atomic<std::uint32_t> tinyUntracked {0};\nstd::atomic_flag dumping = ATOMIC_FLAG_INIT;\n')
    text = once(text, '    if (calls % 32 == 16) Profile::owners(1);\n    if (calls % 64 == 40 || dropped)\n    {\n',
                '    if (calls % 64 == 40 && !Profile::dumping.test_and_set(std::memory_order_acquire))\n    {\n'
                '        Profile::owners(1);\n')
    text = once(text, '''        Profile::tinyOwners(dropped ? 2 : 1, 16, "tiny_owners", "tiny_owner", 60);\n''',
                '        Profile::dumping.clear(std::memory_order_release);\n')
    text = once(text, '\n#ifdef OPENMW_PS3_ALLOC_PROFILE\n// The operator new wrappers pass CALLER on',
                MARK + '\n#ifdef OPENMW_PS3_ALLOC_PROFILE\n// The operator new wrappers pass CALLER on')
    out.mkdir()
    (out / 'slab.cpp').write_text(text, newline='\n')
    command = [sys.executable, '-B', 'tools/claude_build_allocator.py', '--source', out / 'slab.cpp', '--output', out,
               '-D', 'OPENMW_PS3_ALLOC_PROFILE=1']
    for wrap in meta['extra_wraps']:
        command += ['--extra-wrap', wrap]
    for header, value in meta['headers'].items():
        assert sha256(Path(header).read_bytes()).hexdigest() == value, header
        command += ['--header', header]
    subprocess.run(command, cwd=ROOT, check=True)
    made = json.loads((out / 'allocator-build.json').read_bytes())
    assert made['extra_wraps'] == meta['extra_wraps'] and made['headers'] == meta['headers']
    made['unwind_store'] = meta['unwind_store']
    (out / 'allocator-build.json').write_text(json.dumps(made, indent=2) + '\n')
    print('built', out)


if __name__ == '__main__':
    main(sys.argv[1])
