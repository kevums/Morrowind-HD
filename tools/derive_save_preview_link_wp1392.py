"""Retarget the audited archive reconstruction/link workflow to six preview units."""
import json
from pathlib import Path
from prepare_save_preview_native_wp1392 import ROOT,digest

def main():
    src=ROOT/'tools/build_scene_clear_wp1388.py'
    dst=ROOT/'tools/build_save_preview_wp1392.py'
    text=src.read_text(); edits=[]
    def change(old,new):
        nonlocal text
        count=text.count(old); assert count,(old,count)
        text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
    change('from prepare_scene_clear_wp1388 import BASE, BASE_SHA, ROOT, SOURCE, digest',
        'from inspect_save_preview_build_wp1392 import BASE, BASE_SHA, ROOT, SOURCE\nfrom prepare_save_preview_native_wp1392 import digest')
    change('WP-1388','WP-1392'); change('WP1388','WP1392'); change('wp1388','wp1392')
    change('scene cleanup correction','bounded save preview correction')
    change('len(targets) == 1 and len(current) == 44 and len(previous) == 44',
        'len(targets) == 6 and len(current) == 45 and len(previous) == 44')
    change('assert set(previous) == set(current)',
        "assert set(current)-set(previous) == {'apps/openmw/CMakeFiles/openmw-lib.dir/mwgui/savegamedialog.cpp.obj'}")
    change("assert {Path(t).name for t in targets} == {'scene.cpp.obj'}",
        "assert {Path(t).name for t in targets} == {'RsxRenderDevice.cpp.obj', 'GameShellBootstrap.cpp.obj',\n"
        "        'LegacyGlRsxCommandSink.cpp.obj', 'screenshotmanager.cpp.obj', 'savegamedialog.cpp.obj', 'statemanagerimp.cpp.obj'}")
    change("    source = watch(manifest['candidate'], manifest['candidate_sha256'])\n"
        "    destination = str(SOURCE / manifest['relative'])\n"
        "    assert manifest['relative'] == 'apps/openmw/mwworld/scene.cpp'\n"
        "    report['engine_applied_copies'][destination] = dict(path=str(source), sha256=digest(source))",
        "    for row in manifest['files']:\n"
        "        source = watch(row['candidate'], row['candidate_sha256'])\n"
        "        is_engine = row['relative'].startswith('apps/')\n"
        "        destination = str((SOURCE if is_engine else ROOT)/row['relative'])\n"
        "        report['engine_applied_copies' if is_engine else 'retained_root_controls'][destination] = dict(\n"
        "            path=str(source), sha256=digest(source))\n"
        "    for name in ('renderer/SavePreview.hpp', 'renderer/SavePreviewMemory.hpp', 'osg/SavePreviewJpeg.hpp'):\n"
        "        source = watch(ROOT/'platform/ps3'/name)\n"
        "        report['retained_root_controls'][str(source)] = dict(path=str(source), sha256=digest(source))")
    change('rebuilt=1 retained=43','rebuilt=6 retained=39')
    change("        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):",
        "        preview = [s for s in symbols if s.endswith('OpenMWPS3::Renderer::nativeSavePreviewBinding()::binding')]\n"
        "        assert len(preview) == 1 and preview[0].split()[1] != 'U', preview\n"
        "        report.update(shared_save_preview_binding_verified=True, shared_save_preview_binding_symbol=preview[0])\n"
        "        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):")
    if dst.exists(): assert dst.read_bytes()==text.encode()
    else: dst.write_bytes(text.encode())
    script=ROOT/'scripts/link-save-preview-wp1392.sh'
    original=ROOT/'scripts/link-scene-clear-wp1388.sh'
    shell=original.read_text().replace('scene-clear','save-preview').replace('scene_clear','save_preview').replace('1388','1392')
    shell=shell.replace('wp1392-save-preview-native-v1/compiler-result.json','wp1392-save-preview-native-objects-v2/compiler-result.json')
    if script.exists(): assert script.read_bytes()==shell.encode()
    else: script.write_bytes(shell.encode())
    report=dict(work_package='WP-1392',derivation_passed=True,source=str(src),source_sha256=digest(src),
        output=str(dst),output_sha256=digest(dst),changes=edits,
        link_script=str(script),link_script_sha256=digest(script),original_script_sha256=digest(original))
    path=ROOT/'reports/input/wp1392-link-tool-derivation-v2.json'; assert not path.exists()
    path.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1392_LINK_TOOLS_PREPARED')

if __name__=='__main__': main()
