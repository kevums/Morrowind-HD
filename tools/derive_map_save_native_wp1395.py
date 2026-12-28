"""Derive the retained-archive link and independent single-unit audit."""
import json
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    records = []
    outputs = {}
    pairs = (
        ('tools/build_save_preview_wp1392.py', 'tools/build_map_save_memory_wp1395.py'),
        ('tools/audit_scene_clear_wp1388.py', 'tools/audit_map_save_memory_wp1395.py'),
        ('scripts/link-save-preview-wp1392.sh', 'scripts/link-map-save-memory-wp1395.sh'))
    for source, output in pairs:
        text = (ROOT/source).read_text()
        changes = []

        def change(old, new, count=1):
            nonlocal text
            assert text.count(old) == count, (source, old, text.count(old), count)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))

        if source.startswith('tools/build'):
            change('from inspect_save_preview_build_wp1392 import BASE, BASE_SHA, ROOT, SOURCE\n'
                   'from prepare_save_preview_native_wp1392 import digest',
                   'from prepare_map_save_memory_wp1395 import BASE, BASE_SHA, ROOT, digest\n'
                   'from compile_map_save_memory_wp1395 import SOURCE\n'
                   'from check_map_save_memory_wp1395 import local_path')
            change('p = Path(p).resolve(strict=True)', 'p = local_path(str(p)).resolve(strict=True)')
            change('bounded save preview correction', 'map-save memory correction')
            change('len(targets) == 6 and len(current) == 45 and len(previous) == 44',
                   'len(targets) == 1 and len(current) == 45 and len(previous) == 45')
            change("assert set(current)-set(previous) == {'apps/openmw/CMakeFiles/openmw-lib.dir/mwgui/savegamedialog.cpp.obj'}",
                   'assert set(current) == set(previous)')
            change("assert {Path(t).name for t in targets} == {'RsxRenderDevice.cpp.obj', 'GameShellBootstrap.cpp.obj',\n"
                   "        'LegacyGlRsxCommandSink.cpp.obj', 'screenshotmanager.cpp.obj', 'savegamedialog.cpp.obj', 'statemanagerimp.cpp.obj'}",
                   "assert targets == {'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'}")
            change("    for name in ('renderer/SavePreview.hpp', 'renderer/SavePreviewMemory.hpp', 'osg/SavePreviewJpeg.hpp'):\n"
                   "        source = watch(ROOT/'platform/ps3'/name)\n"
                   "        report['retained_root_controls'][str(source)] = dict(path=str(source), sha256=digest(source))\n", '')
            change('rebuilt=6 retained=39', 'rebuilt=1 retained=44')
        if source.startswith('tools/audit'):
            change('from prepare_scene_clear_wp1388 import ROOT, SOURCE, BASE, BASE_SHA, RELATIVE, digest, transform',
                   'from prepare_map_save_memory_wp1395 import ROOT, BASE, BASE_SHA, RELATIVE, digest, transform\n'
                   'from compile_map_save_memory_wp1395 import SOURCE, AUDIT, AUDIT_SHA, HOST_SHA\n'
                   'from check_map_save_memory_wp1395 import local_path')
            change('scene cleanup correction', 'map-save memory correction')
            change('p=Path(path).resolve(strict=True)', 'p=local_path(str(path)).resolve(strict=True)')
            change("prior=read(ROOT/'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json',\n"
                   "               '754ca6a1998b93421f3cc2e7255a4f6e43ab91329e4c21418b59691881e73861')",
                   'prior=read(AUDIT,AUDIT_SHA)')
            change('==(1,43)', '==(1,44)')
            change('len(old)==44 and len(new)==44', 'len(old)==45 and len(new)==45')
            change('mwworld/scene.cpp.obj', 'mwrender/globalmap.cpp.obj')
            change("    assert manifest['relative']==RELATIVE", "    assert len(manifest['files'])==1\n"
                   "    manifest=manifest['files'][0]\n    assert manifest['relative']==RELATIVE")
            change("    assert host['source_manifest_sha256']==native['source_manifest_sha256']\n"
                   "    assert all(host[k] for k in ('host_tests_passed','actual_scene_clear_body','asan_ubsan_passed','desktop_unchanged'))\n"
                   "    assert host['variants']['ps3-control']['exit_code']==1\n"
                   "    assert host['variants']['ps3-candidate']['exit_code']==0\n"
                   "    assert host['variants']['desktop-control']==host['variants']['desktop-candidate']",
                   "    assert native['host_result_sha256']==HOST_SHA\n"
                   "    assert all(host[k] for k in ('host_tests_passed','actual_save_method_bodies_tested',\n"
                   "        'asan_ubsan','real_osg_image_and_png','desktop_preprocessed_source_unchanged'))\n"
                   "    assert host['control_full_image_clone_bytes_per_preparation']==3297024\n"
                   "    assert host['candidate_full_image_clones_per_preparation']==0\n"
                   "    for p,h in host['checked_files_sha256'].items(): watch(p,h)")
            change("    for line in watch(directory/'SHA256SUMS').read_text().splitlines():",
                   "    preview=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::nativeSavePreviewBinding()::binding')]\n"
                   "    assert native['shared_save_preview_binding_verified']\n"
                   "    assert preview==[native['shared_save_preview_binding_symbol']] and preview[0].split()[1]!='U'\n"
                   "    for line in watch(directory/'SHA256SUMS').read_text().splitlines():")
            change('retained_game_objects=43', 'retained_game_objects=44')
            change('rebuilt=1 retained=43', 'rebuilt=1 retained=44')
            change('shared_clear_context_verified=True,dependency_closure_verified=True',
                   'shared_clear_context_verified=True,shared_save_preview_binding_verified=True,dependency_closure_verified=True')
            change('production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked',
                   'low_memory_map_restore_fixed=False,production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked')
            change("ROOT/'scripts/link-scene-clear-wp1388.sh',ROOT/'tools/derive_scene_clear_native_wp1388.py',\n"
                   "                 ROOT/'reports/input/wp1388-native-tool-derivation.json'",
                   "ROOT/'scripts/link-map-save-memory-wp1395.sh',ROOT/'tools/derive_map_save_native_wp1395.py',\n"
                   "                 ROOT/'tools/build_map_save_memory_wp1395.py',\n"
                   "                 ROOT/'reports/input/wp1395-native-tool-derivation-v1.json'")
        if source.startswith('scripts/'):
            change('save_preview', 'map_save_memory', text.count('save_preview'))
            change('save-preview', 'map-save-memory', text.count('save-preview'))
            change('native-objects-v2', 'native-objects-v1')
        # Retarget only after matching the old snippets exactly.
        for old, new in (('WP-1392','WP-1395'), ('WP1392','WP1395'), ('wp1392','wp1395'),
                         ('WP-1388','WP-1395'), ('WP1388','WP1395'), ('wp1388','wp1395')):
            if old in text:
                change(old, new, text.count(old))
        outputs[output] = text.encode()
        records.append(dict(source=source, source_sha256=digest(ROOT/source), output=output,
                            changes=changes))
    for name, raw in outputs.items():
        path = ROOT/name
        assert not path.exists()
        path.write_bytes(raw)
    for row in records:
        text = (ROOT/row['source']).read_text()
        for c in row['changes']:
            assert text.count(c['old']) == c['count']
            text = text.replace(c['old'], c['new'])
        assert text.encode() == (ROOT/row['output']).read_bytes()
        row['output_sha256'] = digest(ROOT/row['output'])
    result = dict(work_package='WP-1395', passed=True, generated_tools_reconstructed=3, derivations=records)
    path = ROOT/'reports/input/wp1395-native-tool-derivation-v1.json'
    assert not path.exists()
    path.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1395_NATIVE_TOOLS_RECONSTRUCTED count=3')


if __name__ == '__main__':
    main()
