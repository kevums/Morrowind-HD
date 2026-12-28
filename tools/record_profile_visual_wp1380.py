#!/usr/bin/env python3
"""Seal manual inspection notes against CLOSED, hash-verified runtime images.

Notes describe images already viewed; this tool does not infer visual success.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image
from assess_map_menu_wp1355 import records


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    review = json.loads(args.review.read_bytes())
    notes = json.loads(args.notes.read_bytes())
    assert review['closed_and_audited'] and review['original_runner_passed']
    assert review['scoped_checks'] == 40 and not review['original_failed_checks']
    assert not review['fatal_lines'] and not review['cell_enomem_lines'] and not review['ui_errors']
    evidence = Path(review['evidence'])
    identity = json.loads((evidence/'host-runtime-pid.json').read_bytes())
    profile = review['display_profile']
    assert notes['display_profile'] == profile
    size = {0:(1280,720), 1:(1920,1080), 2:(1280,1470), 3:(1280,720), 4:(1920,1080)}[profile]
    native = []
    for row in review['images']:
        path = Path(row['png'])
        assert digest(path) == row['png_sha256']
        with Image.open(path) as frame:
            assert frame.mode == 'RGB' and frame.size == size
            colors = frame.getcolors(frame.width*frame.height)
        initial_blue = next((n for n,color in colors if color == (32,64,255)),0)
        native.append(dict(png=str(path),sha256=row['png_sha256'],width=size[0],height=size[1],
            inspected_scene=notes['native'][row['ppm']],exact_initial_clear_rgb_pixels=initial_blue))
    assert set(notes['native']) == {r['ppm'] for r in review['images']}
    hosts = []
    for name, description in notes['host'].items():
        assert Path(name).name == name and name.startswith('host-') and name.endswith('.json')
        receipt = evidence/name
        row = json.loads(receipt.read_bytes())
        assert row['pid'] == identity['pid'] and not row['guest_log_read'] and not row['guest_memory_read']
        assert not row['native_framebuffer_proof'] and digest(row['png']) == row['png_sha256']
        hosts.append(dict(receipt=str(receipt),receipt_sha256=digest(receipt),png=row['png'],
            png_sha256=row['png_sha256'],inspected_scene=description,native_framebuffer_proof=False))
    tty = evidence/'TTY.log'
    gpu = evidence/'openmw_ps3_w1374_gpu_progress.txt'
    progress = records(gpu.read_text(encoding='utf-8-sig'),'OPENMW_PS3_FIRST_FRAME_GPU')
    flips = [r for r in progress if r['event'] == 'flip_complete']
    gpu_complete = bool(flips) and all(r['command_observed'] == r['backend_observed'] == r['queued_value'] for r in flips)
    result = dict(work_package='WP-1380-VISUAL',display_profile=profile,closed_and_audited=True,
        review_sha256=digest(args.review),notes_sha256=digest(args.notes),native_images=native,host_images=hosts,
        observations=notes['observations'],tty_sha256=digest(tty),first_frame_gpu_trace_sha256=digest(gpu),
        first_frame_gpu_completed_in_rpcs3=gpu_complete,
        no_main_clear_install_failure='OPENMW_PS3_MAIN_SCENE_CLEAR_INSTALL_FAILED' not in tty.read_text(encoding='utf-8-sig'),
        sequential_eye_alternation_visually_verified=False,full_stereo_validation_complete=False,
        local_map_correctness_accepted=False,controlled_performance_comparison=False,hardware_fps_verified=False,
        physical_ps3_evidence=False,hardware_freeze_resolved=False,hardware_package_promoted=False,tool_sha256=digest(__file__))
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(profile=profile,native=len(native),host=len(hosts),first_frame_gpu_completed=gpu_complete)))


if __name__ == '__main__': main()
