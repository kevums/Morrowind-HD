#!/usr/bin/env python3
"""Retain the latest archive/PNG link workflow for the reviewed UI consumer rebuild."""
import ast
import json

from prepare_ui_reuse_current_wp1406 import ROOT, BASE, BASE_SHA, digest


def main():
    assert digest(BASE) == BASE_SHA
    review = ROOT/'reports/renderer/wp1406-ui-reuse-current-review-v1.json'
    r = json.loads(review.read_bytes())
    assert r['verification_passed'] and r['baseline_sha256'] == BASE_SHA
    rows = []

    def derive(source, output, edits):
        text = (ROOT/source).read_text()
        changes = []
        for old, new in edits:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))
        destination = ROOT/output
        assert not destination.exists()
        if destination.suffix == '.py':
            ast.parse(text)
        destination.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=output,
            output_sha256=digest(destination), changes=changes))

    derive('tools/build_composition_order_wp1403.py', 'tools/build_ui_reuse_current_wp1406.py', [
        ('Link the reviewed composition order while retaining the WP1402 loader diagnostics.',
         'Link four UI reuse consumers while retaining current stereo, save and loading code.'),
        ('from prepare_composition_order_wp1403 import BASE, BASE_SHA, SOURCE, TARGETS',
         'from prepare_ui_reuse_current_wp1406 import BASE, BASE_SHA\nfrom prepare_save_preview_lifetime_wp1398 import SOURCE'),
        ('wp1403-composition-order-review-v1.json', 'wp1406-ui-reuse-current-review-v1.json'),
        ('2a25f44750284ddf50ec01b1204682869f910eba1c1402529561ce9f2b8e7667', digest(review)),
        ("'WP-1403'", "'WP-1406'"),
        ('assert len(targets) == 1', 'assert len(targets) == 4'),
        ('assert targets == set(TARGETS)', 'assert targets == {target for _,target in compiled[\'selected_consumers\']}'),
        ('archives=[], shared_clear_context_verified=False, runtime_tested=False)',
         'archives=[], shared_clear_context_verified=False, runtime_tested=False,\n        rebuilt_game_objects=4, retained_game_objects=41)'),
        ('openmw-wp1403-v1-raw.elf', 'openmw-wp1406-v1-raw.elf'),
        ('WP1403_', 'WP1406_'),
        ('rebuilt=1 retained=44', 'rebuilt=4 retained=41'),
    ])
    derive('scripts/link-composition-order-wp1403.sh', 'scripts/link-ui-reuse-current-wp1406.sh', [
        ('build_composition_order_wp1403.py', 'build_ui_reuse_current_wp1406.py'),
        ('wp1403-composition-order-native-objects-v1', 'wp1406-ui-reuse-current-native-objects-v2'),
        ('wp1403-composition-order-nativepack-v1', 'wp1406-ui-reuse-current-nativepack-v1'),
        ('wp1403-composition-order-link-v1', 'wp1406-ui-reuse-current-link-v1'),
        ('openmw-wp1403-v1-raw.elf', 'openmw-wp1406-v1-raw.elf'),
    ])
    review_gate = """    review_path=ROOT/'reports/renderer/wp1406-ui-reuse-current-review-v1.json'
    review=read(review_path,REVIEW_SHA)
    assert review['verification_passed'] and review['baseline_sha256']==BASE_SHA
    for p,h in review['checked_files_sha256'].items(): watch(p,h)
    assert review['compiler_result_sha256']==native['compiler_result_sha256']
""".replace('REVIEW_SHA', repr(digest(review)))
    retained_gate = """    expected_controls=dict(controls)
    for p,row in changed.items(): expected_controls[p]=Path(row['candidate'])
    assert {p:Path(row['path']) for p,row in native['retained_root_controls'].items()}==expected_controls
    for p,row in native['retained_root_controls'].items(): watch(row['path'],row['sha256'])
    for key in ('png14_host_result','png14_host_result_sha256','png_codec_result','png_codec_result_sha256',
        'png_archive','png_archive_sha256','png_original_link_path','png_error_copy_bound_fixed'):
        assert native[key]==base[key],key
    watch(native['png_archive'],native['png_archive_sha256'])
    assert native['png_archive'] in native['link_command'] and native['png_original_link_path'] not in native['link_command']
"""
    symbol_gate = """    raw_bytes=raw.read_bytes()
    for name in ('w1372_rsx_wait_trace','w1374_gpu_progress','w1375_new_game_trace','w1402_cell_load_trace'):
        assert ('/dev_hdd0/tmp/openmw_ps3_'+name+'.txt').encode()+b'\\0' in raw_bytes
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    for suffix,key in (('mainSceneClearContext()::context','clear_context'),('nativeSavePreviewBinding()::binding','save_preview_binding')):
        found=[s for s in symbols if s.endswith('OpenMWPS3::Renderer::'+suffix)]
        assert len(found)==1 and found[0].split()[1]!='U' and native['shared_'+key+'_verified']
        assert found==[native['shared_'+key+'_symbol']]
"""
    derive('tools/audit_ui_program_reuse_wp1373.py', 'tools/audit_ui_reuse_current_wp1406.py', [
        ('import json\n', 'import json\nimport subprocess\n'),
        ('from prepare_ui_program_reuse_wp1373 import BASE, BASE_SHA, ROOT, digest',
         'from prepare_ui_reuse_current_wp1406 import BASE, BASE_SHA, ROOT, AUDIT, AUDIT_SHA, digest'),
        ("read(ROOT/'reports/renderer/wp1372-rsx-wait-native-audit-v1.json')", 'read(AUDIT,AUDIT_SHA)'),
        ("    compiled=read(native['compiler_result'],native['compiler_result_sha256'])",
         "    compiled=read(native['compiler_result'],native['compiler_result_sha256'])\n"+review_gate),
        ("'WP-1373'", "'WP-1406'"),
        ("native['retained_game_objects']==35", "native['retained_game_objects']==41"),
        ('len(current)==39', 'len(current)==45'),
        ("    controls={p:watch(r['path'],r['sha256']) for p,r in native['retained_root_controls'].items()}",
         "    controls={p:watch(r['path'],r['sha256']) for p,r in compiled['retained_root_controls'].items()}"),
        ('    command=list(base[\'link_command\'])', retained_gate+"    command=list(base['link_command'])"),
        ("        assert before['original']==after['original'] and after['ordered_members_verified']",
         "        assert before['original']==after['original'] and after['ordered_members_verified']\n"
         "        assert after['control_reproduced_exactly'] and after['control_sha256']==before['sha256']"),
        ('openmw-wp1373-v1-raw.elf', 'openmw-wp1406-v1-raw.elf'),
        ("    assert command==native['link_command']", "    assert command==native['link_command']\n"+symbol_gate),
        ('scripts/build-ui-program-reuse-wp1373.sh', 'scripts/link-ui-reuse-current-wp1406.sh'),
        ('retained_game_objects=35', 'retained_game_objects=41'),
        ("        eboot_sha256=digest(directory/'EBOOT.BIN'),files_rehashed=len(checked),",
         "        eboot_sha256=digest(directory/'EBOOT.BIN'),files_rehashed=len(checked),\n"
         "        linked_sha256=digest(directory/'openmw-wp1406-v1-linked.elf'),\n"
         "        retained_composition_order=True,cell_load_diagnostics_retained=True,png_error_copy_bound_fixed=True,"),
        ('WP1373_', 'WP1406_'),
        ('rebuilt=4 retained=35', 'rebuilt=4 retained=41'),
    ])
    out = ROOT/'reports/input/wp1406-link-tool-derivation-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1406', review_sha256=digest(review),
        derivations=rows, linked=False), indent=2)+'\n').encode())
    print('WP1406_LINK_TOOLS_READY files=3 linked=0', flush=True)


if __name__ == '__main__':
    main()
