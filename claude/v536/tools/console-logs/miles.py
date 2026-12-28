"""Milestone + heartbeat timeline for a session log. usage: miles.py <key> [name] [--hb N] (print every Nth heartbeat)"""
import sys
from common import *

args = sys.argv[1:]
key = args[0]
name = 'openmw-ps3-session.log'
hb_every = 1
i = 1
while i < len(args):
    if args[i] == '--hb':
        hb_every = int(args[i + 1]); i += 2
    else:
        name = args[i]; i += 1
QUIET = {'gpu_bytes', 'gpu_work', 'large_buffers', 'slab_classes', 'slab_heap', 'kernel_objects', 'kernel_objects_lw',
         'mutex_semaphores', 'native_cache', 'audio_pcm_wave_effect', 'audio_pcm_wave_mapped', 'audio_voice_pool',
         'slab_counters', 'slab_fallbacks', 'log_writer', 'log_rows', 'log_files', 'interp_cache', 'eh_lookups',
         'eh_lookups_more', 'cold_store', 'cold_store_more', 'exterior_horizon_resident',
         'exterior_projected_bounds_resident', 'exterior_projected_demand_resident', 'refused_draw', 'map_capture',
         'weather_sound_io', 'brightness_blend', 'brightness_night', 'rsx_heap_fail', 'preview_capture',
         'save_preview_memory', 'save_thumbnail_decode', 'save_thumbnail_ready', 'audio_ring_stall',
         'exterior_heap_reuse_admission', 'exterior_contact_reuse', 'exterior_visual_contact_restored', 'resource_reject'}
s = session(key, name)
n = 0
for r in s:
    ev = r.get('event')
    if ev in QUIET:
        continue
    if ev == 'heartbeat':
        n += 1
        if n % hb_every:
            continue
    print(f"{r['seq']:5d} {utc(r['us'])} {ev:<26.26} {r.get('phase',''):<22.22} K={mib(r['kernel']):7.2f} A={mib(r['arena']):7.2f} U={mib(r['used']):7.2f} F={mib(r['free']):6.2f} "
          f"a={r.get('a')} b={r.get('b')} c={r.get('c')} d={r.get('d')} L={r.get('lost')} | {r.get('detail','')!s:.60}")
