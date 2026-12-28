"""Retarget fixed-length boot isolation to the scene-cleanup candidate."""
import json
from pathlib import Path

from prepare_scene_clear_wp1388 import ROOT,digest


def main():
    report=ROOT/'reports/input/wp1388-isolation-tool-derivation.json'
    assert not report.exists(); rows=[]; outputs={}
    for source,target in (
        ('tools/isolate_tutorial_prompts_wp1386.py','tools/isolate_scene_clear_wp1388.py'),
        ('tools/verify_tutorial_isolation_wp1386.py','tools/verify_scene_clear_isolation_wp1388.py'),
        ('scripts/isolate-tutorial-prompts-wp1386.sh','scripts/isolate-scene-clear-wp1388.sh')):
        text=(ROOT/source).read_text(); edits=[]
        for old,new in (('tutorial_prompts','scene_clear'),('tutorial-prompts','scene-clear'),
                        ('TUTORIAL-PROMPTS','SCENE-CLEAR'),('tutorial_isolation','scene_clear_isolation'),
                        ('tutorial-isolation','scene-clear-isolation'),('1386','1388'),
                        ('tutorial prompt candidate','scene cleanup candidate')):
            count=text.count(old)
            if count: text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        assert not (ROOT/target).exists(); outputs[target]=text.encode()
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,changes=edits))
    for target,raw in outputs.items(): (ROOT/target).write_bytes(raw)
    for row in rows:
        text=(ROOT/row['source']).read_text()
        for c in row['changes']:
            assert text.count(c['old'])==c['count']; text=text.replace(c['old'],c['new'])
        assert text.encode()==(ROOT/row['output']).read_bytes()
        row['output_sha256']=digest(ROOT/row['output'])
    report.write_bytes((json.dumps(dict(work_package='WP-1388',passed=True,
        generated_tools_reconstructed=3,derivations=rows),indent=2)+'\n').encode())
    print('WP1388_ISOLATION_TOOLS_RECONSTRUCTED count=3')


if __name__=='__main__': main()
