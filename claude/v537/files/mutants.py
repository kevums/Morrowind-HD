"""Broken versions of FileIndex.hpp and of the edits: the comparison test must notice every one. WSL: python3 -B mutants.py [ROUNDS]"""
from pathlib import Path
import resource
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import edit

OUT = Path('/tmp/claude537-files')
OUT.mkdir(exist_ok=True)
HEADER = (HERE / 'FileIndex.hpp').read_text()
SOURCE = edit.text((ROOT / 'openmw-ps3/upstream/openmw/components/vfs/manager.cpp').read_text())
BROKEN = [   # (text, broken text) in the header, or in the edited manager.cpp with a third field
    # Tried and not listed, because no caller can see them: another reserve size, reading the zero behind the path, another key for parts.
    ('if (same > fits)', 'if (same >= fits)'),
    ('if (same < fits)', 'if (same + 1 < fits)'),
    ('if (path < head(middle))', 'if (path <= head(middle))'),
    ('static_cast<unsigned char>(path[fits]) < static_cast<unsigned char>(text[n])', 'path[fits] < text[n]'),
    ('if (value < 255)\n                return value;', 'if (value < 254)\n                return value;'),
    ('if (i >= first)', 'if (i > first)'),
    ('return high << 8 | low;', 'return (high & 1) << 8 | low;'),
    ('if (mFiles.size() % Run == 0)', 'if (mFiles.size() % Run == 1)'),
    ('path.resize(same);', 'path.resize(same ? same - 1 : 0);'),
    ('for (std::size_t i = first / Run * Run; i < last; ++i)', 'for (std::size_t i = first / Run * Run; i + 1 < last; ++i)'),
    ('if (normalized.empty())', 'if (false)', 1),
    ('std::string next = normalized;', 'std::string next = normalized + "a";', 1),
    ('            compact537.parts.clear();\n            compact537.build(mIndex);', '            compact537.build(mIndex);', 1),
]


def limit():
    resource.setrlimit(resource.RLIMIT_AS, (3 << 30, 3 << 30))


missed = 0
for number, (old, new, *where) in enumerate(BROKEN, 1):
    header, source = HEADER, SOURCE
    if where:
        assert source.count(old) >= 1, old
        source = source.replace(old, new, 1)
    else:
        assert header.count(old) == 1, (header.count(old), old)
        header = header.replace(old, new)
    (OUT / 'broken.hpp').write_text(header)
    (OUT / 'broken.cpp').write_text(source.replace(edit.HEADER, str(OUT / 'broken.hpp')))
    up = ROOT / 'openmw-ps3/upstream/openmw'
    subprocess.run(['g++', '-std=c++20', '-O1', '-w', '-DCLAUDE_FILES_TEST', '-I', up, '-I', up / 'components/vfs', HERE / 'test.cpp', OUT / 'broken.cpp',
                    '-o', OUT / 'broken'], check=True)
    try:
        done = subprocess.run([OUT / 'broken', HERE / 'names.txt', sys.argv[1] if len(sys.argv) > 1 else '12'], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, preexec_fn=limit, timeout=300)
        noticed, why = done.returncode != 0, done.stdout.decode(errors='replace').strip().splitlines()[-1:]
    except subprocess.TimeoutExpired:
        noticed, why = True, ['no end']
    missed += not noticed
    print(number, 'noticed' if noticed else 'NOT NOTICED', '|', old.split('\n')[0].strip()[:70], '|', *why, flush=True)
print(len(BROKEN) - missed, 'of', len(BROKEN), 'noticed')
