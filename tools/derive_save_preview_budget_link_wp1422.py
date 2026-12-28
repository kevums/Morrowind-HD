"""Adapt the audited archive/control-link workflow without building parked ROOT."""
import json
from prepare_save_preview_budget_wp1422 import ROOT, digest


def main():
    source = ROOT/'tools/build_map_sun_v2_wp1420.py'
    text = source.read_text(); changes = []
    def change(a, b, expected=1):
        nonlocal text
        count = text.count(a); assert count == expected, (a, count)
        text = text.replace(a, b); changes.append(dict(old=a, new=b, count=count))
    change('Link the map-sun change', 'Link the bounded-preview change')
    change('from prepare_map_sun_wp1420 import', 'from prepare_save_preview_budget_wp1422 import')
    change('wp1420-map-sun-nativepack-v2', 'wp1422-save-preview-budget-nativepack-v1')
    change('wp1420-map-sun-link-v2', 'wp1422-save-preview-budget-link-v1')
    change('wp1420-map-sun-native-objects-v1', 'wp1422-save-preview-budget-native-objects-v1')
    change('wp1420-map-sun-native-audit-v1.json', 'wp1422-save-preview-budget-object-audit-v1.json')
    change('openmw-wp1420-v2-raw.elf', 'openmw-wp1422-v1-raw.elf')
    change('WP1420_', 'WP1422_', 3)
    change("        assert row['relative'].startswith('platform/')\n        source = watch(row['candidate'], row['candidate_sha256'])\n        report['retained_root_controls'][str(ROOT/row['relative'])] = dict(path=str(source), sha256=digest(source))",
        "        source = watch(row['candidate'], row['candidate_sha256'])\n"
        "        group = 'engine_applied_copies' if row['relative'].startswith('apps/') else 'retained_root_controls'\n"
        "        report[group][row['destination']] = dict(path=str(source), sha256=digest(source))")
    change('engine_sources_changed=False', 'engine_sources_changed=True')
    output = ROOT/'tools/build_save_preview_budget_wp1422.py'
    assert not output.exists(); output.write_bytes(text.encode())
    script_source = ROOT/'scripts/link-map-sun-v2-wp1420.sh'
    script = script_source.read_text().replace('build_map_sun_v2_wp1420', 'build_save_preview_budget_wp1422')
    script = script.replace('wp1420-map-sun-nativepack-v2', 'wp1422-save-preview-budget-nativepack-v1')
    script = script.replace('openmw-wp1420-v2-raw.elf', 'openmw-wp1422-v1-raw.elf')
    script_out = ROOT/'scripts/link-save-preview-budget-wp1422.sh'
    assert not script_out.exists(); script_out.write_bytes(script.encode())
    report = dict(work_package='WP-1422', source=str(source), source_sha256=digest(source),
        output=str(output), output_sha256=digest(output), changes=changes,
        script_source=str(script_source), script_source_sha256=digest(script_source),
        script_output=str(script_out), script_output_sha256=digest(script_out))
    out = ROOT/'reports/renderer/wp1422-link-tool-derivation-v1.json'
    assert not out.exists(); out.write_text(json.dumps(report, indent=2)+'\n')
    print('WP1422_LINK_TOOLS_DERIVED')


if __name__ == '__main__': main()
