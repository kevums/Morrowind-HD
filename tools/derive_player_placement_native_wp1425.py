"""Reuse the latest transactional one-object build, with recorded substitutions."""
import ast
import json
from pathlib import Path
from prepare_player_placement_trace_wp1425 import ROOT,digest

def main():
    records=[]
    def derive(src,dst,edits):
        source=ROOT/src; target=ROOT/dst; assert not target.exists()
        text=source.read_text(); changes=[]
        for a,b in edits:
            n=text.count(a)
            if not n and (a,b) in common: continue
            assert n,(src,a)
            text=text.replace(a,b); changes.append(dict(old=a,new=b,count=n))
        if target.suffix=='.py': ast.parse(text)
        target.write_bytes(text.encode())
        records.append(dict(source=src,source_sha256=digest(source),target=dst,target_sha256=digest(target),changes=changes))
    common=[('save_preview_budget_v3_wp1422','player_placement_trace_wp1425'),
        ('save_preview_budget_v2_wp1422','player_placement_trace_wp1425'),
        ('wp1422-save-preview-budget','wp1425-player-placement'),('WP-1422','WP-1425'),('WP1422','WP1425')]
    derive('tools/compile_save_preview_budget_v2_wp1422.py','tools/compile_player_placement_trace_wp1425.py',common+[
        ('OUT as SOURCE, HELPER, digest','OUT as SOURCE, digest'),
        ('player-placement-native-objects-v2','player-placement-native-objects-v1'),
        ('player-placement-host-v3','player-placement-host-v1'),
        ("'actual_decoder', 'real_static_jpeg',\n        'actual_dialog_body', 'exact_observed_save_decoded', 'arena_exhaustion_and_recovery_tested',\n        'desktop_preprocessed_tokens_unchanged', 'native_headers_compiled'", "'actual_retained_writer', 'original_operations_retained', 'desktop_macro_calls_erased'"),
        ("        if row['relative'] != HELPER:\n            assert digest((controls | applied)[row['destination']]) == row['control_sha256']", "        assert digest((controls | applied)[row['destination']]) == row['control_sha256']"),
        ('mwgui/savegamedialog.cpp.obj','mwworld/worldimp.cpp.obj'),
        ("                        if role == 'candidate': expected.add(str(ROOT/HELPER))\n",''),
        ('Reproduce and rebuild every linked consumer of the bounded preview decoder.','Reproduce and rebuild the retained world placement consumer.')])
    derive('tools/build_save_preview_budget_v2_wp1422.py','tools/build_player_placement_trace_wp1425.py',common+[
        ('player-placement-nativepack-v2','player-placement-nativepack-v1'),
        ('player-placement-link-v2','player-placement-link-v1'),
        ('player-placement-native-objects-v2','player-placement-native-objects-v1'),
        ('player-placement-object-audit-v2','player-placement-object-audit-v1'),
        ('openmw-wp1422-v2-raw.elf','openmw-wp1425-v1-raw.elf'),
        ('Link the bounded-preview change','Link the placement diagnostic')])
    derive('tools/prepare_save_preview_budget_native_v2_wp1422.py','tools/prepare_player_placement_native_wp1425.py',common+[
        ("['savegamedialog.cpp.obj']","['worldimp.cpp.obj']"),
        ('openmw-wp1422-v2-raw.elf','openmw-wp1425-v1-raw.elf'),
        ('openmw-wp1422-v2-linked.elf','openmw-wp1425-v1-linked.elf'),
        ('openmw-wp1420-v2-raw.elf','openmw-wp1422-v2-raw.elf'),
        ('player-placement-link-audit-v2','player-placement-link-audit-v1'),
        ("replace('1369', '1422')","replace('1369', '1425')"),
        ('player-placement-isolated-nativepack-v2','player-placement-isolated-nativepack-v1'),
        ('openmw-wp1422-runtime-linked.elf','openmw-wp1425-runtime-linked.elf'),
        ('OPENMWPS3-W1422','OPENMWPS3-W1425'),
        ('preview_visual_fix_verified=False','placement_trace_runtime_verified=False'),
        ('Verify the bounded-preview link','Verify the placement diagnostic link')])
    derive('scripts/link-save-preview-budget-v2-wp1422.sh','scripts/link-player-placement-wp1425.sh',common+[
        ('player-placement-nativepack-v2','player-placement-nativepack-v1'),
        ('openmw-wp1422-v2-raw.elf','openmw-wp1425-v1-raw.elf')])
    report=ROOT/'reports/input/wp1425-native-tool-derivation-v1.json'; assert not report.exists()
    report.write_text(json.dumps(dict(work_package='WP-1425',derivations=records),indent=2)+'\n')
    print('WP1425_NATIVE_TOOLS_DERIVED')

if __name__=='__main__': main()
