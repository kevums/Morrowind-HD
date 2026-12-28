#!/usr/bin/env python3
"""Seal inspected closed-run frames and compare the previous blue-clear defect."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    review_path = ROOT/'reports/input/wp1379-main-scene-frame-packed-review-v1.json'
    review = json.loads(review_path.read_bytes())
    assert review['closed_and_audited'] and review['original_runner_passed']
    assert review['scoped_checks'] == 40 and not review['original_failed_checks']
    assert not review['fatal_lines'] and not review['cell_enomem_lines'] and not review['ui_errors']
    evidence = Path(review['evidence'])
    scenes = {
        'openmw_ps3_wp1298_nearby_frame.ppm': 'Early world while buildings are still appearing',
        'openmw_ps3_wp1324_later_1.ppm': 'Loaded world with NPC in foreground and continuous sky/fog background',
        'openmw_ps3_wp1324_later_2.ppm': 'Loaded world with buildings, moving NPCs and continuous sky/fog background',
        'openmw_ps3_wp1324_later_3.ppm': 'Loaded world with buildings and continuous sky/fog background',
        'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm': 'Inventory with character, clothing and dagger in both eyes',
    }
    images = []
    for row in review['images']:
        path = Path(row['png'])
        assert digest(path) == row['png_sha256']
        with Image.open(path) as image:
            assert image.mode == 'RGB' and image.size == (1280, 1470)
            pixels = image.tobytes()
        assert not any(pixels[1280*720*3:1280*750*3])
        counts = []
        for eye, y0 in (('left', 0), ('right', 750)):
            points = [(x, y) for y in range(720) for x in range(1280)
                if pixels[((y+y0)*1280+x)*3:((y+y0)*1280+x)*3+3] == bytes((32, 64, 255))]
            bounds = [min(x for x, y in points), min(y for x, y in points),
                      max(x for x, y in points), max(y for x, y in points)] if points else None
            counts.append(dict(eye=eye, exact_initial_clear_rgb_pixels=len(points), bounds_inclusive=bounds))
        assert all(r['exact_initial_clear_rgb_pixels'] == 0 for r in counts)
        images.append(dict(png=str(path), sha256=row['png_sha256'], inspected_scene=scenes[row['ppm']],
                           blank_gap_verified=True, clear_color_counts=counts))
    assert len(images) == 5
    previous_path = ROOT/'reports/input/wp1378-trace-stereo-visual-v1.json'
    previous = json.loads(previous_path.read_bytes())
    prior_world = next(r for r in previous['native_images'] if r['png'].endswith('openmw_ps3_wp1324_later_2.verified.png'))
    assert digest(prior_world['png']) == prior_world['sha256']
    assert [r['exact_initial_clear_rgb_pixels'] for r in prior_world['clear_color_counts']] == [14167, 5615]
    hosts = []
    descriptions = ['PPU analysis', 'Stereo area loading', 'Loaded stereo world',
        'Inventory and character/weapon previews in both eyes', 'Global map in both eyes',
        'Local map with a small revealed central area; correctness not accepted', 'World after closing local map']
    for index, description in enumerate(descriptions, 1):
        path = evidence/f'host-{index:04d}.json'
        row = json.loads(path.read_bytes())
        assert row['pid'] == 5364 and not row['guest_log_read'] and not row['native_framebuffer_proof']
        assert digest(row['png']) == row['png_sha256']
        hosts.append(dict(receipt=str(path), receipt_sha256=digest(path), png=row['png'],
            png_sha256=row['png_sha256'], inspected_scene=description, native_framebuffer_proof=False))
    tty = (evidence/'TTY.log').read_text(encoding='utf-8-sig')
    assert 'OPENMW_PS3_MAIN_SCENE_CLEAR_INSTALL_FAILED' not in tty
    assert 'OPENMW_PS3_LEGACY_CLEAR_SUPPRESSED schema=1 mask=0x00004000 world_draws=0 baseline=0' in tty
    gpu_path = evidence/'openmw_ps3_w1374_gpu_progress.txt'
    gpu = gpu_path.read_text()
    assert 'event=flip_complete' in gpu and 'command_observed=3132 backend_observed=3132' in gpu
    result = dict(work_package='WP-1379', closed_and_audited=True,
        review_sha256=digest(review_path), native_images=images, host_images=hosts,
        prior_visual_record_sha256=digest(previous_path), prior_world_clear_rgb_counts=[14167, 5615],
        current_world_clear_rgb_counts=[0, 0], comparison_scope='Same fixture and camera; independent runs with moving NPCs',
        blue_strip_absent_in_inspected_native_scene=True, native_inventory_preview_visible_both_eyes=True,
        native_main_scene_clear_smoke_accepted=True, full_stereo_validation_complete=False,
        global_map_visible_host_only=True, local_map_visible_host_only=True,
        local_map_correctness_accepted=False, post_menu_world_recovery_host_only=True,
        native_post_menu_world_capture=False, no_main_clear_install_failure=True,
        empty_scene_legacy_clear_suppression_observed=True, tty_sha256=digest(evidence/'TTY.log'),
        first_frame_gpu_trace_sha256=digest(gpu_path), first_frame_gpu_completed_in_rpcs3=True,
        hardware_fps_verified=False, controlled_performance_comparison=False,
        physical_ps3_evidence=False, hardware_freeze_resolved=False, hardware_package_promoted=False,
        tool_sha256=digest(__file__))
    output = ROOT/'reports/input/wp1379-main-scene-stereo-visual-v1.json'
    with output.open('xb') as stream:
        stream.write((json.dumps(result, indent=2)+'\n').encode())
    print('WP1379_VISUAL_RECORD_SAVED native=5 host=7 world_blue_pixels=0,0 previous=14167,5615 hardware_acceptance=0')


if __name__ == '__main__': main()
