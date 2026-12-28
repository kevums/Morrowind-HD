"""Host test of build437.py's lookup against 5.35's:  python3 -B claude/v536/bridge/host_test.py [FRAMES] [SEEDS]   (WSL)

Both versions of ensureGeometry are cut from the sources and run side by side on random windows; every handle must hold the
vertices asked for, none may leak or be released twice, and the index must agree with the entries after every frame.
Broken versions of the index and of the lookup must be caught.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import build437 as unit   # noqa: E402

DIAG = ROOT / 'openmw-ps3/artifacts/diagnostics'
SNAPSHOT = DIAG / 'wp1522-equipment-update-objects-v2/source/platform/ps3/renderer/SmallVertexSnapshot.hpp'
BROKEN = {
    'no eviction drop': ('known.drop(taken.entry);', ''),
    'never given back': ('index.giveBack(entry);', ';'),
    'no expiry': ('known.keys[i] == nullptr || mGeometry[i].array.valid()', 'true'),
    'expired kept in the index': ('                known.drop(i);\n', '                known.keys[i] = nullptr;\n'),
    'stale array accepted': ('const bool same = entry.array.get() == array;', 'const bool same = true;'),
    'count ignored': ('if (same && entry.vertexCount == vertexCount && entry.flipV == flipV', 'if (same && entry.flipV == flipV'),
    'flip ignored': ('if (same && entry.vertexCount == vertexCount && entry.flipV == flipV', 'if (same && entry.vertexCount == vertexCount'),
    'change ignored': ('if (same && entry.vertexCount == vertexCount && entry.flipV == flipV\n'
                       '                    && (entry.modifiedCount == modifiedCount || entry.snapshot.matches(vertices, vertexCount)))',
                       'if (same && entry.vertexCount == vertexCount && entry.flipV == flipV)'),
    'handle leaked on change': ('                known.drop(at);\n                mBackend->releaseGeometry(entry.handle);\n', '                known.drop(at);\n'),
    'no shift on erase': ('if (!stays)', 'if (false)'),
    'wrong shift on erase': ('(at > hole && at <= i) : (at > hole || at <= i)', '(at >= hole && at <= i) : (at > hole && at <= i)'),
    'not put': ('known.put(array,', 'if (false) known.put(array,'),
}


def between(text, a, b):
    i = text.index(a)
    return text[i:text.index(b, i)]


def program(new, entries):
    old = (DIAG / unit.PARENT / 'OsgMyGuiBridge.cpp').read_text(encoding='utf-8')
    end = '    namespace\n    {\n        // Claude UI texture cache'
    batch = '    namespace\n    {\n        struct UiBatch535'
    text = (HERE / 'mock.cpp.in').read_text(encoding='utf-8')
    index = between(new, '        // Claude v5.36: which entry of mGeometry', '    }\n\n    OsgMyGuiBridge::~OsgMyGuiBridge()')
    for name, body in dict(SNAPSHOT=SNAPSHOT.read_text().replace('#pragma once', ''),
                           CHANNEL='inline ' + between(old, '        float channel(', '        // Claude v4: where').strip(),
                           OLD=between(old, batch, end), INDEX=index, NEW=between(new, batch, end)).items():
        text = unit.once(text, f'@{name}@', body)
    # The same load as 640 entries in 2048 buckets, so that keys collide in the small versions too.
    buckets = 32
    while buckets <= entries * 3:
        buckets *= 2
    text = unit.once(text, 'Buckets = 2048;', f'Buckets = {buckets};')
    return text.replace('ENTRIES', str(entries))


def run(folder, name, text, frames, seeds, must_fail=False):
    source, exe = folder / f'{name}.cpp', folder / name
    source.write_text(text)
    subprocess.run(['g++', '-std=c++20', '-O1', '-g', '-w', '-D_GLIBCXX_ASSERTIONS', '-fsanitize=address,undefined', str(source), '-o', str(exe)], check=True)
    for seed in seeds:
        try:
            done = subprocess.run([str(exe), str(frames), str(seed)], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
            bad = done.returncode != 0
        except subprocess.TimeoutExpired:
            bad = True
        if bad != must_fail and not must_fail:
            raise SystemExit(f'{name} seed {seed}: {done.stdout[-3000:]}')
        if must_fail and bad:
            return True
        if not must_fail:
            print(done.stdout.strip(), flush=True)
    return not must_fail


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seeds = range(1, 1 + (int(sys.argv[2]) if len(sys.argv) > 2 else 4))
    new = unit.edited((DIAG / unit.PARENT / 'OsgMyGuiBridge.cpp').read_text(encoding='utf-8'))
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        with ThreadPoolExecutor(6) as pool:
            jobs = [pool.submit(run, folder, f'n{n}', program(new, n), frames if n < 100 else frames // 10, seeds) for n in (7, 40, 640)]
            [j.result() for j in jobs]
            broken = {}
            for k, (name, (a, b)) in enumerate(BROKEN.items()):
                broken[name] = pool.submit(run, folder, f'b{k}', program(unit.once(new, a, b), 40), frames, seeds, True)
            missed = [name for name, j in broken.items() if not j.result()]
    if missed:
        raise SystemExit(f'not caught: {missed}')
    print(f'PASS, {len(BROKEN)} broken versions caught')


if __name__ == '__main__':
    main()
