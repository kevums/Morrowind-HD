"""Retarget the independent native audit and data-only boot isolation."""
import json
from prepare_save_preview_budget_wp1422 import ROOT, digest


def main():
    source = ROOT/'tools/prepare_map_sun_native_wp1420.py'
    text = source.read_text(); changes = []
    def change(a, b, count=1):
        nonlocal text
        assert text.count(a) == count, (a, text.count(a))
        text = text.replace(a, b); changes.append(dict(old=a, new=b, count=count))
    change('Verify the map-sun link', 'Verify the bounded-preview link')
    change('from prepare_map_sun_wp1420 import', 'from prepare_save_preview_budget_wp1422 import')
    change('from build_map_sun_v2_wp1420 import', 'from build_save_preview_budget_wp1422 import')
    change("('engine_applied_copies', 'sdl_archive'", "('sdl_archive'")
    change("    controls = copy.deepcopy(base['retained_root_controls'])", "    controls = copy.deepcopy(base['retained_root_controls'])\n    engine = copy.deepcopy(base['engine_applied_copies'])")
    change("        controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])",
        "        group = engine if row['relative'].startswith('apps/') else controls\n"
        "        group[row['destination']] = dict(path=row['candidate'], sha256=row['candidate_sha256'])")
    change("    assert native['retained_root_controls'] == controls", "    assert native['retained_root_controls'] == controls and native['engine_applied_copies'] == engine")
    change("['OsgRenderLeafBridge.cpp.obj']", "['savegamedialog.cpp.obj']")
    change('openmw-wp1420-v2-raw.elf', 'openmw-wp1422-v1-raw.elf')
    change('openmw-wp1420-v2-linked.elf', 'openmw-wp1422-v1-linked.elf')
    change('openmw-wp1417-v2-raw.elf', 'openmw-wp1420-v2-raw.elf')
    change('sizes[0][1:] == sizes[1][1:]', 'sizes[0][2] == sizes[1][2]')
    change('WP-1420', 'WP-1422', 2)
    change('WP1420_NATIVE_', 'WP1422_NATIVE_')
    change('wp1420-map-sun-link-audit-v1', 'wp1422-save-preview-budget-link-audit-v1')
    change("replace('1369', '1420')", "replace('1369', '1422')")
    change('wp1420-map-sun-isolated-nativepack-v1', 'wp1422-save-preview-budget-isolated-nativepack-v1')
    change('openmw-wp1420-runtime-linked.elf', 'openmw-wp1422-runtime-linked.elf')
    change('OPENMWPS3-W1420', 'OPENMWPS3-W1422')
    change('map_visual_fix_verified=False', 'preview_visual_fix_verified=False')
    output = ROOT/'tools/prepare_save_preview_budget_native_wp1422.py'
    assert not output.exists(); output.write_bytes(text.encode())
    report = dict(work_package='WP-1422', source=str(source), source_sha256=digest(source),
        output=str(output), output_sha256=digest(output), changes=changes)
    p = ROOT/'reports/renderer/wp1422-isolation-tool-derivation-v1.json'
    assert not p.exists(); p.write_text(json.dumps(report, indent=2)+'\n')
    print('WP1422_ISOLATION_TOOL_DERIVED')


if __name__ == '__main__': main()
