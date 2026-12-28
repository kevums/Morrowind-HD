"""Retarget code-preserving boot isolation to the bounded save-preview image."""
import json
from pathlib import Path
from prepare_save_preview_native_wp1392 import ROOT,digest

def main():
    report=ROOT/'reports/input/wp1392-isolation-tool-derivation-v1.json'
    assert not report.exists(); rows=[]
    for source,target in (
        ('tools/isolate_scene_clear_wp1388.py','tools/isolate_save_preview_wp1392.py'),
        ('tools/verify_scene_clear_isolation_wp1388.py','tools/verify_save_preview_isolation_wp1392.py'),
        ('scripts/isolate-scene-clear-wp1388.sh','scripts/isolate-save-preview-wp1392.sh')):
        text=(ROOT/source).read_text(); edits=[]
        for old,new in (('prepare_scene_clear_wp1388','prepare_save_preview_native_wp1392'),
            ('scene_clear','save_preview'),('scene-clear','save-preview'),('SCENE-CLEAR','SAVE-PREVIEW'),
            ('MAIN_SCENE','SAVE_PREVIEW'),('1388','1392'),('scene cleanup candidate','save preview candidate')):
            count=text.count(old)
            if count: text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        assert not (ROOT/target).exists(); (ROOT/target).write_bytes(text.encode())
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
            output_sha256=digest(ROOT/target),changes=edits))
    report.write_bytes((json.dumps(dict(work_package='WP-1392',passed=True,
        generated_tools_reconstructed=3,derivations=rows),indent=2)+'\n').encode())
    print('WP1392_ISOLATION_TOOLS_RECONSTRUCTED count=3')

if __name__=='__main__': main()
