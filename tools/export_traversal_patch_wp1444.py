"""Export the current candidate against its retained production source baselines."""
from pathlib import Path
import difflib
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/diagnostics'
SOURCE=ART/'wp1444-traversal-source-v16'
ENGINE=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def diff(old,new,name):
    return ''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),
        fromfile='a/'+name,tofile='b/'+name))

def main():
    identity=json.loads((ART/'wp1444-traversal-nativepack-v19/candidate-identity.json').read_text())
    assert identity['passed'] and identity['selected_ui_items']['native_function_bytes']['candidate']==700
    base=json.loads((ART/'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    controls=base['engine_applied_copies']|base['retained_root_controls']
    names=set(json.loads((SOURCE/'wp1444-source.json').read_text()))
    for unit in identity['selected_units']:
        p=Path(unit['source'])
        for root in [x for x in ART.iterdir() if x.name.startswith('wp144') and 'source' in x.name]:
            if p.is_relative_to(root): names.add(p.relative_to(root).as_posix()); break
    special={
        'apps/openmw/mwrender/water.cpp':ART/'wp1364-local-map-source-v5/candidate/apps/openmw/mwrender/water.cpp',
        'components/bsa/bsafile.hpp':ART/'wp1444-path-control-v3/headers/components/bsa/bsafile.hpp',
    }
    for n in ['constrainedfilestream.hpp','constrainedfilestreambuf.hpp']:
        special['components/files/'+n]=ART/'wp1444-path-control-v3/headers/components/files'/n
    patches=[]; rows=[]
    for name in sorted(names):
        candidate=SOURCE/name
        assert candidate.is_file(), name
        baseline=special.get(name,ART/'wp1443-revisit-source-v2'/name)
        if not baseline.exists():
            original=(ROOT if name.startswith('platform/') else ENGINE)/name
            row=controls.get(str(original))
            baseline=Path(row['path']) if row else original
            if row: assert digest(baseline)==row['sha256']
        old=baseline.read_text() if baseline.exists() else ''
        patch=diff(old,candidate.read_text(),name)
        # New policy headers live in the repo already; export them as additions.
        if name.startswith('platform/ps3/world/') and name.split('/')[-1] in ('ExteriorTraversal.hpp','HeapGrowthGuard.cpp','HeapGrowthGuard.hpp'):
            patch=diff('',candidate.read_text(),name)
        if patch:
            patches.append(patch)
            rows.append(dict(path=name,baseline=str(baseline),candidate_sha256=digest(candidate)))
    out=ROOT/'overlays/openmw-0.51.0/wp1444-traversal.patch'
    out.write_text(''.join(patches))
    ui=identity['selected_ui_items']['native']['units']
    original=Path(next(u['source'] for u in ui if u['name']=='control'))
    changed=Path(next(u['source'] for u in ui if u['name']=='candidate'))
    ui_out=ROOT/'overlays/mygui/wp1444-hidden-ui-vertices.patch'
    ui_out.parent.mkdir(exist_ok=True)
    ui_out.write_text(diff(original.read_text(),changed.read_text(),'MyGUIEngine/src/MyGUI_RenderItem.cpp'))
    (ROOT/'reports/input/wp1444-exported-source.json').write_text(json.dumps(dict(
        candidate_only=True,hardware_qualified=False,files=rows,patch_sha256=digest(out),
        mygui_patch_sha256=digest(ui_out),eboot_sha256=identity['eboot_sha256']),indent=2)+'\n')
    print('Exported',len(rows),'engine/platform changes and one MyGUI change')

if __name__=='__main__': main()
