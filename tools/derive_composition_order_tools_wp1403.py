"""Derive exact-control native compile tools without changing shared builders."""
import json
from pathlib import Path

from prepare_composition_order_wp1403 import ROOT, digest
from prepare_save_preview_wp1391 import replace


def derive(name, text):
    text=text.replace('cell_load_trace', 'composition_order').replace('cell-load-trace','composition-order')
    text=text.replace('wp1402','wp1403').replace('WP1402','WP1403').replace('WP-1402','WP-1403')
    if name.startswith('control_'):
        return replace(text, 'Reproduce the retained native scene consumer before adding loader diagnostics.',
            'Reproduce the retained renderer consumer before composition reordering.')
    text=replace(text,'Compile bounded cell-load diagnostics with its exact retained control.',
        'Compile composition ordering with its exact retained renderer control.')
    text=replace(text,"'host_tests_passed','asan_ubsan','actual_trace_writer_tested',\n        'original_operations_retained','bounded_first_interior_trace','class_layout_unchanged','desktop_preprocessed_tokens_unchanged'",
        "'host_tests_passed','asan_ubsan','actual_composition_bodies_tested',\n        'unchanged_outside_composition_bind_and_texture','class_layout_unchanged',\n        'control_ordering_violation_detected','candidate_patch_before_bind'")
    text=replace(text,"    helper=watch(m['helper'],m['helper_sha256'])\n    watch(m['retained_helper'],m['helper_sha256'])\n",'')
    text=replace(text,"            assert set(previous)<=deps, 'No retained dependency may disappear'\n            assert str(helper) in deps",
        "            assert set(previous)==deps, 'Composition reordering must not change dependencies'")
    text=replace(text,"                    assert p==str(helper) or p.startswith('/home/kevums/.local/ps3dev-'),p\n                    watch(p,h)",
        "                    raise AssertionError('Unexpected dependency: '+p)")
    return text


def main():
    rows=[]
    for stem in ('control','compile'):
        source=ROOT/f'tools/{stem}_cell_load_trace_wp1402.py'
        output=ROOT/f'tools/{stem}_composition_order_wp1403.py'
        assert not output.exists()
        output.write_bytes(derive(source.name,source.read_text()).encode())
        rows.append(dict(source=str(source),source_sha256=digest(source),
            output=str(output),output_sha256=digest(output)))
    report=ROOT/'reports/input/wp1403-native-tool-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1403',files=rows,
        derivation_script=str(Path(__file__).resolve()),derivation_script_sha256=digest(__file__)),indent=2)+'\n').encode())
    print('WP1403_NATIVE_TOOLS_DERIVED count=2')


if __name__=='__main__': main()
