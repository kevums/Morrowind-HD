"""Retarget the retained-archive link to both map-restore consumers."""
import json
from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    source=ROOT/'tools/build_map_save_memory_wp1395.py'
    target=ROOT/'tools/build_map_restore_wp1396.py'
    text=source.read_text(); changes=[]
    def change(old,new,count=1):
        nonlocal text
        assert text.count(old)==count,(old,text.count(old),count)
        text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
    for old,new in (('WP-1395','WP-1396'),('WP1395','WP1396'),('wp1395','wp1396')):
        change(old,new,text.count(old))
    change('from prepare_map_save_memory_wp1396 import BASE, BASE_SHA, ROOT, digest\n'
           'from compile_map_save_memory_wp1396 import SOURCE\n'
           'from check_map_save_memory_wp1396 import local_path',
           'from control_map_restore_wp1396 import BASE, BASE_SHA, SOURCE\n'
           'from prepare_map_save_memory_wp1395 import ROOT, digest\n'
           'from check_map_save_memory_wp1395 import local_path')
    change('map-save memory correction','map restoration correction')
    change('len(targets) == 1 and len(current) == 45','len(targets) == 2 and len(current) == 45')
    change("assert targets == {'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'}",
           "assert targets == {'apps/openmw/CMakeFiles/openmw-lib.dir/'+p+'.cpp.obj'\n"
           "                       for p in ('mwrender/globalmap','mwgui/mapwindow')}")
    change('rebuilt=1 retained=44','rebuilt=2 retained=43')
    change('    watch(__file__)\n',
           "    version_path = ROOT/'artifacts/diagnostics/wp1396-map-restore-png14-host-v4/result.json'\n"
           "    version = read(version_path)\n"
           "    assert version['version_compatibility_passed'] and version['asan_ubsan']\n"
           "    assert version['png_error_copy_bound_fixed'] and version['source_headers_match_ps3']\n"
           "    for p,h in version['checked_files_sha256'].items(): watch(p,h)\n"
           "    codec = read(version['native_codec_result'], version['native_codec_result_sha256'])\n"
           "    assert all(codec[k] for k in ('control_reproduced','candidate_compiled','archive_verified','inputs_unchanged'))\n"
           "    assert not codec['changed_inputs'] and not codec['source_modified_in_place']\n"
           "    for p,h in codec['checked_files_sha256'].items(): watch(p,h)\n"
           "    codec_archive = watch(codec['candidate_archive'], codec['candidate_archive_sha256'])\n"
           "    watch(codec['original_link_path'], codec['original_archive_sha256'])\n"
           '    watch(__file__)\n')
    change('    out.mkdir(parents=True)\n',
           "    report.update(png14_host_result=str(version_path), png14_host_result_sha256=digest(version_path),\n"
           "        png_codec_result=version['native_codec_result'], png_codec_result_sha256=version['native_codec_result_sha256'],\n"
           "        png_archive=str(codec_archive), png_archive_sha256=digest(codec_archive),\n"
           "        png_original_link_path=codec['original_link_path'], png_error_copy_bound_fixed=True)\n"
           '    out.mkdir(parents=True)\n')
    change("        command = list(base['link_command'])\n",
           "        command = list(base['link_command'])\n"
           "        replace_link_input(command, Path(codec['original_link_path']), codec_archive)\n")
    change('    out.mkdir(parents=True)\n',
           "    helper = watch(manifest['helper'], manifest['helper_sha256'])\n"
           "    report['retained_root_controls'][str(ROOT/'platform/ps3/osg/OsgGlobalMapPng.hpp')] = dict(\n"
           "        path=str(helper), sha256=digest(helper))\n"
           '    out.mkdir(parents=True)\n')
    prior_path=ROOT/'reports/input/wp1396-link-tool-derivation-v3.json'
    if target.exists():
        prior=json.loads(prior_path.read_bytes())
        assert digest(target)==prior['output_sha256']
        retained=ROOT/'artifacts/diagnostics/wp1396-link-tools-v3'
        assert not retained.exists(); retained.mkdir()
        (retained/target.name).write_bytes(target.read_bytes())
    target.write_bytes(text.encode())
    old_shell=ROOT/'scripts/link-map-save-memory-wp1395.sh'
    shell=ROOT/'scripts/link-map-restore-wp1396.sh'
    script=old_shell.read_text().replace('1395','1396').replace('map_save_memory','map_restore').replace('map-save-memory','map-restore')
    script=script.replace('native-objects-v1','native-objects-v2')
    if shell.exists():
        assert digest(shell)==prior['script_sha256']
        (retained/shell.name).write_bytes(shell.read_bytes())
    shell.write_bytes(script.encode())
    output=ROOT/'reports/input/wp1396-link-tool-derivation-v4.json'; assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1396',passed=True,source=str(source),source_sha256=digest(source),
        output=str(target),output_sha256=digest(target),changes=changes,script_source=str(old_shell),
        script_source_sha256=digest(old_shell),script=str(shell),script_sha256=digest(shell)),indent=2)+'\n').encode())
    print('WP1396_LINK_TOOLS_PREPARED')


if __name__=='__main__': main()
