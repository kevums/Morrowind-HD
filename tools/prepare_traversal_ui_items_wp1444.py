"""Compile a private MyGUI RenderItem change with an exact unchanged-object control."""
from pathlib import Path
import hashlib
import json
import shlex
import subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts/diagnostics/wp1444-ui-items-native-v2'
BASE=Path('/home/kevums/.cache/openmw-ps3/wp485-mygui-minimal-toc')

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=False)
    entry=next(r for r in json.loads((BASE/'build-ppu/compile_commands.json').read_text())
        if r['file'].endswith('/MyGUI_RenderItem.cpp'))
    source=Path(entry['file'])
    old=source.read_text()
    marker='\t\t\tmCountVertex = 0;\n\t\t\tVertex* buffer = mVertexBuffer->lock();'
    assert old.count(marker)==1
    new=old.replace(marker, '''\t\t\tmCountVertex = 0;
#if defined(__PPU__) || defined(__PSL1GHT__)
            // A hidden batch may have released its vertex allocation. Restore
            // the capacity only when MyGUI invalidates and rebuilds the batch.
            mVertexBuffer->setVertexCount(mNeedVertexCount);
#endif
\t\t\tVertex* buffer = mVertexBuffer->lock();''')
    marker='\t\t// хоть с 0 не выводиться батч, но все равно не будем дергать стейт и операцию'
    assert new.count(marker)==1
    new=new.replace(marker, '''#if defined(__PPU__) || defined(__PSL1GHT__)
        // Invisible widgets remain attached to RenderItem. Retaining capacity
        // for them keeps every closed menu's geometry in Cell memory. Visibility
        // changes mark the item dirty, and the next rebuild restores capacity.
        if (mCountVertex == 0)
            mVertexBuffer->setVertexCount(0);
#endif

'''+marker)
    candidate=OUT/'MyGUI_RenderItem.cpp'; candidate.write_text(new)
    original_obj=BASE/'build-ppu'/entry['output']
    archive=BASE/'prefix-ppu/lib/libMyGUIEngineStatic.a'
    cmd=shlex.split(entry['command'])
    rows=[]
    for name,src in [('control',source),('candidate',candidate)]:
        obj=OUT/name/original_obj.name; obj.parent.mkdir()
        selected=cmd.copy(); selected[selected.index('-o')+1]=str(obj)
        selected[selected.index('-c')+1]=str(src)
        run=subprocess.run(selected,cwd=entry['directory'],capture_output=True,text=True)
        (obj.parent/'compile.log').write_text(run.stdout+run.stderr)
        run.check_returncode()
        rows.append(dict(name=name,source=str(src),source_sha256=digest(src),
            object=str(obj),object_sha256=digest(obj),command=selected))
    assert digest(original_obj)==rows[0]['object_sha256'],'Unchanged MyGUI object mismatch'
    ar=Path(cmd[0]).with_name('ppu-ar')
    payload=subprocess.check_output([str(ar),'p',str(archive),original_obj.name])
    assert hashlib.sha256(payload).hexdigest()==digest(original_obj)
    result=dict(passed=True,control_exact=True,archive=str(archive),archive_sha256=digest(archive),
        member=original_obj.name,control_member_sha256=digest(original_obj),units=rows)
    (OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='units'},indent=2))

if __name__=='__main__': main()
