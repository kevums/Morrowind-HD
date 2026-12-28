#!/usr/bin/env python3
"""Retarget fixed-length boot isolation and its independent reconstruction."""
import json
from pathlib import Path

from prepare_controller_release_wp1383 import ROOT, digest


def main():
    report_path=ROOT/'reports/input/wp1383-isolation-tool-derivation.json'
    assert not report_path.exists()
    records=[]
    for before,after in (
        ('tools/isolate_main_scene_clear_wp1379.py','tools/isolate_controller_release_wp1383.py'),
        ('tools/verify_main_scene_isolation_wp1379.py','tools/verify_controller_isolation_wp1383.py'),
        ('scripts/isolate-main-scene-clear-wp1379.sh','scripts/isolate-controller-release-wp1383.sh')):
        source=ROOT/before; output=ROOT/after; assert not output.exists()
        text=source.read_text(); changes=[]
        for old,new in (
            ('from control_main_scene_clear_wp1379 import ROOT, digest','from prepare_controller_release_wp1383 import ROOT, digest'),
            ('isolate_main_scene_clear_wp1379','isolate_controller_release_wp1383'),
            ('main-scene','controller-release'),('MAIN-SCENE','CONTROLLER-RELEASE'),
            ('WP-1379','WP-1383'),('WP1379','WP1383'),('W1379','W1383'),('wp1379','wp1383'),
            ("'1379'","'1383'"),
            ('audited main-scene clear candidate','audited controller-release candidate')):
            count=text.count(old)
            if count:
                text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        assert changes and '1379' not in text
        output.write_bytes(text.encode())
        records.append(dict(source=before,source_sha256=digest(source),output=after,output_sha256=digest(output),changes=changes))
    report_path.write_bytes((json.dumps(dict(work_package='WP-1383',derivations=records),indent=2)+'\n').encode())
    print('WP1383_ISOLATION_TOOLS_DERIVED outputs=3')


if __name__=='__main__': main()
