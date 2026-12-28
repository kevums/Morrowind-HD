#!/usr/bin/env python3
"""Derive the existing audited link workflow for one additional controller unit."""
import json
from pathlib import Path

from prepare_controller_release_wp1383 import ROOT, digest


def main():
    source = ROOT/'tools/build_main_scene_clear_wp1379.py'
    output = ROOT/'tools/build_controller_release_wp1383.py'
    report_path = ROOT/'reports/input/wp1383-link-tool-derivation.json'
    assert not output.exists() and not report_path.exists()
    text = source.read_text()
    edits = []
    def replace(old,new,count=1):
        nonlocal text
        assert text.count(old)==count,(old[:80],text.count(old))
        text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
    replace('Link the per-eye clear candidate while preserving the remaining v2.45 image.',
            'Link the controller-release correction while retaining the shipped v2.46 image.')
    replace('from control_main_scene_clear_wp1379 import BASE, BASE_SHA, ROOT, SOURCE, digest',
            'from prepare_controller_release_wp1383 import BASE, BASE_SHA, ROOT, SOURCE, digest')
    replace("compiled['work_package'] == 'WP-1379'", "compiled['work_package'] == 'WP-1383'")
    replace('len(targets) == 3 and len(current) == 42 and len(previous) == 41',
            'len(targets) == 1 and len(current) == 43 and len(previous) == 42')
    replace("{'stereomanager.cpp.obj'}", "{'controllermanager.cpp.obj'}")
    replace("assert {Path(t).name for t in targets} == {\n        'GameShellBootstrap.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj', 'stereomanager.cpp.obj'}",
            "assert {Path(t).name for t in targets} == {'controllermanager.cpp.obj'}")
    a = text.index("    for row in manifest['files']:")
    b = text.index('    out.mkdir(parents=True)',a)
    replace(text[a:b], """    source = watch(manifest['candidate'], manifest['candidate_sha256'])
    destination = str(SOURCE / manifest['relative'])
    assert manifest['relative'] == 'apps/openmw/mwinput/controllermanager.cpp'
    report['engine_applied_copies'][destination] = dict(path=str(source), sha256=digest(source))
""")
    replace('openmw-wp1379-v1-raw.elf','openmw-wp1383-v1-raw.elf')
    replace('WP1379_LINK_BEGIN rebuilt=3 retained=39 archive_controls_exact=3',
            'WP1383_LINK_BEGIN rebuilt=1 retained=42 archive_controls_exact=3')
    replace('WP1379_LINK_PASS','WP1383_LINK_PASS')
    output.write_bytes(text.encode())
    report_path.write_bytes((json.dumps(dict(source=str(source),source_sha256=digest(source),
        output=str(output),output_sha256=digest(output),edits=edits),indent=2)+'\n').encode())
    print('WP1383_LINK_TOOL_DERIVED outputs=1')


if __name__=='__main__': main()
