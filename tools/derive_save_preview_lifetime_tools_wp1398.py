"""Retarget the audited native link, audit and isolation with recorded edits."""
import json
from prepare_save_preview_lifetime_wp1398 import ROOT, digest


def main():
    rows = []
    def derive(source, destination, replacements):
        text = (ROOT/source).read_text(); changes = []
        for old, new in replacements:
            count = text.count(old)
            assert count, (source,old)
            text = text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        target = ROOT/destination; assert not target.exists(); target.write_bytes(text.encode())
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=destination,
            output_sha256=digest(target),changes=changes))
    common = [('WP-1396','WP-1398'),('WP1396','WP1398'),('wp1396','wp1398')]
    derive('tools/build_map_restore_wp1396.py','tools/build_save_preview_lifetime_wp1398.py',common+[
        ('Link the map restoration correction', 'Link the save-preview lifetime correction'),
        ('from control_map_restore_wp1398 import BASE, BASE_SHA, SOURCE',
         'from prepare_save_preview_lifetime_wp1398 import BASE, BASE_SHA, SOURCE, TARGETS'),
        ("assert targets == {'apps/openmw/CMakeFiles/openmw-lib.dir/'+p+'.cpp.obj'\n"
         "                       for p in ('mwrender/globalmap','mwgui/mapwindow')}", 'assert targets == set(TARGETS)'),
        ('wp1398-map-restore-png14-host-v4','wp1396-map-restore-png14-host-v4'),
        ("    helper = watch(manifest['helper'], manifest['helper_sha256'])\n"
         "    report['retained_root_controls'][str(ROOT/'platform/ps3/osg/OsgGlobalMapPng.hpp')] = dict(\n"
         "        path=str(helper), sha256=digest(helper))\n", ''),
        ("        replace_link_input(command, Path(codec['original_link_path']), codec_archive)",
         "        assert str(codec_archive) in command and codec['original_link_path'] not in command\n"
         "        assert base['png_archive_sha256'] == digest(codec_archive)")])
    derive('scripts/link-map-restore-wp1396.sh','scripts/link-save-preview-lifetime-wp1398.sh',[
        ('1396','1398'),('map_restore','save_preview_lifetime'),('map-restore','save-preview-lifetime'),
        ('native-objects-v2','native-objects-v1')])
    derive('tools/audit_map_restore_wp1396.py','tools/audit_save_preview_lifetime_wp1398.py',common+[
        ('Audit both native map-restore consumers, codec tests and the retained PS3 link.',
         'Audit both preview consumers and preserve the corrected PNG and retained PS3 link.'),
        ('from control_map_restore_wp1398 import BASE, BASE_SHA, SOURCE, TARGETS',
         'from prepare_save_preview_lifetime_wp1398 import BASE, BASE_SHA, SOURCE, TARGETS, AUDIT, AUDIT_SHA'),
        ('from prepare_map_restore_wp1398 import transform','from prepare_save_preview_lifetime_wp1398 import transform'),
        ("read(ROOT/'reports/renderer/wp1395-map-save-memory-native-audit-v1.json',\n"
         "        '68f198b716aebb901e7663e66c7bb1966aade6bb0be0dd64cd01cd260c3f782b')", 'read(AUDIT,AUDIT_SHA)'),
        ('wp1398-map-restore-nativepack','wp1398-save-preview-lifetime-nativepack'),
        ('wp1398-map-restore-native-audit','wp1398-save-preview-lifetime-native-audit'),
        ("    expected_engine=dict(base['engine_applied_copies'])", "    expected_engine=dict(base['engine_applied_copies'])\n"
         "    expected_root=dict(base['retained_root_controls'])"),
        ("        p=str(SOURCE/row['relative']); candidates[p]=b; controls[p]=a\n"
         "        expected_engine[p]=dict(path=str(b),sha256=digest(b))", 
         "        engine=row['relative'].startswith('apps/')\n"
         "        p=str((SOURCE if engine else ROOT)/row['relative']); candidates[p]=b; controls[p]=a\n"
         "        (expected_engine if engine else expected_root)[p]=dict(path=str(b),sha256=digest(b))"),
        ("    assert transform(before)==after and native['engine_applied_copies']==expected_engine\n"
         "    helper=watch(m['helper'],m['helper_sha256']); watch(m['root_helper'],m['helper_sha256'])\n"
         "    expected_root=dict(base['retained_root_controls'])\n"
         "    expected_root[str(ROOT/'platform/ps3/osg/OsgGlobalMapPng.hpp')]=dict(path=str(helper),sha256=digest(helper))",
         "    assert {p:transform(p,t) for p,t in before.items()}==after\n"
         "    assert native['engine_applied_copies']==expected_engine"),
        ("'candidate_matching_map_restored',\n        'actual_globalmap_read_body','actual_mapwindow_read_record_body'",
         "'candidate_capture_without_existing_tile',\n        'actual_capture_and_write_bodies_tested','real_osg_jpeg_writer'"),
        ("    replace_link_input(command,Path(codec['original_link_path']),Path(codec['candidate_archive']))",
         "    assert codec['candidate_archive'] in command and codec['original_link_path'] not in command\n"
         "    assert native['png_archive_sha256']==base['png_archive_sha256']"),
        ("ROOT/'tools/derive_map_restore_link_wp1398.py',ROOT/'tools/build_map_restore_wp1398.py',\n"
         "              ROOT/'reports/input/wp1398-link-tool-derivation-v4.json',ROOT/'scripts/link-map-restore-wp1398.sh'",
         "ROOT/'tools/derive_save_preview_lifetime_tools_wp1398.py',ROOT/'tools/build_save_preview_lifetime_wp1398.py',\n"
         "              ROOT/'reports/input/wp1398-native-tool-derivation-v1.json',ROOT/'scripts/link-save-preview-lifetime-wp1398.sh'"),
        ('same_size_low_memory_map_restored_in_host=True','candidate_capture_without_existing_tile_in_host=True'),
        ('changed_bounds_low_memory_load_rejected=True','encode_phase_rechecked=True')])
    for source,destination in [
        ('tools/isolate_map_restore_wp1396.py','tools/isolate_save_preview_lifetime_wp1398.py'),
        ('tools/verify_map_restore_isolation_wp1396.py','tools/verify_save_preview_lifetime_isolation_wp1398.py'),
        ('scripts/isolate-map-restore-wp1396.sh','scripts/isolate-save-preview-lifetime-wp1398.sh')]:
        replacements = [('1396','1398'),('map-restore','save-preview-lifetime')]
        old = (ROOT/source).read_text()
        for a,b in [('map_restore','save_preview_lifetime'),('MAP_RESTORE','SAVE_PREVIEW_LIFETIME'),
                    ('MAP-RESTORE','SAVE-PREVIEW-LIFETIME')]:
            if a in old: replacements.append((a,b))
        derive(source,destination,replacements)
    out=ROOT/'reports/input/wp1398-native-tool-derivation-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1398',passed=True,derivations=rows),indent=2)+'\n').encode())
    print('WP1398_NATIVE_TOOLS_DERIVED count='+str(len(rows)))


if __name__=='__main__': main()
