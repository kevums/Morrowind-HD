#!/usr/bin/env python3
"""Seal the manually inspected, CLOSED WP1382 controller observation."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'reports/runtime/wp1382-chargen-rpcs3-0001'
OUTPUT = ROOT / 'reports/input/wp1382-chargen-visual-v1.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert not OUTPUT.exists()
    review_path = ROOT / 'reports/input/wp1382-chargen-review-v1.json'
    review = json.loads(review_path.read_bytes())
    assert review['closed_and_audited'] and review['scoped_runtime_checks_passed']
    assert review['pixel_fnv_verified'] and review['lossless_conversion_verified']
    assert all(review['observed_chargen_milestones'].values())
    assert len(review['controller_commands']) == len(review['controller_receipts']) == 87
    assert not review['physical_ps3_evidence']
    for path, expected in review['checked_files_sha256'].items():
        assert sha(Path(path)) == expected, path
    tty = (EVIDENCE / 'TTY.log').read_text(encoding='utf-8-sig')
    # The inherited token parser truncates the space-containing race name.
    # Preserve and check complete source lines without rewriting the frozen review.
    stages = []
    for line in tty.splitlines():
        if re.match(r'OPENMW_PS3_WP(?:1054|1059|1181)_CHARGEN ', line):
            stages.append(line)
    assert len(stages) == 12
    assert 'race=Dark Elf creation_stage=2 next_mode=world' in stages[3]
    assert 'class=Acrobat creation_stage=3 next_mode=world' in stages[7]
    assert 'birthsign=Elfborn creation_stage=4 next_mode=world' in stages[9]
    assert stages[-1].endswith('stage=review_accepted')

    identity_sha = sha(EVIDENCE / 'host-runtime-pid.json')
    captures = sorted(EVIDENCE.glob('host-[0-9][0-9][0-9][0-9].json'))
    assert [p.stem for p in captures] == [f'host-{i:04d}' for i in range(1, 94)]
    sealed = []
    for path in captures:
        receipt = json.loads(path.read_bytes())
        png = path.with_suffix('.png')
        assert receipt['pid'] == 1780 and receipt['window']['visible']
        assert receipt['host_identity_sha256'] == identity_sha
        assert receipt['png_sha256'] == sha(png)
        assert not any(receipt[key] for key in (
            'guest_log_read', 'guest_memory_read', 'native_framebuffer_proof'))
        sealed.append(dict(receipt=str(path), receipt_sha256=sha(path),
                           png=str(png), png_sha256=sha(png)))

    findings = [
        ([21], 'Navigation error: player fell back into the stair opening while turning too early.'),
        ([24, 25, 26, 27, 28, 29, 30, 31, 32, 33],
         'The solid-backed original stairs were mistaken for the exit ladder. These unsuccessful activations are not evidence of an engine door failure.'),
        ([40], 'Upper ship dining room reached using ordinary stick movement.'),
        ([45], 'Hatch tutorial visible; it correctly says to press Cross.'),
        ([46, 47], 'After command 41 dismissed the tutorial, camera/player viewpoint continued changing without a new command; helper receipts report neutral sticks.'),
        ([48, 49], 'A brief fresh stick pulse (command 42), followed by neutral, stopped the unintended viewpoint movement. Geometry remains stationary between these views.'),
        ([65, 66], 'Hatch target selected, then exterior ship deck loaded after Cross activation.'),
        ([72, 73, 74], 'Dock race dialog accepted via Square Done; census office appeared and guard moved aside.'),
        ([79, 80], 'Census and Excise Office door target selected, then its interior loaded after Cross.'),
        ([84, 85, 86], 'Socucius Ergalla selected; after his spoken line the class-method dialog appeared.'),
        ([87, 88], 'D-pad Down selected Pick from Class List; Cross opened the list with Acrobat selected.'),
        ([89], 'Square Done accepted Acrobat; birthsign list displayed The Apprentice.'),
        ([90], 'Review displays name 1, Dark Elf, Acrobat, The Apprentice and populated stats.'),
        ([91], 'Square Done accepted review; HUD bars and Stats Menu tutorial appeared.'),
        ([92], 'Following tutorial incorrectly instructs Right Clicking while gamepad is active.'),
        ([93], 'Release-papers tutorial visible after dismissing prior tutorials. Papers were not yet taken.'),
    ]
    for sequence in (40, 41, 42):
        assert review['controller_receipts'][sequence-1]['axes_neutral_after']
    assert review['controller_commands'][39]['axes'] == [0, 32767, -10000, 0]
    assert review['controller_commands'][40]['button'] == 'a'
    assert review['controller_commands'][41]['axes'] == [0, -18000, 12000, 0]
    native = Path(review['png'])
    assert sha(native) == review['png_sha256']
    result = dict(
        work_package='WP-1382', closed_and_audited=True,
        review_sha256=sha(review_path), seal_tool_sha256=sha(Path(__file__)),
        framebuffer_inspected=True, native_png=str(native), native_png_sha256=sha(native),
        native_inspection='Inspected verified lossless 1280x720 native frame: Socucius, furnished census office, HUD bars and release-papers tutorial visible after ordinary review acceptance.',
        movement_visually_verified=True, ordinary_chargen_review_accepted=True,
        ordinary_chargen_raw_records=stages,
        visible_character=dict(name='1', race='Dark Elf', character_class='Acrobat', birthsign='The Apprentice'),
        birthsign_internal_record='Elfborn',
        stale_motion_after_modal_observed=True, stale_motion_root_cause_confirmed=False,
        controller_tutorial_wording_complete=False, source_or_binary_changed=False,
        full_chargen_complete=False, release_papers_taken=False, census_release_complete=False,
        save_reload_tested=False, intro_movie_playback_validated=False,
        character_appearance_accepted=False, map_correctness_accepted=False,
        hardware_freeze_resolved=False, physical_ps3_evidence=False,
        stereo_timing_validated=False, performance_validated=False,
        production_baseline_promoted=False,
        host_images=sealed,
        manual_findings=[dict(host_frames=ids, inspection=note) for ids, note in findings],
        limitations='Host captures support navigation and visual milestones, not native framebuffer or PS3 performance claims. Only the final native image has FNV/lossless readback proof. One complete class-list route was observed; alternate races/classes, custom class, questionnaire, release paperwork and later gameplay remain untested.')
    OUTPUT.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1382_VISUAL_SEALED host_receipts=93 commands=87 native_frames=1 review_accepted=1 full_chargen=0 hardware=0')


if __name__ == '__main__':
    main()
