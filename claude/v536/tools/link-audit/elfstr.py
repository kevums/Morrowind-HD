import sys, os, hashlib, json
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
NAMES = ['glass-parts-off', 'untextured-retry-off', 'untextured-parts-on', 'swing-store-off', 'cell-ticks-all', 'left-ticks-all',
         'sink-ticks-all', 'interp-cache-off', 'hud-check', 'no-hud-fix', 'frame-cost-probes', 'pack-timing-baseline',
         'adaptive-single-step', 'bridge535-original', 'split-range-original', 'splitscreen-budget-off', 'actor-part-cull-off',
         'OPENMW_SWEEP_STALL', 'OPENMW_PS3_CLAUDE_TIMEBASE', 'OPENMW_PS3_CLAUDE_SWING_STORE', 'SSMP_VP_PRELOAD', 'SSMP_CLIP_INDEX',
         'r1-trace', 'learn-trace', 'reduced-zcull', 'adaptive-frame-time', 'ground-overlap-off', 'retained-part-cull-off',
         'unseen-objects-off', 'player-flat-on', 'tb_every=', 'hud_fix']
for link in ('psreal-balmora-delivery-v513-r527b', 'psreal-balmora-delivery-v513-split520-tide535a'):
    d = os.path.join(DIAG, link)
    cands = [f for f in os.listdir(d) if f.lower().endswith(('.elf', '.self', '.bin'))]
    print(link, 'files:', cands)
    p = os.path.join(d, 'game.elf')
    if not os.path.exists(p):
        print('  no game.elf'); continue
    data = open(p, 'rb').read()
    print('  game.elf bytes', len(data), 'sha', hashlib.sha256(data).hexdigest()[:16])
    print('  ', {n: data.count(n.encode()) for n in NAMES})
