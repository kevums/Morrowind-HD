"""Retarget existing fixed-length isolation to the tutorial candidate."""
import json
from pathlib import Path

from prepare_tutorial_prompts_wp1386 import ROOT,digest


def main():
    report=ROOT/'reports/input/wp1386-isolation-tool-derivation.json'
    assert not report.exists()
    records=[]
    for source,target in (
        ('tools/isolate_controller_release_wp1383.py','tools/isolate_tutorial_prompts_wp1386.py'),
        ('tools/verify_controller_isolation_wp1383.py','tools/verify_tutorial_isolation_wp1386.py'),
        ('scripts/isolate-controller-release-wp1383.sh','scripts/isolate-tutorial-prompts-wp1386.sh')):
        before=(ROOT/source).read_bytes(); text=before.decode().replace('\r\n','\n'); edits=[]
        for old,new in (
            ('controller_release','tutorial_prompts'),('controller-release','tutorial-prompts'),
            ('CONTROLLER-RELEASE','TUTORIAL-PROMPTS'),('1383','1386'),
            ('audited tutorial-prompts clear candidate','audited tutorial prompt candidate')):
            count=text.count(old)
            if count:
                text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        path=ROOT/target; assert not path.exists(); path.write_bytes(text.encode())
        reconstructed=before.decode().replace('\r\n','\n')
        for row in edits:
            assert reconstructed.count(row['old'])==row['count']
            reconstructed=reconstructed.replace(row['old'],row['new'])
        assert reconstructed.encode()==path.read_bytes()
        records.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
            output_sha256=digest(path),changes=edits))
    report.write_bytes((json.dumps(dict(work_package='WP-1386',passed=True,
        generated_tools_reconstructed=3,derivations=records),indent=2)+'\n').encode())
    print('WP1386_ISOLATION_TOOLS_RECONSTRUCTED count=3')


if __name__=='__main__': main()
