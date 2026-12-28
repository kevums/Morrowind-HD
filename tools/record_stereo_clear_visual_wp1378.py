#!/usr/bin/env python3
"""Seal the visually inspected CLOSED WP1378 captures and count clear-color pixels."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    review_path = ROOT/'reports/input/wp1378-trace-frame-packed-review-v1.json'
    review = json.loads(review_path.read_bytes())
    assert review['closed_and_audited'] and review['original_runner_passed']
    evidence = Path(review['evidence'])
    images = []
    scenes = {
        'openmw_ps3_wp1298_nearby_frame.ppm': 'Early world while buildings are still appearing',
        'openmw_ps3_wp1324_later_1.ppm': 'World with foreground NPC',
        'openmw_ps3_wp1324_later_2.ppm': 'World with buildings and blue horizon strip',
        'openmw_ps3_wp1324_later_3.ppm': 'Inventory with character and dagger in both eyes',
        'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm': 'Inventory with character and dagger in both eyes',
    }
    for row in review['images']:
        path = Path(row['png'])
        assert digest(path) == row['png_sha256']
        with Image.open(path) as image:
            assert image.mode == 'RGB' and image.size == (1280, 1470)
            pixels = image.tobytes()
        assert not any(pixels[1280*720*3:1280*750*3])
        counts = []
        for name, offset in (('left',0), ('right',750)):
            points = [(x,y) for y in range(720) for x in range(1280)
                if pixels[((y+offset)*1280+x)*3:((y+offset)*1280+x)*3+3] == bytes((32,64,255))]
            bounds = [min(x for x,y in points), min(y for x,y in points),
                max(x for x,y in points), max(y for x,y in points)] if points else None
            counts.append(dict(eye=name, exact_initial_clear_rgb_pixels=len(points), bounds_inclusive=bounds))
        images.append(dict(png=str(path), sha256=row['png_sha256'],
            inspected_scene=scenes[row['ppm']], blank_gap_verified=True, clear_color_counts=counts))
    hosts = []
    descriptions = ['PPU analysis', 'Stereo area loading', 'World', 'Inventory', 'Global map', 'World after closing map']
    for index, description in enumerate(descriptions,1):
        path = evidence/f'host-{index:04d}.json'
        row = json.loads(path.read_bytes())
        assert row['pid'] == 31468 and not row['guest_log_read'] and not row['native_framebuffer_proof']
        assert digest(row['png']) == row['png_sha256']
        hosts.append(dict(receipt=str(path), receipt_sha256=digest(path), png=row['png'],
            png_sha256=row['png_sha256'], inspected_scene=description, native_framebuffer_proof=False))
    trace_path = evidence/'openmw_ps3_w1378_stereo_clear.txt'
    trace_copy = ROOT/'reports/renderer/wp1378-stereo-clear-cpu-trace.txt'
    observation = json.loads((ROOT/'reports/renderer/wp1378-stereo-clear-observation-v1.json').read_bytes())
    assert digest(trace_path) == observation['trace_sha256']
    with trace_copy.open('xb') as stream:
        stream.write(trace_path.read_bytes())
    result = dict(work_package='WP-1378', closed_and_audited=True,
        review_sha256=digest(review_path), native_images=images, host_images=hosts,
        native_inventory_preview_visible_both_eyes=True, global_map_visible_host_only=True,
        post_menu_world_recovery_host_only=True, native_post_menu_world_capture=False,
        blue_strip_still_present=True, stereo_world_visual_accepted=False,
        local_map_correctness_accepted=False, hardware_fps_verified=False,
        physical_ps3_evidence=False, hardware_freeze_resolved=False,
        source_trace_copy=str(trace_copy), source_trace_sha256=digest(trace_copy),
        tool_sha256=digest(__file__))
    output = ROOT/'reports/input/wp1378-trace-stereo-visual-v1.json'
    with output.open('xb') as stream:
        stream.write((json.dumps(result,indent=2)+'\n').encode())
    print('WP1378_VISUAL_RECORD_SAVED native=5 host=6 blue_strip_persists=1 hardware_acceptance=0')


if __name__ == '__main__':
    main()
