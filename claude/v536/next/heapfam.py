"""The small objects of a profiled run summed by subsystem (WSL): python3 -B claude/v536/next/heapfam.py RUN LINK_LABEL [REGEX]
RUN: a run with the profiling allocator. With REGEX: the chains of matching families in full."""
import collections
import json
import re
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WORK / 'claude/v456/tools'))
import owners
import resolve

run, label = sys.argv[1:3]
only = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
link = WORK / 'openmw-ps3/artifacts/diagnostics' / ('psreal-balmora-delivery-v513-split520-' + label)
log = WORK / 'claude/v536/run/out' / run / 'session.log'
FAMILIES = [
    ('files: list of the game files (VFS, BSA)', r'VFS::|Bsa::|BSAFile|FileSystemArchive'),
    ('scripts: Lua heap', r'l_alloc|luaC_|lua_|sol::|LuaUtil::|LuaState'),
    ('user interface of the scripts', r'LuaUi::'),
    ('user interface (MyGUI, windows)', r'MyGUI::|MWGui::|ResourceSkin'),
    ('texts and dialogue records', r'ESM::Dial|DialInfo|InfoOrder|Dialogue|InternedRefIds'),
    ('translations (l10n, ICU)', r'L10n|icu_|MessageBundles'),
    ('game records (ESM store)', r'ESMStore|EsmLoader|TypedDynamicStore|MWWorld::Store|IndexedStore'),
    ('cells and their objects', r'CellStore|CellRefList|LiveCellRef|WorldModel|MWWorld::Scene|insertCell|PtrRegistry'),
    ('animation files', r'KeyframeManager|KeyframeData|NiKeyframe|KeyMapT|KeyframeController'),
    ('textures', r'ReadDDSFile|ReaderWriterDDS|ImageManager|osg::Image'),
    ('models', r'NifOsg|Nif::|SceneManager|osg::clone|CopyOp|osg::Geometry|TemplateArray|RigGeometry|Optimizer'),
    ('physics', r'Bullet|bt[A-Z]|MWPhysics|bullet'),
    ('terrain', r'Terrain|ESMTerrain'),
    ('drawing (state, shaders)', r'osgUtil|osg::State|StateSet|Shader|osgViewer|RenderBin'),
    ('sound', r'Sound|OpenAL|al[A-Z]\w+|FFmpeg|av_'),
    ('mechanics', r'MWMechanics|AiSequence|Actors|MWClass'),
    ('settings', r'Settings::'),
    ('script compiler (MWScript)', r'Compiler::|Interpreter::|ScriptManager'),
]
dumps = []
for row in owners.rows_of(log):
    if row['event'] in ('small_owners', 'tiny_owners'):
        dumps.append(dict(kind=row['event'][:5], t=row['t'], total=int(row['a']), chains={}))
    elif row['event'] in ('small_owner', 'tiny_owner') and dumps:
        chain = tuple(int(a, 16) for a in row['detail'].split(','))
        dumps[-1]['chains'][chain[:owners.KEY]] = (int(row['a']), int(row['b']), chain)
last = {}
for d in dumps:
    last[d['kind']] = d
table = resolve.table(link)
starts = [r[0] for r in table]
for kind, d in last.items():
    found = {a: resolve.lookup(table, starts, a) for v in d['chains'].values() for a in v[2]}
    names = resolve.demangle({v[1] for v in found.values() if v})
    total, count, parts = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for size, number, chain in d['chains'].values():
        text = owners.frames(found, names, chain, 12)
        family = next((n for n, r in FAMILIES if re.search(r, text)), 'other')
        total[family] += size
        count[family] += number
        parts[family].append((size, number, text))
    print(f"\n{kind} t={d['t']:.0f}: {d['total'] / 1048576:.1f} MiB in size classes, listed {sum(total.values()) / 1048576:.1f}")
    for family, size in total.most_common():
        print(f'{size / 1024:9.0f} KiB {count[family]:8d}  {family}')
        if only and only.search(family):
            for s, n, text in sorted(parts[family], reverse=True)[:40]:
                print(f'      {s / 1024:9.0f} {n:8d}  {text[:300]}')
