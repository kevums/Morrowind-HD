"""Old against new key reader on the PC, and broken versions that the comparison must notice. (WSL)
python3 -B claude/v536/keys/test.py [SEEDS] [--mutants [FIRST]]"""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'build'))
from control89 import PORT
from trees import OSG, ROOT
import track

UP = ROOT / 'upstream/openmw'
OUT = Path('/home/kevums/.cache/openmw-ps3/claude-v536/keys-test')
MUTANTS = [
    ('key.first = *from++;', 'key.first = *from;'),
    ('value.mW = w;', 'value.mW = value.mZ;'),
    ('value.mX = value.mY;\n', ''),
    ('std::size_t{ count } * (1 + sPs3Floats)', 'std::size_t{ count } * sPs3Floats'),
    ('mKeys.resize(count);\n            nif.read', 'mKeys.resize(count + 1);\n            nif.read'),
    ('std::min<std::size_t>(atOnce, count - first)', 'atOnce'),
    ('first += atOnce', 'first += atOnce + 1'),
    ('&mTangents[first + i].first, &mTangents[first + i].second', '&mTangents[first + i].second, &mTangents[first + i].first'),
    ('            mTangents.resize(count);\n', '            mTangents.resize(count + 1);\n'),
    ('                if constexpr (std::is_same_v<T, osg::Quat>)\n                    ps3ReadTrack(*nif, count);\n                else if', '                if'),
    ('if constexpr (sPs3Floats != 0)\n                    ps3ReadTrack', 'if constexpr (sPs3Floats > 1)\n                    ps3ReadTangentTrack'),
]


def build(new, name='test'):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'ppu-lv2.h').write_text('#pragma once\ntypedef int s32;\n')
    old = (PORT / 'components/nif/nifkey.hpp').read_text().replace('\r\n', '\n')
    strip = lambda t: t.replace('#include "exception.hpp"\n', '').replace('#include "niffile.hpp"\n', '').replace('#include "nifstream.hpp"\n', '')
    (OUT / 'old_nifkey.hpp').write_text(strip(old).replace('namespace Nif\n{\n', 'namespace NifOld\n{\nusing namespace Nif;\n', 1))
    (OUT / 'new_nifkey.hpp').write_text(strip(new))
    (OUT / 'stub.cpp').write_text('''#include <components/toutf8/toutf8.hpp>
#include <components/files/utils.hpp>
#include <istream>
std::string_view ToUTF8::StatelessUtf8Encoder::getUtf8(std::string_view v, BufferAllocationPolicy, std::string&) const { return v; }
''')
    flags = ['g++', '-std=gnu++20', '-O1', '-g', '-fsanitize=address', '-D__PSL1GHT__', '-w', '-I', str(OUT), '-I', str(PORT), '-idirafter', str(OSG),
             '-idirafter', str(UP)]
    cpp = OUT / 'nifstream.cpp'
    cpp.write_text((UP / 'components/nif/nifstream.cpp').read_text().replace('#include "nifstream.hpp"', '#include <components/nif/nifstream.hpp>')
                   .replace('#include "niffile.hpp"', '#include <components/nif/niffile.hpp>'))
    objects = []
    for source in (HERE / 'test.cpp', cpp, OUT / 'stub.cpp'):
        obj = OUT / (name + '-' + source.stem + '.o')
        if source.name != 'test.cpp' and obj.exists():
            objects.append(str(obj))
            continue
        r = subprocess.run([*flags, '-c', str(source), '-o', str(obj)], capture_output=True, text=True)
        if r.returncode:
            raise SyntaxError(r.stderr[:3500])
        objects.append(str(obj))
    subprocess.run(['g++', '-fsanitize=address', *objects, '-o', str(OUT / name)], check=True)
    return OUT / name


def run(program, seeds):
    for seed in seeds:
        r = subprocess.run([str(program), str(seed)], capture_output=True, text=True)
        if r.returncode:
            return (r.stdout + r.stderr).strip()[:150].replace('\n', ' ')
        last = r.stdout.strip()
    print(last)


if __name__ == '__main__':
    count = next((int(a) for a in sys.argv[1:] if a.isdigit()), 4)
    good = track.nifkey((PORT / 'components/nif/nifkey.hpp').read_text().replace('\r\n', '\n'))
    wrong = run(build(good), range(1, count + 1))
    if wrong:
        sys.exit(wrong)
    if '--mutants' in sys.argv:
        missed = 0
        for i, (a, b) in list(enumerate(MUTANTS))[int(sys.argv[-1]) if sys.argv[-1] != '--mutants' else 0:]:
            assert good.count(a) == 1, (good.count(a), a)
            try:
                found = run(build(good.replace(a, b)), range(1, 3))
            except SyntaxError as e:
                found = 'refused by the compiler: ' + next(l for l in str(e).splitlines() if ' error: ' in l)[-90:]
            missed += not found
            print('%2d %s' % (i, found or 'NOT NOTICED ' + a[:80]))
        print('missed', missed, 'of', len(MUTANTS))
        sys.exit(bool(missed))
