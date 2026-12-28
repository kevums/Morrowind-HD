"""Step lists for P536Player.lua. Seconds are world time, so a slow and a fast build do the same work."""
from pathlib import Path
import json
DOCK = dict(op='goto', x=142915.56, y=38150.83, z=107, yaw=-0.1814)   # Sadrith Mora, east dock, gondola beside it


def report(label, **more):
    return dict(op='report', label=label, **more)


def phase(label, seconds, throttle=0, steer=0, settle=0):
    """Drive `seconds`, timed on its own; `settle` seconds before are not counted."""
    steps = [dict(op='drive', throttle=throttle, steer=steer, s=settle, keep=True)] if settle else []
    return steps + [dict(op='clear'), dict(op='drive', label=label, throttle=throttle, steer=steer, s=seconds, keep=True),
                    report(label)]


def boarding(times=5):
    """Memory and frame time of getting on and off, with a full camera cycle each time."""
    steps = [DOCK, dict(op='wait', s=10), dict(op='clear'), dict(op='wait', s=5), report('foot'),
             dict(op='mark', name='before')]
    for n in range(1, times + 1):
        steps += [dict(op='wait', s=1), dict(op='clear'), dict(op='board'), dict(op='wait', s=3),
                  report(f'board{n}', raw=True), dict(op='mark', name=f'seated{n}'), dict(op='wait', s=1), dict(op='clear')]
        steps += [dict(op='view'), dict(op='wait', s=1)] * 3
        steps += [report(f'views{n}', raw=True), dict(op='mark', name=f'viewed{n}'), dict(op='wait', s=1), dict(op='clear'),
                  dict(op='release'), dict(op='wait', s=3), report(f'leave{n}', raw=True), dict(op='mark', name=f'free{n}')]
    return dict(steps=steps)


def first():
    """The first boarding, first look at every view and first leaving after a start, late enough for the sampler; then once more."""
    steps = [DOCK, dict(op='wait', s=36), dict(op='clear'), dict(op='wait', s=5), report('foot'), dict(op='mark', name='before')]
    for n in (1, 2):
        steps += [dict(op='wait', s=1), dict(op='clear'), dict(op='board', name=f'board{n}'), dict(op='wait', name=f'board{n}', s=4),
                  report(f'board{n}', raw=True), dict(op='mark', name=f'seated{n}'), dict(op='wait', s=1), dict(op='clear')]
        steps += [dict(op='view', name=f'views{n}'), dict(op='wait', name=f'views{n}', s=1.5)] * 3
        steps += [report(f'views{n}', raw=True), dict(op='mark', name=f'viewed{n}'), dict(op='clear')]
        steps += [dict(op='drive', name=f'row{n}', throttle=1, s=4, keep=True), dict(op='drive', name=f'row{n}', throttle=0, s=1.5, keep=True),
                  report(f'row{n}', raw=True), dict(op='clear'), dict(op='release', name=f'leave{n}'), dict(op='wait', name=f'leave{n}', s=3),
                  report(f'leave{n}', raw=True), dict(op='mark', name=f'free{n}')]
    return dict(steps=steps)


def ride():
    """On foot, seated, open water, turning beside the dock, a shoal, a rock, backing out."""
    return dict(steps=[
        DOCK, dict(op='wait', s=12), *phase('foot', 10),
        dict(op='board'), dict(op='wait', s=5), *phase('seated', 10),
        *phase('dockturn', 8, steer=1),
        dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=2), *phase('open', 9, throttle=1, settle=3),
        dict(op='pose', x=142586, y=42000, yaw=-0.05), dict(op='wait', s=4), *phase('shoal', 14, throttle=1),
        dict(op='pose', x=142120, y=46450, yaw=-0.073), dict(op='wait', s=6), *phase('rock', 14, throttle=1),
        *phase('turn', 8, steer=1), *phase('back', 6, throttle=-1),
        dict(op='release'), dict(op='wait', s=2), report('coast')])


def pack(times=4, scale=1):
    """The inventory window with a full pack: open, scroll list and grid, close, several times."""
    steps = [DOCK, dict(op='wait', s=20), dict(op='clear'), dict(op='wait', s=8), report('foot'), dict(op='mark', name='before'),
             dict(op='pack', scale=scale), dict(op='wait', s=4), dict(op='clear'), dict(op='wait', s=6), report('packed'),
             dict(op='mark', name='packed')]
    for n in range(1, times + 1):
        steps += [dict(op='open', s=2), report(f'open{n}', raw=40), dict(op='mark', name=f'open{n}'), dict(op='wait', s=2),
                  dict(op='clear'), dict(op='wait', s=3), report(f'idle{n}'),
                  dict(op='view', grid=False), dict(op='clear'), dict(op='scroll', frames=30), report(f'list{n}', raw=60),
                  dict(op='view', grid=True), dict(op='clear'), dict(op='scroll', frames=30), report(f'grid{n}', raw=60),
                  dict(op='mark', name=f'used{n}'), dict(op='wait', s=1), dict(op='close', s=3), report(f'close{n}', raw=40),
                  dict(op='mark', name=f'closed{n}'), dict(op='wait', s=2)]
    return dict(steps=steps, needs='inventory')


def browse(times=2, scale=1):
    """The same window as a player uses it: the list one row a frame, the grid one row every other frame."""
    steps = [DOCK, dict(op='wait', s=16), dict(op='pack', scale=scale), dict(op='wait', s=6), dict(op='clear'), dict(op='wait', s=5),
             report('packed')]
    for n in range(1, times + 1):
        steps += [dict(op='open', s=2), report(f'open{n}', raw=40), dict(op='wait', s=1), dict(op='clear'), dict(op='wait', s=2),
                  report(f'idle{n}'),
                  dict(op='clear'), dict(op='cats', frames=72, every=6), report(f'cats{n}', raw=70),
                  dict(op='clear'), dict(op='renew', frames=36, every=6), report(f'renew{n}', raw=40),
                  dict(op='view', grid=False), dict(op='clear'), dict(op='glide', frames=60, every=1), report(f'row{n}', raw=60),
                  dict(op='clear'), dict(op='scroll', frames=12), report(f'jump{n}', raw=30),
                  dict(op='tip', s=1), dict(op='clear'), dict(op='tip', s=3), report(f'tip{n}'),
                  dict(op='clear'), dict(op='walk', frames=60, every=2), report(f'walk{n}', raw=60), dict(op='untip'),
                  dict(op='view', grid=True), dict(op='clear'), dict(op='glide', frames=30, every=2), report(f'cells{n}', raw=60),
                  dict(op='clear'), dict(op='scroll', frames=12), report(f'leap{n}', raw=30),
                  dict(op='tip', s=1), dict(op='clear'), dict(op='tip', s=3), report(f'gtip{n}'),
                  dict(op='clear'), dict(op='walk', frames=60, every=2), report(f'gwalk{n}', raw=60), dict(op='untip'),
                  dict(op='wait', s=1), dict(op='close', s=3), report(f'close{n}', raw=40), dict(op='wait', s=2)]
    return dict(steps=steps, needs='inventory')


def idle(scale=1):
    """What the open window costs while nothing is touched, with the mod's window or the game's own (mask 2): see phases.py."""
    steps = [DOCK, dict(op='wait', s=14), dict(op='wait', name='foot', s=10), dict(op='pack', scale=scale), dict(op='wait', s=6),
             dict(op='wait', name='packed', s=14)]
    for n in (1, 2, 3):
        steps += [dict(op='clear'), dict(op='open', stock=True, s=2), report(f'open{n}', raw=30), dict(op='wait', s=2), dict(op='clear'),
                  dict(op='wait', name=f'idle{n}', s=16), report(f'idle{n}'), dict(op='close', s=2), dict(op='wait', name=f'closed{n}', s=12)]
    return dict(steps=steps, needs='any')


def look():
    """Pictures of the window for a comparison by eye; run shots.py beside it."""
    steps = [DOCK, dict(op='wait', s=16), dict(op='pack', scale=1), dict(op='wait', s=6), dict(op='open', s=3)]
    for grid, name in ((False, 'list'), (True, 'grid')):
        steps += [dict(op='view', grid=grid), dict(op='place', part=0.0), dict(op='shot', name=name + '-top'),
                  dict(op='place', part=0.37), dict(op='shot', name=name + '-middle'),
                  dict(op='place', part=1.0), dict(op='shot', name=name + '-end'),
                  dict(op='place', part=0.0), dict(op='tip', s=1, index=6), dict(op='shot', name=name + '-tip'),
                  dict(op='walk', frames=60, every=2), dict(op='shot', name=name + '-walked'), dict(op='untip')]
    steps += [dict(op='view', grid=False), dict(op='place', part=0.0), dict(op='shot', name='list-again'), dict(op='close', s=3),
              dict(op='shot', name='closed')]
    return dict(steps=steps, needs='inventory')


def pad(seq, label=None, after=1.2):
    """Sticks and buttons on the virtual gamepad (go.py --pad); see padfeed.py. After the last segment `after` seconds."""
    return dict(op='pad', seq=seq, label=label or seq.replace(' ', '_'), s=round(sum(float(x.rsplit('@', 1)[1]) for x in seq.split()) + after, 2))


def helm():
    """The boat's camera and controls with real sticks and buttons: every view, limits, rowing, cruise, menus, save and load."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='board'), dict(op='wait', s=5), dict(op='state', label='boarded')]

    def looks(name):
        return [dict(op='shot', name=name), pad('rx=1@3.2 n@0.3', name + '-right'), pad('rx=-1@6.0 n@0.3', name + '-left'),
                pad('ry=1@2.2 n@0.3', name + '-up'), dict(op='shot', name=name + '-up'), pad('ry=-1@3.6 n@0.3', name + '-down'),
                dict(op='shot', name=name + '-down'), pad('b=RS@0.7 n@0.3', name + '-level'), dict(op='shot', name=name + '-level')]
    steps += looks('chase') + [pad('b=RS@0.15', 'to-first')] + looks('first') + [pad('b=RS@0.15', 'to-native')] + looks('native')
    steps += [pad('b=RS@0.15', 'to-chase'), dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=4)]
    steps += [pad('ly=1@4', 'row'), pad('ly=1,rx=0.6@2.5 n@0.3', 'row-look'), pad('ly=1,lx=1@4', 'row-turn'), pad('b=RS@0.7', 'level'),
              pad('lx=1@3', 'turn-only'), pad('ly=-1@3', 'back')]
    steps += [pad('ly=1@1.5 b=RS@0.15 ly=1@2 b=RS@0.15 ly=1@2 b=RS@0.15 ly=1@1.5', 'views-while-rowing'),
              pad('ly=1@1.5 ly=1,b=LS@0.2 n@4', 'cruise-on'), pad('rx=1@1.2 n@2', 'cruise-look'), dict(op='shot', name='cruise'),
              pad('b=LS@0.2 n@3', 'cruise-off')]
    steps += [pad('b=B@0.2 n@3 b=B@0.2 n@1', 'inventory'), dict(op='state', label='after-inventory'),
              pad('b=START@0.2 n@3 b=START@0.2 n@1', 'menu'), dict(op='state', label='after-menu'), dict(op='shot', name='after-menu')]
    steps += [pad('b=RS@0.15', 'to-first-2'), pad('rx=0.5@0.6 n@0.3', 'turned'), dict(op='state', label='before-save'), dict(op='save'), dict(op='load'),
              dict(op='wait', s=6), dict(op='state', label='after-load'), dict(op='shot', name='after-load'), dict(op='forget')]
    steps += [pad('ly=1@3', 'row-after-load'), pad('b=RS@0.15 n@0.8 b=RS@0.15', 'to-chase-2'), dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=3),
              pad('b=A@0.15', 'stand-up'), dict(op='wait', s=3), dict(op='state', label='standing'), pad('ly=0.3@0.6 n@0.3', 'step'),
              dict(op='shot', name='standing'), dict(op='board'), dict(op='wait', s=4), dict(op='state', label='boarded-again'), dict(op='release'), dict(op='wait', s=3),
              dict(op='state', label='released')]
    return dict(steps=steps)


def shown():
    """Both mods once in one display profile: board, row, every view, the window as list and grid. Pictures and counters."""
    steps = [DOCK, dict(op='wait', s=14), report('foot'), dict(op='shot', name='foot'), dict(op='board'), dict(op='wait', s=5), report('boarded')]
    steps += [pad('ly=1@3', 'row'), dict(op='shot', name='chase'), pad('b=RS@0.2 n@0.8 ly=1@2', 'to-first'), dict(op='shot', name='first'),
              pad('b=RS@0.2 n@0.8 ly=1,lx=1@2', 'to-native'), dict(op='shot', name='native'), pad('b=RS@0.2 n@0.8', 'to-chase'), report('views'),
              dict(op='release'), dict(op='wait', s=4), dict(op='state', label='ashore'), report('left')]
    window = pad('b=B@0.4 n@7 b=DOWN@0.3 n@1 b=DOWN@0.3 n@3.5 b=RB@0.4 n@4.5 r2=1@0.4 n@4.5 l2=1@0.4 n@4.5 b=B@0.4 n@3', 'window')
    window.update(op='window', list=[dict(at=6, name='inventory'), dict(at=11.5, name='third-item'), dict(at=16, name='weapons'), dict(at=20.6, name='next-tab'), dict(at=25.6, name='tab-back')])
    steps += [window, dict(op='wait', s=4), dict(op='shot', name='after'), dict(op='state', label='after'), report('dock')]
    # people close by (their stored pose), and the window once more after travelling
    again = pad('b=B@0.4 n@7 b=DOWN@0.3 n@1 b=B@0.4 n@3', 'window-again')
    again.update(op='window', list=[dict(at=6, name='inventory-again')])
    steps += [dict(op='clear'), dict(op='crowd', cell='Balmora, Council Club', s=4), dict(op='wait', s=8), dict(op='shot', name='people'),
              dict(op='wait', s=3), dict(op='shot', name='people-later'), report('people'), again, dict(op='wait', s=3), report('end')]
    return dict(steps=steps)


def row():
    """Pictures in mid-stroke in all three views: forward, turning, reversing; in first person also level and looking at the hands."""
    def stroke(seq, name, times):
        step = pad(seq, name)
        step['shots'] = [dict(at=at, name=f'{name}-{n}') for n, at in enumerate(times, 1)]
        return step
    steps = [DOCK, dict(op='wait', s=12), dict(op='board'), dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=4)]
    for name in ('chase', 'first', 'native'):
        steps += [dict(op='shot', name=name + '-rest'), stroke('ly=1@7.5', name + '-row', (2.5, 3.6, 4.7, 5.8)),
                  stroke('ly=1,lx=1@4', name + '-turn', (1.5, 2.6)), stroke('ly=-1@4', name + '-back', (1.5, 2.6))]
        if name == 'first':
            steps += [stroke('ry=1@0.33 ly=1@7', 'first-level', (2.0, 3.1, 4.2, 5.3)), stroke('b=RS@0.7 ry=-1@0.33 ly=1@7', 'first-hands', (3.0, 4.1, 5.2, 6.3)),
                      pad('b=RS@0.7', 'first-centre')]
        steps += [dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=3), pad('b=RS@0.2', 'next-view')]
    steps += [dict(op='release'), dict(op='wait', s=3), dict(op='state', label='released')]
    return dict(steps=steps)


def uses():
    """The inventory by its buttons: tabs, categories, equip, favourite, drag and drop, a chest, a merchant. Text and pictures.
    Presses are long enough for frames of 0.2 s: at 0.15 s 5.35 missed one of them."""
    def see(name):
        return [dict(op='dump', label=name), dict(op='shot', name=name, s=4)]
    steps = [DOCK, dict(op='wait', s=16), dict(op='pack', scale=1), dict(op='wait', s=6), dict(op='dump', label='packed')]
    steps += [pad('b=B@0.35', 'open', 3), *see('opened'), pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22 n@0.5 b=DOWN@0.22', 'down', 2), *see('third')]
    for n in range(1, 5):   # All -> Weapon -> Armor -> Clothing -> Potion
        steps += [pad('b=RB@0.35', f'category{n}', 1.5), *see(f'category{n}')]
        if n < 4:
            steps += [pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22', f'pick{n}'), pad('b=A@0.35', f'cross{n}', 2), *see(f'cross{n}')]
    steps += [pad('b=LB@0.35', 'category-back', 1.5), *see('category-back'), pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22', 'pick-favourite'),
              pad('b=Y@0.35', 'favourite', 2), *see('favourite'), pad('b=X@0.35', 'square', 2), *see('square'), pad('b=B@0.35', 'circle', 2), *see('circle')]
    steps += [dict(op='close', s=2), dict(op='dump', label='closed'), pad('b=B@0.35', 'open-again', 3), *see('opened-again')]
    for n in range(1, 5):
        steps += [pad('r2=1@0.35', f'tab{n}', 2), *see(f'tab{n}')]
    steps += [dict(op='close', s=2)]
    goods = [['iron longsword', 1], ['iron_cuirass', 2], ['ingred_kwama_cuttle_01', 7], ['p_restore_health_s', 3], ['misc_com_bottle_01', 4],
             ['bk_a1_1_directionscaiuscosades', 1], ['common_shirt_01', 1], ['repair_prongs', 2]]
    steps += [dict(op='make', id='com_chest_02', goods=goods), dict(op='with', mode='Container', s=3), *see('chest'),
              pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22', 'chest-down'), *see('chest-down'), pad('b=A@0.35', 'chest-cross', 2), *see('chest-cross'),
              pad('b=X@0.35', 'chest-square', 2), *see('chest-square'), pad('b=BACK@0.35', 'chest-switch', 1.5), *see('chest-switch'),
              pad('b=DOWN@0.22', 'mine-down'), pad('b=X@0.35', 'mine-square', 2), *see('mine-square'), dict(op='close', s=2), dict(op='dump', label='chest-closed')]
    steps += [dict(op='make', id="ra'virr", npc=True, goods=goods + [['gold_001', 400]]), dict(op='with', mode='Barter', s=3), *see('barter'),
              pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22', 'barter-down'), pad('b=A@0.35', 'barter-cross', 2), *see('barter-cross'),
              pad('b=X@0.35', 'barter-square', 2), *see('barter-square'), pad('b=BACK@0.35', 'barter-switch', 1.5), pad('b=DOWN@0.22 n@0.5 b=DOWN@0.22', 'sell-down'),
              pad('b=A@0.35', 'sell-cross', 2), *see('sell-cross'), dict(op='close', s=2), dict(op='dump', label='barter-closed')]
    return dict(steps=steps, needs='inventory')


def sides():
    """At a chest and at a merchant: which window gets the buttons? The order of opening changes from start to start, so run it often."""
    goods = [['iron longsword', 1], ['iron_cuirass', 2], ['p_restore_health_s', 3]]
    steps = [DOCK, dict(op='wait', s=8), dict(op='make', id='com_chest_02', goods=goods)]
    steps += [dict(op='with', mode='Container', s=2), dict(op='close', s=1)] * 2
    steps += [dict(op='make', id="ra'virr", npc=True, goods=goods + [['gold_001', 400]])]
    steps += [dict(op='with', mode='Barter', s=2), dict(op='close', s=1)] * 2
    return dict(steps=steps, needs='inventory')


GOODS = [['iron longsword', 1], ['iron_cuirass', 2], ['ingred_kwama_cuttle_01', 7], ['p_restore_health_s', 3], ['misc_com_bottle_01', 4],
         ['bk_a1_1_directionscaiuscosades', 1], ['common_shirt_01', 1], ['repair_prongs', 2]]


def sharelive():
    """A companion, played by hand with live.py for two minutes: where does an item go that is carried to the other side?"""
    def look(name):
        return [dict(op='dump', label=name), dict(op='look', label=name)]
    return dict(steps=[DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.1), dict(op='wait', s=3),
                       dict(op='make', id="ra'virr", npc=True, goods=GOODS), *look('before'), dict(op='with', mode='Companion', s=3),
                       dict(op='shot', name='companion', s=3), *look('open'),
                       *[s for n in range(1, 9) for s in (dict(op='wait', s=20), *look(f'live{n}'))],
                       dict(op='close', s=2), *look('closed')], needs='inventory')


def buttonsshare():
    """Merchant: sell one and some, change the offer, offer. Companion: give, take some, carry to the other side, put back, equip,
    stats, the pack afterwards, a pocket."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    other = lambda name: pad('r2=1@0.2', name, 1.4)
    steps = fill + [dict(op='make', id="ra'virr", npc=True, goods=STACKS + [['gold_001', 400]]),
        dict(op='with', mode='Barter', s=2), *_see('merchant', False), other('my-goods'), *_see('my-goods'), _press('A', 'sell', 2), *_see('sell'),
        pad(f'r2=1@0.6 r2=1,b=RIGHT@{TAP} r2=1@0.2', 'haggle', 1), *_see('haggle'), _press('X', 'offer', 2), *_see('offer'), dict(op='close', s=1.5)]
    steps += [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2), *_see('companion', False),
        _down(2, 'to-potions'), _press('A', 'some', 1.6), pad(f'b=LEFT@{TAP}', 'one-less', 1), *_see('one-less'), _press('A', 'some-ok', 1.6), *_see('some-ok', False),
        other('mine'), _press('A', 'give', 2), *_see('give'),
        _press('X', 'carry', 1.6), *_see('carry'), other('carry-over'), *_see('carry-over'), _press('A', 'carry-down', 2), *_see('carry-down'),
        _press('X', 'carry2', 1.6), *_see('carry2', False), _press('B', 'carry2-back', 1.6), *_see('carry2-back'),
        other('mine2'), _press('RS', 'equip', 2), *_see('equip', False), other('theirs'), _press('Y', 'stats', 2), *_see('stats'), _press('B', 'stats-closed', 1.6), *_see('stats-closed'),
        _press('B', 'left', 2), *_see('left', False), dict(op='close', s=1), dict(op='open', s=2), *_see('pack-after'), dict(op='close', s=1.5)]
    steps += [dict(op='make', id="ra'virr", npc=True, dx=150, dy=0, goods=STACKS), dict(op='with', mode='Container', s=2), *_see('pocket'),
        _press('X', 'pocket-square', 1.5), *_see('pocket-square', False), other('pocket-mine'), *_see('pocket-mine'), _press('B', 'pocket-closed', 1.5), *_see('pocket-closed', False)]
    return dict(steps=steps, needs='inventory')


def buttonsmore():
    """A mercenary who loses by the trade: the warning on leaving, back to the window, leaving for good. Give a changed count. The icon
    grid with the D-pad. A merchant: a favorite is not sold, a refused offer, the window again after a sale. A pocket with Cross."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    other = lambda name: pad('r2=1@0.2', name, 1.4)
    many = [[name, 1 + n % 3] for n, name in enumerate(('iron longsword', 'common_shirt_01', 'p_restore_health_s', 'ingred_kwama_cuttle_01', 'misc_com_bottle_01',
        'iron dagger', 'common_pants_01', 'common_shoes_01', 'p_restore_fatigue_s', 'ingred_bread_01', 'misc_com_wood_spoon_01', 'repair_prongs', 'pick_apprentice_01',
        'probe_apprentice_01', 'common_ring_01', 'common_amulet_01', 'torch', 'gold_001'))]
    steps = fill + [dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), *_see('calvus'),
        _press('A', 'take-sword', 2), *_see('take-sword', False), _press('B', 'leave-loss', 2), *_see('warning'),
        pad('b=RIGHT@0.25 n@0.5 b=DOWN@0.25 n@0.4', 'to-second', 0.6), *_see('second'), _press('A', 'stay', 2), *_see('stay'),
        _down(2, 'to-cuttle'), pad(f'r2=1@0.5 r2=1,b=A@{TAP} r2=1@0.2', 'all-potions', 1.4), *_see('all-potions', False),
        other('mine'), pad(' '.join(['b=RB@0.22 n@0.6'] * 4), 'potions', 1), _down(4, 'to-mine'), *_see('potions'),
        _press('A', 'give-some', 1.6), pad(f'b=LEFT@{TAP}', 'one-less', 1), *_see('one-less'), _press('A', 'given', 2), *_see('given'),
        dict(op='view', grid=True), dict(op='wait', s=1), *_see('grid'), pad('b=RIGHT@0.22 n@0.5 b=RIGHT@0.22 n@0.5', 'grid-right', 1), *_see('grid-right'),
        pad('b=DOWN@0.22 n@0.5', 'grid-down', 1), *_see('grid-down', False), dict(op='view', grid=False), dict(op='wait', s=1),
        _press('B', 'leave2', 2), *_see('warning2', False), _press('A', 'quit', 2.5), *_see('quit'), dict(op='close', s=1.5)]
    steps += [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS + [['gold_001', 400]]), dict(op='with', mode='Barter', s=2), other('my-goods'),
        _press('Y', 'favorite', 1.5), *_see('favorite', False), _press('A', 'sell-favorite', 1.5), *_see('sell-favorite'), _press('Y', 'no-favorite', 1.2),
        _press('A', 'sell', 1.6), pad(' '.join(['r2=1@0.5'] + [f'r2=1,b=RIGHT@{TAP} r2=1@0.3'] * 8 + ['n@0.1']), 'too-much', 1), _press('X', 'refused', 0.7),
        dict(op='shot', name='refused', s=2), *_see('refused', False), _press('B', 'left', 1.5), *_see('left', False), dict(op='close', s=1),
        dict(op='with', mode='Barter', s=2), *_see('again'), _press('A', 'buy', 1.6), _press('X', 'bought', 2), *_see('bought', False), dict(op='close', s=1),
        dict(op='with', mode='Barter', s=2), *_see('after-sale', False), dict(op='close', s=1.5)]
    steps += [dict(op='make', id="ra'virr", npc=True, dx=150, dy=0, goods=many), dict(op='with', mode='Container', s=2), *_see('pocket'),
        _press('A', 'steal', 2), *_see('steal'), dict(op='close', s=1.5), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')


def quitting():
    """A mercenary who lost by the trade is let go: the first button of the game's own box (DualShock 3). The mod's bar steps aside."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    return dict(steps=fill + [dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), *_see('calvus'),
        _press('A', 'take-sword', 2), *_see('take-sword', False), _press('B', 'leave-loss', 2), *_see('warning'), _press('A', 'quit', 2.5), *_see('quit'),
        dict(op='close', s=1.5), dict(op='with', mode='Companion', s=2), *_see('again'), dict(op='close', s=1), dict(op='dump', label='end')], needs='inventory')


def moveoffer():
    """The owner's controllers at a merchant: an offer the merchant takes, one he cannot pay, one he refuses; each message in a picture
    (shown for under three seconds, so the picture comes about 1.3 s after the button)."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    offer = lambda name: [pad('n/b=X@0.2', name, 0.1), dict(op='shot', name=name, s=2.4), *_see(name + '-after', False)]
    trade = lambda: dict(op='with', mode='Barter', s=2)
    steps = fill + [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS + [['gold_001', 400]]), trade(), *_see('merchant', False),
        _under('Trade', 1), _wand(f'b=A@{TAP}', 'buy'), _under('Inventory', 4), _wand(T, 'sell'), *_see('sell'), *offer('taken'), dict(op='close', s=1),
        trade(), *_see('second', False), _under('Inventory', 12), _wand(f'b=A@{TAP}', 'sell-dear'), *_see('dear', False), *offer('too-dear'),
        _wand(f'b=B@{TAP}', 'left', 1.5), dict(op='close', s=1), trade(), *_see('third', False), _under('Inventory', 4), _wand(T, 'sell-cheap'), *_see('cheap', False),
        _under('Trade', x=342, y=586), _wand(T, 'max'), *_see('max'), *offer('greedy'), _wand(f'b=B@{TAP}', 'gone', 1.5), *_see('gone', False),
        dict(op='close', s=1),
        # Circle while the game's own warning lies over the windows: nothing may happen, the box asks for an answer
        dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), _under('Companion', 1), _wand(f'b=A@{TAP}', 'loss', 2),
        _wand(f'b=B@{TAP}', 'leave', 2), *_see('box'), _wand(f'b=B@{TAP}', 'circle1', 1.5), _wand(f'b=B@{TAP}', 'circle2', 1.5), _wand(f'b=X@{TAP}', 'square', 1), _wand(f'b=Y@{TAP}', 'triangle', 1),
        *_see('box-after'), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')


def _pointer(name, mode=None, target=False, seq='lx=0.5,ly=-0.5@0.6', corner=True):
    """One window of the game: open it by its mode, push the pointer into the upper left corner and from there by SEQ, one picture."""
    steps = [dict(op='mode', mode=mode, target=target, s=2)] if mode else []
    return steps + [pad(('lx=-1,ly=1@1.4 n@0.2 ' if corner else '') + seq + ' n@0.2', name, 0.2), dict(op='shot', name=name, s=2.2)]


SERVICE = (('Travel', 'selvil sareloth'), ('Training', 'ajira'), ('SpellBuying', 'estirdalin'), ('MerchantRepair', 'wayn'), ('Enchanting', 'galbedir'),
           ('SpellCreation', 'estirdalin'), ('Dialogue', 'ajira'))


def padtour():
    """DualShock 3: does the stick move a pointer on each screen? Pause menu, Options, tabs, every window of the game; one picture each."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=2)]
    steps += [pad('b=START@0.3', 'start', 2.5), *_pointer('pause'), pad('b=B@0.3', 'back', 1.5), dict(op='close', s=1)]
    steps += [pad('b=B@0.3', 'pack-open', 2.5), *_pointer('inventory')]
    for name in ('tab1', 'tab2', 'tab3'):
        steps += [pad('r2=1@0.3', name + '-r2', 2), *_pointer(name)]
    steps += [dict(op='close', s=1)]
    for mode in ('Journal', 'Rest', 'QuickKeysMenu', 'LevelUp', 'Alchemy', 'Recharge', 'Repair', 'ChargenName', 'ChargenRace', 'ChargenClass', 'ChargenClassPick',
                 'ChargenClassCreate', 'ChargenBirth', 'ChargenClassReview'):
        steps += [*_pointer(mode.lower(), mode), dict(op='close', s=1)]
    for mode, who in SERVICE:
        steps += [dict(op='make', id=who, npc=True, dy=-150, goods=STACKS[:1]), *_pointer(mode.lower(), mode, True), dict(op='close', s=1)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


ITEMS = (('Alchemy', 'apparatus_a_mortar_01'), ('Recharge', 'Misc_SoulGem_Petty'), ('Repair', 'hammer_repair'), ('Book', 'bk_BriefHistoryEmpire1'), ('Scroll', 'sc_paper plain'))


def _clicked(mode, s, target=None, item=None, name=None):
    """A window that stays until the pad has closed it (aim.py), or for s seconds."""
    first = [dict(op='make', id=target, npc=True, dy=-150, goods=STACKS[:1])] if target else [dict(op='make', item=item)] if item else []
    return first + [dict(op='mode', mode=mode, target=bool(target), s=1.2, **({'item': item} if item else {})), dict(op='hold', name=name or mode, s=s), dict(op='close', s=0.6)]


def padclicks(part=0):
    """DualShock 3 with eyes (aim.py): every window opens and waits until a click of the pointer has closed it. Services and items come twice, first
    for a look. part 0: the windows without a partner, then the services; 1: item windows, a mercenary's warning, the character windows."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1)]
    if part == 0:
        for mode in ('Journal', 'Rest', 'QuickKeysMenu', 'LevelUp'):
            steps += _clicked(mode, 45)
        for mode, who in SERVICE:
            steps += _clicked(mode, 5, who, name='look' + mode)
        for mode, who in SERVICE:
            steps += _clicked(mode, 45, who)
    else:
        for mode, item in ITEMS:
            steps += _clicked(mode, 5, item=item, name='look' + mode)
        for mode, item in ITEMS:
            steps += _clicked(mode, 60, item=item)
        steps += [dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), _press('A', 'take-sword', 2), _press('B', 'leave-loss', 2),
                  dict(op='hold', name='Warning', s=90), dict(op='close', s=0.6)]
        for mode in ('ChargenClass', 'ChargenRace', 'ChargenClassPick', 'ChargenBirth'):
            steps += _clicked(mode, 20)
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def padlast():
    """By hand (aim.py): the windows whose clicks were not proven before."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), *_clicked('Rest', 45)]
    for mode, item in ITEMS:
        if mode in ('Alchemy', 'Book'):
            steps += _clicked(mode, 45, item=item)
    steps += _clicked('Barter', 75, "ra'virr")
    for mode in ('ChargenClass', 'ChargenRace', 'ChargenClassPick', 'ChargenBirth'):
        steps += _clicked(mode, 30)
    steps += [{**s, 'soul': 'rat'} if s['op'] == 'make' else s for s in _clicked('Recharge', 40, item='Misc_SoulGem_Petty')]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def lift():
    """R3 lifts an item in the own pack: it hangs at the selected row until the stick brings the pointer; Circle puts it back and Cross means the
    row again. Then two windows for the pointer by hand (aim.py): recharging and resting."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), _press('B', 'open', 2.5), _down(2, 'down'),
             _press('RS', 'lift', 1.2), *_see('lift'), _press('B', 'lift-back', 1.2), *_see('lift-back'), _press('A', 'lift-cross', 1.6), *_see('lift-cross'),
             _press('RS', 'lift2', 1), _press('X', 'lift-square', 1.2), *_see('lift-square', False), _press('RS', 'lift3', 1), pad('lx=0.3@0.12 n@0.3', 'lift-stick', 1),
             *_see('lift-stick'), _press('B', 'lift-stick-back', 1.2), *_see('lift-stick-back'), _press('B', 'closed', 1.6), *_see('closed', False), dict(op='close', s=1)]
    steps += [{**x, 'soul': 'rat'} if x['op'] == 'make' else x for x in _clicked('Recharge', 40, item='Misc_SoulGem_Petty')] + _clicked('Rest', 40)
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def boxpack():
    """boxcircle and buttonspack in one run."""
    leave = [_press('B', 'leave-again', 2), _press('A', 'let-quit', 2.5), *_see('quit', False)]      # closed by command the warning would stay on top
    last = [dict(op='close', s=1), *_pointer('class', 'ChargenClass'), dict(op='close', s=0.6)]
    return dict(steps=boxcircle()['steps'][:-1] + leave + buttonspack()['steps'][4:] + last, needs='inventory')


def shownshort():
    """One display setting in a minute and a half: on foot, at the oars in two views, the own pack with the D-pad's selection and with the pointer, people."""
    steps = [DOCK, dict(op='wait', s=10), report('foot'), dict(op='shot', name='foot'), dict(op='board'), dict(op='wait', s=4), report('boarded'),
             pad('ly=1@2', 'row'), dict(op='shot', name='chase'), pad('b=RS@0.2 n@0.8 ly=1@1.5', 'to-first'), dict(op='shot', name='first'), report('views'),
             dict(op='release'), dict(op='wait', s=3), dict(op='state', label='ashore')]
    window = pad('b=B@0.4 n@6 b=DOWN@0.3 n@1 b=DOWN@0.3 n@3.5 lx=0.5,ly=-0.3@0.25 n@4 b=B@0.4 n@3', 'window')
    window.update(op='window', list=[dict(at=5, name='inventory'), dict(at=10, name='selected'), dict(at=14, name='pointer')])
    steps += [window, dict(op='wait', s=2), dict(op='state', label='after'), report('dock'), dict(op='clear'), dict(op='crowd', cell='Balmora, Council Club', s=4),
              dict(op='wait', s=6), dict(op='shot', name='people'), dict(op='wait', s=2), report('end')]
    return dict(steps=steps)


def outside():
    """The wand puts an item into the world the old way: T on it, the pointer past the window's edge, T or Cross. For 5.36 (--mods 536) as well."""
    out = _under('Inventory', x=-70, y=230)
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), dict(op='open', s=2), _under('Inventory', 12), *_see('at12', False),
             _wand(T, 'pick-up'), *_see('pick-up', False), out, *_see('past-edge'), _wand(T, 'put-out', 2), *_see('put-out'),
             _under('Inventory', 11), _wand(T, 'pick-up2'), out, _wand(f'b=A@{TAP}', 'cross-out', 2), *_see('cross-out'), dict(op='close', s=1), *_see('closed')]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def outsidepad(lift='RS'):
    """The same with a DualShock 3: lift the selected item (5.37: R3, 5.36: Square), push the pointer past the window's left edge, Cross. Twice."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), _press('B', 'open', 2.5), _down(2, 'down'), _press(lift, 'lift', 1.2), *_see('lift', False),
             pad('lx=-0.9@1.6 n@0.4', 'past-edge', 1.2), *_see('past-edge'), _press('A', 'put-out', 2), *_see('put-out'), _press('B', 'close', 1.6), *_see('closed', False),
             _press('B', 'open2', 2.5), _down(2, 'down2'), _press(lift, 'lift2', 1.2), pad('lx=-0.9@1.6 n@0.4', 'past-edge2', 1.2), _press('A', 'put-out2', 2), *_see('put-out2')]
    return dict(steps=steps + [dict(op='close', s=1), dict(op='dump', label='end')], needs='inventory')


def outsidehidden():
    """DualShock 3: the pointer was pushed past the window's edge, then the D-pad put it away. What Cross and Square do now means the list, not the place
    where the hidden pointer still is: lift and put back, use, drop one; then the map's page and back, and the pointer outside with an empty hand."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), _press('B', 'open', 2.5), pad('lx=-0.9@1.6 n@0.4', 'push-out', 1.2), *_see('push-out', False),
             _down(2, 'down'), *_see('down'), _press('RS', 'lift', 1.2), *_see('lift', False), _press('A', 'cross-back', 2), *_see('cross-back'),
             _down(1, 'down2'), _press('A', 'use', 2), *_see('use', False), _down(1, 'down3'), _press('X', 'drop', 2), *_see('drop'),
             pad('r2=1@0.2', 'other-page', 1.6), *_see('other-page', False), pad('l2=1@0.2', 'page-back', 1.6), *_see('page-back'),
             pad('lx=-0.9@1.6 n@0.4', 'push-out2', 1.2), _press('A', 'empty-hand', 2), *_see('empty-hand'), _press('B', 'close', 1.6), *_see('closed', False)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def outsideground():
    """The wand with the view on the ground in front of the player: put an item down under the pointer, take it up again from there, put it back into the pack;
    then the same once more with Cross, and the map's page with nothing in the hand."""
    out = _under('Inventory', x=-70, y=230)
    steps = [dict(DOCK, yaw=2.96, pitch=0.9), dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), dict(op='open', s=2), _under('Inventory', 12), *_see('at12', False),
             _wand(T, 'pick-up'), out, *_see('past-edge'), _wand(T, 'put-out', 2), *_see('put-out'), _wand('n@0.4', 'rest', 1), *_see('hover'),
             _wand(T, 'take-up', 2), *_see('take-up'), _under('Inventory', 11), _wand(T, 'put-back', 2), *_see('put-back'),
             _wand(T, 'pick-up2'), out, _wand(f'b=A@{TAP}', 'cross-out', 2), *_see('cross-out'), dict(op='close', s=1.5), *_see('closed')]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def outsidepadground():
    """outsideground with a DualShock 3: R3 lifts, Cross puts the item down on the spot under the pointer and takes it up again from there, Circle puts it
    back into the pack; then once more down, Cross on the empty spot beside it, and a favorite, which must not go. The window moves away, so that the pointer needs only small pushes."""
    out = _under('Inventory', x=-70, y=230)
    steps = [dict(DOCK, yaw=2.96, pitch=0.9), dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), _press('B', 'open', 2.5), _down(2, 'down'),
             _press('RS', 'lift', 1.2), *_see('lift', False), pad('lx=-0.3@0.15 n@0.4', 'push', 1), out, pad('lx=-0.3@0.12 n@0.4', 'nudge', 1.2), *_see('past-edge'),
             _press('A', 'put-out', 2), pad('lx=-0.3@0.05 n@0.4', 'hover', 1.2), *_see('put-out'), _press('A', 'take-up', 2), *_see('take-up'),
             _press('B', 'put-back', 2), *_see('put-back'), _down(1, 'down2'), _press('RS', 'lift2', 1.2), pad('lx=-0.3@0.1 n@0.4', 'nudge2', 1.2), *_see('lift2', False),
             _press('A', 'put-out2', 2), *_see('put-out2'), pad('lx=-0.9@0.35 n@0.4', 'beside', 1.2), _press('A', 'beside-cross', 1.6), *_see('beside-cross', False),
             _down(1, 'down3'), _press('Y', 'mark', 1.4), *_see('mark', False), _press('RS', 'lift3', 1.2), pad('lx=-0.3@0.15 n@0.4', 'nudge3', 1.2), *_see('favorite-out', False),
             _press('A', 'refused', 1), *_see('refused'), _press('B', 'back3', 1.6), *_see('back3', False), _press('B', 'close', 1.6), *_see('closed')]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def outsidelayout():
    """DualShock 3: an item in the hand and Cross outside the own pack, with "PS3 button layout" on, off (5.36's buttons: Square lifts, and nothing
    can be put down outside) and on again."""
    def own(label, lift):
        return [_press('B', label + '-open', 2.5), _down(2, label + '-down'), _press(lift, label + '-lift', 1.2), *_see(label + '-lift', False),
                pad('lx=-0.9@1.6 n@0.4', label + '-edge', 1.2), _press('A', label + '-cross', 2), *_see(label + '-cross'), _press('B', label + '-back', 1.6),
                *_see(label + '-back', False), dict(op='close', s=1.5), *_see(label + '-closed', False)]
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), *own('new', 'RS'),
             dict(op='binds', label='off', set=dict(b_Ps3Layout=False)), *own('old', 'X'), dict(op='binds', label='on', set=dict(b_Ps3Layout=True)), *own('again', 'RS')]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def outsidehold():
    """The wand points past the window's edge while the Navigation's D-pad has the selection: Cross, T, Circle and Square mean the selected item."""
    nav = lambda button, label, times=1: pad(' '.join([f'b={button}/n@0.22 n@0.5'] * times), label, 1)
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), dict(op='open', s=2), _under('Inventory', 12), dict(op='wait', s=1), dict(op='clear'), dict(op='wait', s=6), report('inside'),
             _under('Inventory', x=-70, y=230), dict(op='wait', s=1), dict(op='clear'), dict(op='wait', s=6), report('outside'), nav('DOWN', 'select', 3),
             *_see('select'), _wand(f'b=A@{TAP}', 'cross', 2), *_see('cross'), nav('DOWN', 'next', 2), *_see('next', False), _wand(T, 'trigger', 2), *_see('trigger'),
             _wand(f'b=B@{TAP}', 'back', 1.6), *_see('back', False), nav('DOWN', 'next2', 2), *_see('next2', False), _wand(f'b=X@{TAP}', 'square', 2), *_see('square'), dict(op='close', s=1)]
    steps += [dict(op='make', id='com_chest_02', goods=[['iron longsword', 1], ['iron dagger', 1], ['iron_helmet', 1], ['common_shirt_01', 1]]), dict(op='with', mode='Container', s=3),
              _under('Container', x=-70, y=230), nav('DOWN', 'chest-select'), *_see('chest-select'), _wand(f'b=A@{TAP}', 'chest-cross', 2), *_see('chest-cross'),
              nav('DOWN', 'chest-next'), _wand(T, 'chest-trigger', 2), *_see('chest-trigger'), _wand(T, 'chest-out', 2), *_see('chest-out'), dict(op='close', s=1)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def pushes():
    """The own pack in any display setting: which row the pointer lies on after a push as short as shownshort's, after a nudge, after a longer
    push, and which item Square then drops."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), _press('B', 'open', 2.5), _down(2, 'down'), *_see('rows')]
    steps += [pad('lx=0.5,ly=-0.3@0.25', 'push', 1.5), *_see('push'), pad('lx=0.3@0.12 n@0.3', 'nudge', 1.2), *_see('nudge'),
              pad('lx=-0.5@0.6 n@0.3', 'left', 1.2), *_see('left'), _press('X', 'drop', 2), *_see('drop'), _press('B', 'close', 1.6)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def padmine():
    """The windows of the inventory mod, played by hand with aim.py: own pack, chest, companion, merchant; the journal once more before."""
    held = lambda name, s: [dict(op='hold', name=name, s=s), dict(op='report', label=name), dict(op='close', s=1)]
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1), *_clicked('Journal', 45), _press('B', 'open', 2), *held('Pack', 75)]
    steps += [dict(op='make', id='com_chest_02', goods=STACKS), dict(op='with', mode='Container', s=2), *held('Chest', 75)]
    steps += [dict(op='make', id='Calvus Horatius', npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2), *held('Companion', 75)]
    steps += [dict(op='make', id="ra'virr", npc=True, dx=150, goods=STACKS), dict(op='with', mode='Barter', s=2), *held('Barter', 60)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def padstock():
    """The game's own windows (the inventory mod off), played by hand with aim.py: own pack, a chest, a merchant."""
    held = lambda name, s: [dict(op='hold', name=name, s=s), dict(op='close', s=1)]
    steps = [DOCK, dict(op='wait', s=8), dict(op='mode', mode='Interface', s=2), *held('Pack', 75)]
    steps += [dict(op='make', id='com_chest_02', goods=STACKS), dict(op='mode', mode='Container', target=True, s=2), *held('Chest', 60)]
    steps += [dict(op='make', id="ra'virr", npc=True, dx=150, goods=STACKS), dict(op='mode', mode='Barter', target=True, s=2), *held('Barter', 60)]
    return dict(steps=steps, needs='any')


def padbefore():
    """With config/pad-pointer-original: resting takes no pointer from the stick, and in the quick keys the pointer is gone after a click, as in 5.36."""
    steps = [DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), dict(op='wait', s=1)]
    steps += [*_pointer('rest', 'Rest'), dict(op='shot', name='rest-again', s=4), dict(op='close', s=0.6), *_pointer('quickkeys', 'QuickKeysMenu')]
    steps += [_press('A', 'click', 1), dict(op='shot', name='quickkeys-clicked', s=2.2), dict(op='close', s=0.6)]
    return dict(steps=steps + [dict(op='dump', label='end')], needs='inventory')


def padhand(count=30):
    """Nothing but time: the screens are played by hand with live.py. A step every 20 s so that the log shows the game is alive."""
    return dict(steps=[DOCK, dict(op='wait', s=8), dict(op='pack', scale=0.05), *[dict(op='wait', s=20) for _ in range(count)], dict(op='dump', label='end')], needs='inventory')


def closing():
    """The Close button of the companion's window with the wand's T: once for a companion without a warning, and pulled twice as fast as
    the hand can for a mercenary who loses by the trade; the warning may open only once."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    twice = pad(' '.join([f'n/r2=1@{a} n@{a}' for a in (0.1, 0.1, 0.12, 0.15, 0.1, 0.1)]), 'close-close', 2)
    return dict(steps=fill + [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2),
        _under('Companion', x=530, y=586), *_see('at-close'), _wand(T, 'close', 2), *_see('closed', False), dict(op='close', s=1),
        dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), _under('Companion', 1), _wand(f'b=A@{TAP}', 'loss', 2),
        _under('Companion', x=530, y=586), twice, *_see('warned'), dict(op='dump', label='end')], needs='inventory')


def boxcircle():
    """The same with a DualShock 3: Circle, Square, Triangle, L1, R1, Select and R3 while the warning is open; then the second button."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    return dict(steps=fill + [dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2),
        _press('A', 'take-sword', 2), *_see('take-sword', False), _press('B', 'leave-loss', 2), *_see('box'),
        *[_press(b, 'box-' + b.lower(), 1) for b in ('B', 'B', 'X', 'Y', 'LB', 'RB', 'BACK', 'RS', 'LS')], *_see('box-after'),
        _press('DOWN', 'second', 1), _press('A', 'return', 2), *_see('returned'), _press('X', 'pick-up', 1.5), _press('B', 'put-back', 1.5), *_see('put-back', False), dict(op='dump', label='end')], needs='inventory')


def switched():
    """Every switch file of 5.37 at once (go.py --switch ...): the wand's Square does nothing, the companion has the game's own window."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3), dict(op='open', s=2), _under('Inventory', 12), *_see('pack'),
             _wand(f'b=X@{TAP}', 'square'), *_see('square', False), _wand(f'b=Y@{TAP}', 'triangle'), *_see('triangle', False), _wand(T, 'trigger'), *_see('trigger', False),
             _wand(f'b=B@{TAP}', 'back'), _wand(f'b=B@{TAP}', 'closed', 2), *_see('closed', False), dict(op='close', s=1),
             dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=3), *_see('companion'),
             _wand(f'b=B@{TAP}', 'left', 2), *_see('left'), dict(op='close', s=1), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')


def movewhere():
    """Where the emulator's fake wand points for each place of its stick (go.py --pad --controller MoveNav), read from the pointer in the
    dumps; then the first tries: T on a row, Square on a row."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3), dict(op='open', s=2), dict(op='dump', label='rest')]
    for x, y in ((-.8, 0), (-.4, 0), (-.2, 0), (0, 0), (.2, 0), (.4, 0), (.8, 0), (0, -.8), (0, -.4), (0, -.2), (0, .2), (0, .4), (0, .8), (-.3, .3)):
        # the pad helper plays 2.4 s, the dump comes in the middle of it
        steps += [dict(op='pad', seq=f'n/lx={x},ly={y}@2.4', label=f'at{x}_{y}', s=1.6), dict(op='dump', label=f'at{x}_{y}'), dict(op='wait', s=1.6)]
    steps += [dict(op='shot', name='end', s=2)]
    return dict(steps=steps, needs='inventory')


def movelive():
    """The owner's controllers (go.py --pad --controller MoveNav), played by hand with live.py: a minute and a half each in the own
    pack, at a chest and with a companion, with the windows' contents every five seconds. Segments are NAVIGATION/WAND."""
    def minute(name, rounds):
        return [s for n in range(1, rounds + 1) for s in (dict(op='wait', s=5), dict(op='dump', label=f'{name}{n}'), dict(op='look', label=f'{name}{n}'))]
    return dict(steps=[DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3), dict(op='open', s=2), *minute('pack', 18), dict(op='close', s=2),
                       dict(op='make', id='com_chest_02', goods=STACKS), dict(op='with', mode='Container', s=2), *minute('chest', 14), dict(op='close', s=2),
                       dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2), *minute('companion', 18), dict(op='close', s=2)],
                needs='inventory')


def own():
    """The game's own windows (run with --mask 2, no inventory mod): the side the buttons begin on and what every button does there."""
    def see(name):
        return [dict(op='look', label=name), dict(op='shot', name=name, s=3)]
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.1), dict(op='wait', s=3), pad('b=B@0.35', 'open', 3), *see('pack'),
             pad('b=BACK@0.35', 'pack-select', 2), *see('pack-select'), dict(op='close', s=2)]
    steps += [dict(op='make', id='com_chest_02', goods=GOODS), dict(op='with', mode='Container', s=3), *see('chest'),
              pad('l2=1@0.35', 'chest-l2', 1.5), *see('chest-l2'), pad('b=X@0.35', 'mine-square', 2), *see('mine-square'), dict(op='close', s=2)]
    steps += [dict(op='make', id="ra'virr", npc=True, goods=GOODS), dict(op='with', mode='Barter', s=3), *see('barter'),
              pad('l2=1@0.35', 'barter-l2', 1.5), *see('barter-l2'), dict(op='close', s=2),
              dict(op='with', mode='Companion', s=3), *see('companion'), pad('l2=1@0.35', 'companion-l2', 1.5), *see('companion-l2'),
              pad('b=A@0.35', 'give', 2), *see('give'), dict(op='close', s=2)]
    return dict(steps=steps, needs='any')


def fleet():
    """All seven boats, each in all three views: forward, turning, reversing, with a picture of each view."""
    steps = [DOCK, dict(op='wait', s=12)]
    for name in ('dunmer_gondola', 'canoe', 'dunmer', 'imperial', 'imperial_skiff', 'skiff', 'dunmer_ship'):
        ship = name == 'dunmer_ship'
        if name != 'dunmer_gondola':
            steps += [dict(op='goto', x=142915.56, y=38150.83, z=107, yaw=-0.1814, alone=True), dict(op='wait', s=1.5),
                      dict(op='summon', id=name, x=142835, y=40100 if ship else 38590, deck=ship)]
        steps += [dict(op='wait', s=2), dict(op='board'), dict(op='wait', s=2), dict(op='state', label=name + '-boarded')]
        steps += [dict(op='deep') if ship else dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=2.5), dict(op='clear')]
        for view in ('chase', 'first', 'native'):
            steps += [dict(op='drive', throttle=1, s=2.5, keep=True), dict(op='shot', name=f'{name}-{view}', s=1.5),
                      dict(op='drive', throttle=1, steer=1, s=2, keep=True), dict(op='drive', throttle=-1, s=2, keep=True),
                      dict(op='drive', s=0.5, keep=True), dict(op='view'), dict(op='wait', s=1)]
        steps += [report(name), dict(op='release'), dict(op='wait', s=3), dict(op='state', label=name + '-left')]
    return dict(steps=steps)


def crew():
    """A follower aboard, cargo, lantern, the boat's menu with towing, drifting, leaving the place while it drifts, save and load ashore."""
    see = lambda name: [dict(op='state', label=name), dict(op='shot', name=name, s=2.5)]
    steps = [DOCK, dict(op='wait', s=10), dict(op='guard', x=142946, y=38152, z=112, s=4), dict(op='board'), dict(op='wait', s=14), *see('with-guard'),
             dict(op='drive', throttle=1, s=5, keep=True), dict(op='drive', throttle=1, steer=-1, s=3, keep=True), *see('guard-rowed'),
             dict(op='view'), dict(op='view'), dict(op='wait', s=1), *see('guard-native'), dict(op='view'), dict(op='drive', s=4),
             dict(op='pose', x=142835, y=38590, yaw=0), dict(op='wait', s=3), dict(op='release'), dict(op='wait', s=6), *see('guard-left')]
    # The player goes ashore: the guard has to get off by himself (the console has no navigation mesh), and to come back. The mod waits for
    # flat ground under the player, which the rounded rim of the dock is not (runs ashore-1 to -3).
    who = lambda name: dict(op='who', label=name)
    ashore = dict(op='goto', x=143030, y=37530, z=200, yaw=-0.1814, alone=True)
    steps += [who('aboard'), ashore, dict(op='wait', s=5), who('ashore-5'), dict(op='wait', s=8), who('ashore-13'), *see('guard-ashore'), dict(op='wait', s=8),
              who('ashore-24'), DOCK, dict(op='wait', s=2), dict(op='board'), dict(op='wait', s=14), who('again'), *see('guard-again'), dict(op='release'), dict(op='wait', s=3)]
    has = lambda name: dict(op='fittings', label=name)
    steps += [has('start'), dict(op='act', action='chest', storageId='storage_6ecadb3a20b3'), has('chest-hidden'), *see('chest-hidden'),
              dict(op='act', action='chest', storageId='storage_6ecadb3a20b3'), has('chest-back'), *see('chest-back'),
              dict(op='menu', s=9, list=[dict(at=1.5, name='menu-main'), dict(at=3.5, key='3'), dict(at=4.5, name='menu-lights'), dict(at=7, key='escape'), dict(at=8, key='escape')]),
              dict(op='act', action='light', lightId='lamp_b250df07bd83', mode='always'), has('light-on'), *see('light-on'),
              dict(op='act', action='light', lightId='lamp_b250df07bd83', mode='off'), has('light-off'), *see('light-off')]
    steps += [dict(op='state', label='before-tow'),
              dict(op='menu', s=36, list=[dict(at=1.5, key='1'), dict(at=2.5, name='menu-tow'),
              # a direction may be blocked by the shore: then the menu stays open
              dict(at=5, key='2'), dict(at=12, key='1'), dict(at=19, key='4'), dict(at=26, key='3'), dict(at=33, key='escape'), dict(at=34, key='escape')]), dict(op='wait', s=2), *see('towed')]
    steps += [dict(op='board'), dict(op='wait', s=3), dict(op='drive', throttle=1, s=5, keep=True), dict(op='release'), dict(op='state', label='adrift'), dict(op='wait', s=3),
              dict(op='state', label='drifting'), dict(op='wait', s=6), dict(op='state', label='at-rest')]
    steps += [dict(op='board'), dict(op='wait', s=3), dict(op='drive', throttle=1, s=4, keep=True), dict(op='release'), dict(op='wait', s=0.5), dict(op='state', label='adrift-2'),
              dict(op='goto', x=-22600, y=-15300, z=1300, yaw=0, alone=True), dict(op='wait', s=8), dict(op='shot', name='away', s=2),
              dict(op='goto', x=142915.56, y=38150.83, z=107, yaw=-0.1814), dict(op='wait', s=8), *see('back-at-the-dock'),
              dict(op='save'), dict(op='load'), dict(op='wait', s=6), *see('loaded-ashore'), dict(op='forget'), dict(op='toboat'), dict(op='board'), dict(op='wait', s=3),
              dict(op='drive', throttle=1, s=3, keep=True), *see('rowing-again'), dict(op='release'), dict(op='wait', s=3), dict(op='state', label='end')]
    return dict(steps=steps)


def ashore():
    """Does a companion leave the boat once the player is ashore, or in the water beside it?
    DOCK itself is no place for this test: it is the rounded tip of the dock, and the mod wants flat ground under the player."""
    who = lambda name: dict(op='who', label=name)
    see = lambda name: dict(op='shot', name=name, s=2.5)
    steps = [DOCK, dict(op='wait', s=10), dict(op='guard', x=142946, y=38152, z=112, s=4), dict(op='board'), dict(op='wait', s=14), who('rowing')]
    for name, x, y, z in (('inland', 142961, 37905, 150), ('further', 143030, 37530, 200)):
        steps += [dict(op='release'), dict(op='wait', s=6), who(name + '-stands'), dict(op='goto', x=x, y=y, z=z, yaw=-0.1814, alone=True)]
        for at, more in ((2, 2), (5, 3), (10, 5), (20, 10)):
            steps += [dict(op='wait', s=more - 0.5), who(f'{name}-{at}')]
        steps += [see(name), DOCK, dict(op='wait', s=2), dict(op='board'), dict(op='wait', s=14), who(name + '-back')]
    return dict(steps=steps + [dict(op='release'), dict(op='wait', s=2)])


def boats(times=50):
    """Boarding and leaving again and again, every fifth time with all views: memory must stay flat (heap.py --every)."""
    steps = [DOCK, dict(op='wait', s=10), report('foot')]
    for n in range(1, times + 1):
        steps += [dict(op='board'), dict(op='wait', s=0.7)]
        if n % 5 == 0:
            steps += [dict(op='view'), dict(op='wait', s=0.5)] * 3
        steps += [dict(op='release'), dict(op='wait', s=0.7)]
        if n % 10 == 0:
            steps += [report(f'after{n}'), dict(op='mark', name=f'after{n}')]
    return dict(steps=steps + [dict(op='wait', s=6), report('end')])


def cycles(times=100, scale=1):
    """The inventory window opened and closed again and again with a full pack: memory must stay flat (heap.py --every)."""
    steps = [DOCK, dict(op='wait', s=14), dict(op='pack', scale=scale), dict(op='wait', s=6), report('packed')]
    for n in range(1, times + 1):
        steps += [dict(op='open', s=0.4), dict(op='close', s=0.4)]
        if n % 10 == 0:
            steps += [report(f'after{n}'), dict(op='mark', name=f'after{n}')]
    return dict(steps=steps + [dict(op='wait', s=8), report('end')], needs='inventory')


def scrape():
    """Along the shore for minutes: rock, shoal, turning on the spot. Script heap and allocations must stay flat."""
    steps = [DOCK, dict(op='wait', s=10), dict(op='board'), dict(op='wait', s=3)]
    for n in range(1, 9):
        steps += [dict(op='pose', x=142586, y=42000, yaw=-0.05), dict(op='wait', s=2), *phase(f'shoal{n}', 18, throttle=1),
                  dict(op='pose', x=142120, y=46450, yaw=-0.073), dict(op='wait', s=2), *phase(f'rock{n}', 14, throttle=1),
                  *phase(f'turn{n}', 5, steer=1), *phase(f'back{n}', 5, throttle=-1)]
    return dict(steps=steps + [dict(op='release'), dict(op='wait', s=2), report('end')])


def crowd(places=(('Mournhold, Temple Courtyard', 34), ('Mournhold, Plaza Brindisi Dorom', 34), ('Mournhold, Great Bazaar', 34),
                  ('Balmora, Council Club', 24), ('Ebonheart, Imperial Chapels', 24), ('Vivec, St. Olms Plaza', 24))):
    """Among people, standing still and turning, to see who is drawn from storage (ACTOR_CULL in the sweep file)."""
    steps = [dict(op='wait', s=8)]
    for place, seconds in places:
        steps += [dict(op='crowd', cell=place, s=6), dict(op='clear'), dict(op='wait', name=place, s=seconds), report('stand ' + place),
                  dict(op='clear'), dict(op='turn', s=8), report('turn ' + place), dict(op='wait', s=4)]
    steps += [dict(op='crowd', cell='Mournhold, Plaza Brindisi Dorom', s=6), dict(op='wait', name='before talking', s=20),
              dict(op='talk', s=8), dict(op='wait', name='after talking', s=24), dict(op='talk', mode='Interface', s=8),
              dict(op='wait', name='after inventory', s=24)]
    return dict(steps=steps)


HALLS = ("Balmora, Guild of Mages", "Caldera, Guild of Mages", "Ald-ruhn, Guild of Mages", "Vivec, Guild of Mages",
         "Sadrith Mora, Wolverine Hall: Mage's Guild", "Balmora, Guild of Fighters", "Balmora, Council Club", "Balmora, South Wall Cornerclub",
         "Balmora, Hlaalu Council Manor", "Balmora, Temple", "Ald-ruhn, Temple", "Vivec, High Fane", "Vivec, Telvanni Council Hall",
         "Vivec, Redoran Treasury", "Mournhold, Godsreach", "Mournhold, Royal Palace: Throne Room", "Mournhold Temple: High Chapel")


def tour(places=HALLS, seconds=9):
    """Many places with people, just long enough for the log to name the groups that are not refreshed (config/near-names)."""
    steps = [dict(op='wait', s=6)]
    for place in places:
        steps += [dict(op='crowd', cell=place, s=4), dict(op='wait', name=place, s=seconds)]
    return dict(steps=steps)


def parade(kind='people', first=0, last=9999, per=12, seconds=3.0, cell='Vivec, Arena Pit', **place):
    """Every outfit of the game (claude/v536/pose/outfits.json), so many at a time before the player."""
    ids = json.loads((Path(__file__).resolve().parents[1] / 'pose/outfits.json').read_text())[kind][first:last]
    steps = [dict(op='wait', s=6), dict(op='parade', cell=cell, ids=['x'], s=8)]
    for at in range(0, len(ids), per):
        steps.append(dict(op='parade', n=first + at, ids=ids[at:at + per], s=seconds, **place))
    return dict(steps=steps + [dict(op='parade', ids=[], s=2)])


def creatures():
    return parade('creatures', per=6, near=500, gap=300, side=260, wide=3)


def lastcreatures():
    """The last two groups of `creatures` alone: there the 89 kinds in 75 seconds had filled the memory, and one model was not loaded."""
    return parade('creatures', first=78, per=6, near=500, gap=300, side=260, wide=3)


def big():
    """The creatures of more than 16 skinned pieces close by, with pictures: they are drawn from storage since scene-c."""
    steps = [dict(op='wait', s=6), dict(op='parade', cell='Vivec, Arena Pit', ids=['x'], s=8)]
    for n, ids in enumerate((['guar_pack', 'clannfear', 'scamp'], ['kwama worker', 'kwama warrior', 'kwama queen'], ['dremora', 'lich', 'atronach_storm'],
                             ['hunger', 'centurion_steam', 'guar'])):
        steps += [dict(op='parade', n=n, ids=ids, s=9, near=420, gap=200, side=230, wide=3), dict(op='shot', name=f'big{n}a', s=2.5),
                  dict(op='wait', s=4), dict(op='shot', name=f'big{n}b', s=2.5)]
    return dict(steps=steps + [dict(op='parade', ids=[], s=2)])


def muster(seconds=40):
    """Fourteen guards in full armour stand before the player: more skinned meshes than the refresh had room for (64)."""
    ids = ['imperial guard'] * 4 + ['redoran guard male'] * 4 + ['hlaalu guard'] * 3 + ['telvanni guard'] * 3
    row = dict(op='parade', near=330, gap=140, side=95, wide=5)
    return dict(steps=[dict(op='wait', s=6), dict(op='parade', cell='Vivec, Arena Pit', ids=['x'], s=8),
                       dict(op='wait', name='empty', s=20), dict(row, n=1, ids=ids, s=12), dict(op='wait', name='crowd', s=seconds),
                       dict(op='parade', ids=[], s=3), dict(op='wait', name='empty again', s=15), dict(row, n=2, ids=ids, s=12),
                       dict(op='wait', name='crowd again', s=seconds), dict(op='parade', ids=[], s=3)])


def musterpics():
    """The same crowd, shorter and with pictures: for the switches of the SPU path (spu-skin, spu-replay, spu-async, spu-pack or
    spu-pack-check), which the owner's console has on and a plain run here does not."""
    ids = ['imperial guard'] * 4 + ['redoran guard male'] * 4 + ['hlaalu guard'] * 3 + ['telvanni guard'] * 3
    row = dict(op='parade', near=330, gap=140, side=95, wide=5)
    steps = [dict(op='wait', s=6), dict(op='parade', cell='Vivec, Arena Pit', ids=['x'], s=8), dict(op='wait', name='empty', s=6)]
    for n in (1, 2):
        steps += [dict(row, n=n, ids=ids, s=12), dict(op='wait', name=f'crowd {n}', s=22), dict(op='shot', name=f'crowd{n}a', s=2.5),
                  dict(op='wait', s=3), dict(op='shot', name=f'crowd{n}b', s=2.5), dict(op='parade', ids=[], s=3)]
    steps += [dict(op='parade', n=3, ids=['guar', 'clannfear', 'scamp', 'dremora', 'kwama warrior', 'atronach_storm'], s=12, near=420,
                   gap=200, side=200, wide=3), dict(op='wait', s=8), dict(op='shot', name='beasts', s=2.5), dict(op='parade', ids=[], s=2)]
    return dict(steps=steps)


def split(live=False):
    """Two players on one screen (needs --display ou720): Player 2 joins as a copy of player 1 through Mod Config; both walk, a hall with
    people, the second player's menu, the first player's window. Nothing is saved. Segments with a slash hold both gamepads."""
    # SplitscreenMP is entry 23 of the list. Its start button waits until the main menu is closed: the script does that at the end.
    down = 'b=DOWN@0.2 n@0.4 '
    # Pages with a mod's own settings take seconds to build, and presses meanwhile are lost. Lost ones end above the entry, where
    # Cross only switches a mod for the next start (go.py takes that file away again); below it stands TES3MP.
    slow = {5: 3, 6: 7, 7: 3, 8: 4, 9: 4, 10: 3, 12: 4, 13: 3, 14: 4, 15: 4, 16: 4, 17: 4, 18: 3, 20: 4}
    menu = pad('b=START@0.3 n@3 ' + down * 5 + 'n@1 b=A@0.3 n@3 ' + ' '.join(f'b=DOWN@0.2 n@{slow.get(i, 1.6)}' for i in range(1, 23)) +
               ' n@3 b=LEFT@0.2 n@1.5 b=LEFT@0.2 n@4 b=A@0.3 n@4', 'join')
    page = 10.6 + sum(0.2 + slow.get(i, 1.6) for i in range(1, 23))
    menu.update(op='window', close=True, list=[dict(at=2.6, name='menu'), dict(at=round(page + 1, 1), name='split-page'),
                                               dict(at=round(page + 6, 1), name='copy-of-p1'), dict(at=round(page + 11, 1), name='started')])
    guest = pad('n/b=START@0.3 n/n@3 n/b=DOWN@0.2 n/n@0.6 n/b=DOWN@0.2 n/n@1.4 n/b=RB@0.2 n/n@1.6 n/b=B@0.3 n/n@1.5', 'p2-menu')
    guest.update(op='window', list=[dict(at=2.6, name='p2-menu'), dict(at=5.2, name='p2-menu-down'), dict(at=7.0, name='p2-spells')])
    window = pad('b=B@0.4 n@7 b=DOWN@0.3 n@1 b=DOWN@0.3 n@3.5 b=B@0.4 n@3', 'p1-window')
    window.update(op='window', list=[dict(at=6, name='p1-window'), dict(at=11.2, name='p1-window-down')])
    return dict(steps=[
        dict(op='wait', s=14), dict(op='shot', name='alone'), report('alone'), *([dict(op='wait', name='live', s=60)] if live else [menu]), dict(op='wait', s=8), dict(op='shot', name='joined'),
        dict(op='clear'), pad('ly=1/ly=1@5', 'walk'), dict(op='shot', name='walked'), pad('rx=1/rx=-1@1.5', 'turn'), dict(op='shot', name='turned'),
        pad('ly=1,lx=1/ly=1@5', 'apart'), dict(op='shot', name='apart'), report('outdoors'),
        dict(op='clear'), dict(op='crowd', cell='Balmora, Council Club', s=6), dict(op='wait', s=8), dict(op='shot', name='club'),
        pad('rx=0.6/rx=0.6@3', 'look'), dict(op='shot', name='club-turned'), report('club'), guest, dict(op='wait', s=2),
        dict(op='shot', name='p2-closed'), window, dict(op='wait', s=3), dict(op='shot', name='after'), report('end')])


def splitlive():
    """The same, but the way to the page is steered from outside with live.py: the menu stops the clock of the waiting step."""
    return split(True)


def splitleave():
    """Join and leave again, both steered with live.py; the waiting step's clock stands still while a menu is open."""
    return dict(steps=[dict(op='wait', s=12), report('alone'), dict(op='wait', name='live', s=50), pad('n/n@0.5', 'pads'),
                       dict(op='shot', name='end'), report('end')])


def stand():
    """Only standing at the dock, for a comparison of two links: phases.py NAME... shows the parts of the frame."""
    return dict(steps=[DOCK, dict(op='wait', name='arrive', s=20), dict(op='clear'), dict(op='wait', name='stand', s=75), report('stand')])


def loads(times=20):
    """Save and load twenty times, seated in the boat: heap and free memory must be level after the first rounds."""
    steps = [DOCK, dict(op='wait', s=10), dict(op='board'), dict(op='wait', s=6), report('before')]
    for n in range(1, times + 1):
        steps += [dict(op='save', s=3), dict(op='load'), dict(op='wait', name=f'round{n}', s=5), report(f'round{n}'), dict(op='forget')]
    return dict(steps=steps + [dict(op='release'), dict(op='wait', s=3), report('end')])


def walks(times=10, places=(0, 1, 2, 3, 4, 8, 12, 13)):
    """Ten rounds through eight halls full of containers and people: the scripts kept for objects seen before must not pile up."""
    steps = [DOCK, dict(op='wait', s=8), report('before')]
    for n in range(1, times + 1):
        for i in places:
            steps += [dict(op='crowd', cell=HALLS[i], s=2.5), dict(op='wait', s=1.5)]
        steps += [report(f'round{n}')]
    return dict(steps=steps + [DOCK, dict(op='wait', s=8), report('end')])


def musterlong():
    """Long enough for a second attempt with groups that were given up (after 1,200 frames), with config/pose-queue-test."""
    return muster(200)


def maps():
    """The small map after an arrival: 17 halls and 8 places by the sea, one picture each. It is black now and then: how often in 5.35?"""
    steps = [dict(op='wait', s=3)]
    for n, hall in enumerate(HALLS):
        if n in (12, 15):       # no halls of the game (misspelled): until 22 December the run stayed where it was there and logged five errors each
            continue
        steps += [dict(op='crowd', cell=hall, s=3.5), dict(op='shot', name=f'hall{n + 1:02d}', s=1.5)]
    for n, (gx, gy) in enumerate(((-2, -9), (2, -13), (17, 4), (7, 22), (14, -13), (-8, 3), (13, 14), (3, -10))):
        steps += [dict(op='crowd', gx=gx, gy=gy, s=5), dict(op='shot', name=f'sea{n + 1}', s=1.5)]
    return dict(steps=steps)


def mapstep(halls=(5, 8, 9, 10, 4, 2, 3)):
    """The halls whose small map stayed black: a picture standing still, one after a step on foot, one after a turn."""
    steps = [dict(op='wait', s=3)]
    for n in halls:
        steps += [dict(op='crowd', cell=HALLS[n - 1], s=4), dict(op='shot', name=f'hall{n:02d}', s=1.5), dict(op='walk', s=0.6),
                  dict(op='wait', s=1), dict(op='shot', name=f'hall{n:02d}step', s=1.5)]
    return dict(steps=steps)


def mapsagain(rounds=4):
    """The same three halls and two coasts four times over: good and black pictures of the same small map in one run."""
    steps = [dict(op='wait', s=3)]
    for n in range(1, rounds + 1):
        for hall in (6, 7, 17):
            steps += [dict(op='crowd', cell=HALLS[hall - 1], s=3.5), dict(op='shot', name=f'r{n}-hall{hall:02d}', s=1.5)]
        for name, gx, gy in (('sea1', -2, -9), ('sea7', 13, 14)):
            steps += [dict(op='crowd', gx=gx, gy=gy, s=5), dict(op='shot', name=f'r{n}-{name}', s=1.5)]
    return dict(steps=steps)


# The new layout of 5.37 (claude/v537/mods/new/ps3buttons.lua), every button in every window, DualShock 3.
TAP = 0.3


def _press(button, label, after=1.6):
    return pad(f'b={button}@{TAP}', label, after)


def _down(times, label):
    return pad(' '.join(['b=DOWN@0.22 n@0.5'] * times), label, 1.2)


def _see(name, picture=True):
    return [dict(op='dump', label=name), dict(op='look', label=name), *([dict(op='shot', name=name, s=2.6)] if picture else [])]


def buttonspack():
    """The own pack: drop one and some of a stack, a favorite is refused, equip, carry and put back, sort, tabs, close."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.08), dict(op='wait', s=3), _press('B', 'open', 2.5), *_see('pack')]
    steps += [_down(1, 'down'), _press('X', 'drop-one', 2), *_see('drop-one')]
    steps += [_press('Y', 'favorite'), *_see('favorite'), _press('X', 'drop-favorite', 1), *_see('drop-favorite'), _press('Y', 'no-favorite'), *_see('no-favorite', False)]
    for n in range(1, 6):   # All -> Weapon -> Armor -> Clothing -> Potion ...
        steps += [_press('RB', f'category{n}', 1), _press('A', f'cross{n}', 1.6), *_see(f'cross{n}', n in (1, 5))]
    steps += [_press('LB', 'category-back', 1), _press('RS', 'carry'), *_see('carry'), _press('B', 'put-back'), *_see('put-back'),
              _press('BACK', 'sort1'), *_see('sort1'), _press('BACK', 'sort2'), *_see('sort2', False), _press('BACK', 'sort3'), *_see('sort3', False)]
    # The pointer: the left stick brings it, the D-pad sends it away; Cross with the pointer away takes the selected row.
    steps += [pad('lx=0.3@0.12 n@0.3', 'pointer', 1), *_see('pointer'), _down(1, 'pointer-away'), *_see('pointer-away'),
              pad('r2=1@0.3', 'tab-right', 1.6), *_see('tab-right'), pad('l2=1@0.3', 'tab-left', 1.6), *_see('tab-left'),
              _press('B', 'closed', 1.6), *_see('closed')]
    return dict(steps=steps, needs='inventory')


STACKS = [['iron longsword', 1], ['p_restore_health_s', 3], ['ingred_kwama_cuttle_01', 7], ['misc_com_bottle_01', 4], ['common_shirt_01', 1]]


def buttonschest():
    """A chest, a corpse, a plant and a pocket: take one, some, all; put in; the other side; what is not there says so."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    steps = fill + [dict(op='make', id='com_chest_02', goods=STACKS), dict(op='with', mode='Container', s=2), *_see('chest'),
        _press('A', 'take', 2), *_see('take'), _press('RIGHT', 'count-more', 0.8), _press('A', 'count-ok', 1.6), *_see('count-ok'),
        pad(f'l2=1@0.4 l2=1,b=A@{TAP} l2=1@0.3', 'take-one', 1.6), *_see('take-one'), pad('r2=1@0.9', 'held', 0.2), dict(op='shot', name='held', s=2),
        pad(f'r2=1@0.4 r2=1,b=A@{TAP} r2=1@0.3', 'take-stack', 1.6), *_see('take-stack'),
        pad('r2=1@0.2', 'other-side', 1.4), *_see('other-side'), _press('A', 'put-in', 2), *_see('put-in'),
        _press('BACK', 'back-again', 1.4), *_see('back-again', False), _press('RS', 'use', 2), *_see('use'),
        _press('X', 'take-all', 2), *_see('take-all'), dict(op='close', s=1.5), *_see('chest-closed', False)]
    steps += [dict(op='make', id='processus vitellius', npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Container', s=2), *_see('corpse'),
              _press('A', 'corpse-take', 2), _press('A', 'corpse-count', 1.5), *_see('corpse-take'), _press('X', 'corpse-all', 2), *_see('corpse-all'), dict(op='close', s=1.5),
              dict(op='with', mode='Container', s=2), _press('Y', 'dispose', 2), *_see('dispose'), dict(op='close', s=1.5)]
    steps += [dict(op='make', id='flora_comberry_01', dx=150, goods=[['ingred_comberry_01', 2]]), dict(op='with', mode='Container', s=2), *_see('plant'),
              pad('r2=1@0.2', 'plant-mine', 1.4), *_see('plant-mine'), _press('A', 'plant-no-put', 1.5), *_see('plant-no-put', False), _press('X', 'plant-all', 2), *_see('plant-all', False),
              dict(op='close', s=1.5)]
    return dict(steps=steps, needs='inventory')


def buttonstrade():
    """A pocket, a merchant and a companion."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    steps = fill + [dict(op='make', id="ra'virr", npc=True, goods=STACKS + [['gold_001', 400]]),
        dict(op='with', mode='Barter', s=2), *_see('merchant'), _press('A', 'buy', 2), *_see('buy'), _press('X', 'offer', 2), *_see('offer'),
        pad('r2=1@0.2', 'my-goods', 1.4), *_see('my-goods'), _press('A', 'sell', 2), *_see('sell'), pad(f'r2=1@0.6 r2=1,b=RIGHT@{TAP} r2=1@0.2', 'haggle', 1), *_see('haggle'),
        _press('X', 'offer2', 2), *_see('offer2'), dict(op='close', s=1.5)]
    steps += [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2), *_see('companion'),
        _press('A', 'take', 2), *_see('take'), _press('A', 'take2', 2), *_see('take2'), _press('A', 'take2-ok', 1.6), *_see('take2-ok', False),
        pad('r2=1@0.2', 'mine', 1.4), *_see('mine'), _press('A', 'give', 2), *_see('give'),
        _press('X', 'carry', 1.6), *_see('carry'), pad('r2=1@0.2', 'carry-over', 1.4), *_see('carry-over'), _press('X', 'carry-down', 2), *_see('carry-down'),
        _press('X', 'carry2', 1.6), _press('B', 'carry2-back', 1.6), *_see('carry2-back'), _press('RS', 'companion-use', 2), *_see('companion-use'),
        _press('Y', 'stats', 2), *_see('stats'), _press('B', 'stats-closed', 1.6), *_see('stats-closed', False), _press('B', 'left', 2), *_see('left')]
    steps += [dict(op='make', id="ra'virr", npc=True, dx=150, dy=0, goods=STACKS), dict(op='with', mode='Container', s=2), *_see('pocket'),
        _press('X', 'pocket-square', 1.5), *_see('pocket-square', False), dict(op='close', s=1.5)]
    return dict(steps=steps, needs='inventory')


CANTONS = dict(foreign=(29888, -79744), telvanni=(43456, -84352), arena=(36544, -86912), olms=(36544, -93312), redoran=(29120, -86912),
               delyn=(29120, -93312), hlaalu=(22208, -84352), fane=(31520, -100608), palace=(32864, -107000))


def vivec(flight=True):
    """Do Vivec's cantons stand there after an arrival, and do they come in time on the way? Arrivals out of a house, looking at a
    neighbouring canton: pictures after 1, 4, 10 and 20 seconds. Then a flight over the city from north to south."""
    import math
    def to(name, x, y, z, target, **more):
        tx, ty = CANTONS[target]
        return dict(op='goto', x=x, y=y, z=z, yaw=round(math.atan2(tx - x, ty - y), 4), alone=True, name=name, **more)
    places = [('strider', 35749, -74467, 200, 'foreign'),        # the owner's arrival of 20 December: canton there after 11 s
              ('foreign-south', 29920, -80957, 3110, 'redoran'), ('telvanni-west', 41906, -84350, 1890, 'arena'),
              ('hlaalu-east', 23732, -84349, 1892, 'redoran'), ('olms-south', 36533, -94832, 1886, 'fane'),
              ('justice', 31731, -97517, 670, 'delyn')]
    steps = [dict(op='safe'), dict(op='wait', s=2)]
    for name, *at in places:
        steps += [dict(op='crowd', cell='Vivec, Arena Pit', s=3), to(name, *at), dict(op='mark', name=name),
                  dict(op='shot', name=name + '-01', s=3), dict(op='shot', name=name + '-04', s=6), dict(op='shot', name=name + '-10', s=10),
                  dict(op='shot', name=name + '-20', s=2), report(name, raw=True), dict(op='clear')]
    if flight:
        steps += [dict(op='crowd', cell='Vivec, Arena Pit', s=3), to('north', 29500, -70500, 3400, 'redoran', air=True), dict(op='wait', s=4), dict(op='clear'),
                  dict(op='fly', name='fly', s=80, every=5), report('fly', raw=True)]
    return dict(steps=steps)



def _wand(seq, label, after=1.4):
    """Buttons of the fake Move wand (go.py --pad --controller MoveNav): A Cross, B Circle, X Square, Y Triangle, RB Move button, r2 T."""
    return pad(' '.join('n/' + s for s in seq.split()), label, after)


def _under(window, row=1, **more):
    return dict(op='under', window=window, row=row, **more)


T = f'r2=1@{TAP}'


def movehands():
    """The owner's controllers in the own pack and at a chest. The fake wand cannot turn, so each time the window comes to the pointer."""
    nav = lambda button, label, times=1: pad(' '.join([f'b={button}/n@0.22 n@0.5'] * times), label, 1)
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3), dict(op='open', s=2), *_see('pack'),
             _under('Inventory', 12), *_see('at12', False), _wand(f'b=X@{TAP}', 'drop'), *_see('drop'),
             _under('Inventory', 11), _wand(T, 'pick-up'), *_see('pick-up'), _wand(f'b=B@{TAP}', 'back'), *_see('back', False),
             _wand(T, 'pick-up2'), _under('Inventory', 20), _wand(T, 'put-down'), *_see('put-down', False),
             _under('Inventory', 10), _wand(f'b=A@{TAP}', 'equip'), *_see('equip', False), _under('Inventory', 1), pad(f'b=A/n@{TAP}', 'nav-cross'), *_see('nav-cross', False),
             nav('DOWN', 'down2', 2), *_see('down2'), _wand(f'b=Y@{TAP}', 'favorite'), *_see('favorite', False), _wand(f'b=Y@{TAP}', 'no-favorite'), *_see('no-favorite', False),
             nav('DOWN', 'down1'), _wand(f'b=A@{TAP}', 'use-selected'), *_see('use-selected', False),
             nav('LB', 'ingredients', 5), _under('Inventory', 4), *_see('ingredients', False), _wand(f'b=X@{TAP}', 'prompt'), *_see('prompt'),
             nav('LEFT', 'one-less'), _wand(f'b=X@{TAP}', 'dropped-some'), *_see('dropped-some', False),
             _wand(f'b=RB@{TAP}', 'move-button'), *_see('move-button', False), _wand(f'b=B@{TAP}', 'cancel'), *_see('cancel', False), _wand(f'b=B@{TAP}', 'closed'), *_see('closed', False), dict(op='close', s=1)]
    steps += [dict(op='make', id='com_chest_02', goods=STACKS), dict(op='with', mode='Container', s=2), *_see('chest'),
              _under('Container', 1), _wand(T, 'from-chest'), *_see('from-chest', False), _under('Inventory', 3), *_see('carried'), _wand(T, 'to-pack'), *_see('to-pack', False),
              _under('Container', 1), _wand(f'b=A@{TAP}', 'take'), *_see('take', False), _under('Inventory', 12), _wand(f'b=A@{TAP}', 'put-in'), *_see('put-in', False),
              _wand(f'b=BACK@{TAP}', 'wand-select'), *_see('wand-select', False),
              _under('Container', 1), _wand(f'b=X@{TAP}', 'take-all', 2), *_see('take-all'), dict(op='close', s=1), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')


def moveshare(first=True, second=True):
    """The owner's controllers with a companion, a mercenary who loses by the trade, and a merchant."""
    fill = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3)]
    steps = fill + [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS), dict(op='with', mode='Companion', s=2), *_see('companion'),
        _under('Inventory', 12), _wand(T, 'mine'), *_see('mine', False), _under('Companion', 1), *_see('over', False), _wand(T, 'given'), *_see('given'),
        # the same with the trigger held down all the way, as one drags with a mouse
        _under('Inventory', 11), dict(op='pad', seq='n/r2=1@4 n@0.2', label='drag', s=1.2), *_see('dragging', False), _under('Companion', 1), dict(op='wait', s=4), *_see('dragged')]   # nothing is carried then, so no Circle here
    steps += [_under('Companion', 1), _wand(T, 'theirs'), *_see('theirs', False), _under('Inventory', 3), _wand(T, 'taken'), *_see('taken', False),
        _under('Inventory', 12), _wand(f'b=A@{TAP}', 'give'), *_see('give', False), _under('Companion', 1), _wand(f'b=A@{TAP}', 'take'), *_see('take', False),
        _under('Inventory', 12), _wand(f'b=X@{TAP}', 'square-up'), *_see('square-up', False), _under('Companion', 2), _wand(f'b=X@{TAP}', 'square-down'), *_see('square-down', False),
        _wand(f'b=Y@{TAP}', 'stats', 2), *_see('stats'), _wand(f'b=B@{TAP}', 'stats-closed', 2), *_see('stats-closed', False), _wand(f'b=B@{TAP}', 'left', 2), *_see('left', False), dict(op='close', s=1)]
    steps += [dict(op='make', id='Calvus Horatius', npc=True, goods=STACKS), dict(op='with', mode='Companion', s=2), _under('Companion', 1), _wand(f'b=A@{TAP}', 'loss', 2), *_see('loss', False),
        _wand(f'b=B@{TAP}', 'leave', 2), *_see('warning'), pad('b=RIGHT/n@0.25 n@0.5', 'second-button'), *_see('second-button')]
    if first and not second:
        return dict(steps=steps, needs='inventory')
    steps = steps if first else fill
    steps += [dict(op='make', id="ra'virr", npc=True, dy=-150, goods=STACKS + [['gold_001', 400]]), dict(op='with', mode='Barter', s=2), *_see('merchant'),
        _under('Trade', 1), _wand(f'b=A@{TAP}', 'buy'), *_see('buy', False), _under('Inventory', 12), _wand(T, 'sell'), *_see('sell'),
        _wand(f'b=X@{TAP}', 'offer', 0.4), dict(op='shot', name='offer1', s=0.6), dict(op='shot', name='offer2', s=0.6), dict(op='shot', name='offer3', s=2), *_see('offer', False),
        # too much: T on the button Max of the merchant's window, then Square; the window stays and the game says why
        dict(op='with', mode='Barter', s=2), _under('Inventory', 12), _wand(f'b=A@{TAP}', 'sell2'), _under('Trade', x=342, y=586), _wand(T, 'max'), *_see('max'),
        _wand(f'b=X@{TAP}', 'refused', 0.3), *[dict(op='shot', name=f'refused{i}', s=0.7) for i in (1, 2, 3, 4)], *_see('refused', False),
        _wand(f'b=B@{TAP}', 'gone', 1.5), *_see('gone', False), dict(op='close', s=1), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')

def storing():
    """Open the main menu's Options window and close it: the game then writes the mods' settings (go.py keeps the file)."""
    steps = [DOCK, dict(op='wait', s=12), dict(op='binds', label='start'), pad('b=START@0.3', 'start', 3), dict(op='shot', name='menu', s=1)]
    steps += [pad(' '.join(['b=DOWN@0.2 n@0.4'] * 4), 'down4', 1), dict(op='shot', name='down4', s=1), pad('b=A@0.3', 'cross', 5), dict(op='shot', name='options', s=1)]
    steps += [pad('b=B@0.3', 'circle', 4), dict(op='shot', name='closed', s=1), pad('b=B@0.3', 'circle2', 3), dict(op='shot', name='after', s=1), dict(op='binds', label='end')]
    return dict(steps=steps, needs='inventory')


def stored():
    """5.37 on the settings 5.36 has stored (go.py --storage): the old pair of buttons is exchanged once. Then the old layout by the
    checkbox and back, and buttons the player has given himself."""
    def own(label, *more):
        return [_press('B', label + '-open', 2.5), *_see(label), _down(1, label + '-down'), *more, _press('B', label + '-close', 1.5)]
    steps = [DOCK, dict(op='wait', s=12), dict(op='binds', label='start'), dict(op='pack', scale=0.03), dict(op='wait', s=3),
             *own('new', _press('X', 'new-square', 2), *_see('new-square')),
             dict(op='binds', label='off', set=dict(b_Ps3Layout=False)), *own('old', _press('X', 'old-square', 2), *_see('old-square')),
             dict(op='binds', label='on', set=dict(b_Ps3Layout=True)), *own('again', _press('X', 'again-square', 2), *_see('again-square', False),),
             dict(op='binds', label='own', set=dict(c_TransferAll='Y', c_Favorite='X')),
             *own('mine', _press('X', 'mine-square', 1.5), *_see('mine-square'), _press('X', 'mine-square2', 1.5), _press('Y', 'mine-triangle', 2), *_see('mine-triangle')),
             # the tick box of the options page itself, by hand (aim.py): off, look at the two buttons, OK; then on again
             dict(op='binds', label='back', set=dict(c_Activate='RightStick', c_TransferAll='X', c_Favorite='Y')),
             _press('START', 'menu', 1.5), dict(op='hold', name='PageOff', s=150), dict(op='binds', label='page-off'), *own('page', _press('X', 'page-square', 2), *_see('page-square')),
             _press('START', 'menu2', 1.5), dict(op='hold', name='PageOn', s=90), dict(op='binds', label='page-on'), *own('page2', _press('X', 'page2-square', 2), *_see('page2-square', False)),
             dict(op='binds', label='end')]
    return dict(steps=steps, needs='inventory')


def movecount():
    """The question "how many" with the owner's controllers: take five of seven, carry some of a stack, drop one of two, cancel."""
    nav = lambda button, label, times=1: pad(' '.join([f'b={button}/n@0.22 n@0.5'] * times), label, 1)
    steps = [DOCK, dict(op='wait', s=12), dict(op='pack', scale=0.05), dict(op='wait', s=3), dict(op='make', id='com_chest_02', goods=STACKS), dict(op='with', mode='Container', s=2),
        _under('Container', 4), _wand(f'b=A@{TAP}', 'ask-take'), *_see('ask-take'), nav('LEFT', 'two-less', 2), *_see('two-less'), _wand(f'b=X@{TAP}', 'five'), *_see('five'),
        _under('Container', 5), _wand(T, 'ask-carry'), *_see('ask-carry'), nav('LEFT', 'one-less'), _wand(f'b=X@{TAP}', 'three'), *_see('three'),
        _under('Inventory', 3), _wand(T, 'three-down'), *_see('three-down', False), _under('Container', 3), _wand(f'b=A@{TAP}', 'ask-again'), _wand(f'b=B@{TAP}', 'no'), *_see('no'),
        _wand(f'b=A@{TAP}', 'ask-l1'), nav('LB', 'minimum'), *_see('minimum'), _wand(f'b=X@{TAP}', 'one'), *_see('one', False), dict(op='close', s=1),
        dict(op='open', s=2), nav('LB', 'ingredients', 6), nav('DOWN', 'down1'), *_see('ingredients'), _wand(f'b=X@{TAP}', 'ask-drop'), *_see('ask-drop'), nav('LEFT', 'one-left'),
        _wand(f'b=X@{TAP}', 'dropped'), *_see('dropped'), _wand(f'b=B@{TAP}', 'closed', 2), *_see('closed', False), dict(op='dump', label='end')]
    return dict(steps=steps, needs='inventory')


def nighttowns():
    """Arrivals by day and at night: does somebody taking a torch into the hand explain the 'no skeleton' lines of the soak?"""
    steps = [dict(op='safe'), DOCK, dict(op='wait', s=6)]
    towns = (('gnaar', -8, 3), ('mora', 13, 14), ('balmora', -3, -2), ('molag', 13, -8))
    for part, hour in (('day', 12), ('night', 21), ('dawn', 10)):
        steps += [dict(op='hour', hour=hour), DOCK, dict(op='wait', s=2)]
        for name, gx, gy in towns if part != 'dawn' else towns[:2]:
            steps += [dict(op='crowd', gx=gx, gy=gy, s=6), dict(op='torches', label=f'{part}-{name}')]
            if part == 'night':
                steps += [dict(op='shot', name=f'{part}-{name}', s=1.5)]
    return dict(steps=steps + [dict(op='wait', s=2)])


def nightcells():
    """Ten towns at night: memory with NPC Schedule's script on the people left behind, and after it was taken off them."""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    steps = [dict(op='safe'), dict(op='hour', hour=23), DOCK, wait(8), report('begin')]
    for gx, gy in ((-3, -2), (-2, 6), (-2, -9), (-2, 2), (2, -13), (-11, 11), (0, -7), (13, -8), (7, 22), (13, 14)):
        steps += [dict(op='crowd', gx=gx, gy=gy, s=7), dict(op='torches', label=f'{gx},{gy}')]
    return dict(steps=steps + [DOCK, wait(100), report('kept'), dict(op='release_people', s=2), wait(100), report('freed'), wait(2)])


def nightfolk():
    """Three towns over two nights: do people go home at 23:00 and stand there again in the morning when their areas were put away in
    between (5.39)? NPC Schedule's own log says who was sent home and who came back: npclog.py NAME --sections."""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    towns = (('balmora', -3, -2), ('aldruhn', -2, 6), ('gnaar', -8, 3))
    at = lambda n, s: dict(op='crowd', gx=towns[n][1], gy=towns[n][2], s=s)
    folk = lambda n, label: dict(op='folk', gx=towns[n][1], gy=towns[n][2], label=f'{label}-{towns[n][0]}')
    steps = [dict(op='safe'), dict(op='hour', hour=12), DOCK, wait(6)]
    for n in range(3):
        steps += [at(n, 6), folk(n, 'day1')]
    steps += [at(0, 4), dict(op='hour', hour=22.95, forward=True), wait(40), folk(0, 'night1'), at(1, 34), folk(1, 'night1'), at(2, 34),
              folk(2, 'night1'), DOCK, wait(90), report('night1'),       # long enough for a second try at putting the areas away
              dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'), wait(15), report('loaded'), dict(op='forget'),
              dict(op='hour', hour=5.95, forward=True), wait(70), report('morning1')]
    for n in range(3):
        steps += [at(n, 8), folk(n, 'day2')]
    steps += [at(0, 4), dict(op='hour', hour=22.95, forward=True), wait(40), folk(0, 'night2'), at(1, 34), folk(1, 'night2'),
              dict(op='hour', hour=5.95, forward=True), wait(35), folk(1, 'dawn2'), DOCK, wait(70), report('end')]
    return dict(steps=steps + [wait(2)])


def lanterns():
    """claude/v540/park: night falls while the player is in an inn close to a moored boat, whose lantern is then put into an area that is loaded but not
    active; the player travels on, the area is put away. Up to 5.39 the lantern's script went on running on freed memory. Back at the boat the
    lantern has to hang where it hung, burn, and follow the boat."""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    lamps = lambda label: dict(op='lamps', label=label, gx=17, gy=4)
    away = lambda s: [dict(op='crowd', gx=-3, gy=-2, s=4), wait(s, name='away')]
    row = [dict(op='board'), wait(2), dict(op='drive', throttle=1, s=5, keep=True), dict(op='drive', throttle=0, s=2, keep=True), lamps('rowed'),
           dict(op='shot', name='rowed'), dict(op='release'), wait(3)]
    return dict(steps=[dict(op='safe'), dict(op='hour', hour=12), DOCK, wait(8), lamps('noon'), dict(op='crowd', cell='Sadrith Mora, Gateway Inn', s=4),
                       dict(op='hour', hour=19.97, forward=True), wait(12), lamps('nightfall'), *away(70), DOCK, wait(8), lamps('back'), dict(op='clear'),
                       dict(op='shot', name='back'), *row, dict(op='crowd', gx=-2, gy=6, s=4), wait(45), DOCK, wait(6), lamps('again'), wait(1)])


def _boats():
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    area = dict(mora=(17, 4), ebon=(2, -13), gnaar=(-8, 3), dagon=(7, 22))
    look = lambda place, label: dict(op='chests', label=label, gx=area[place][0], gy=area[place][1])
    fill = lambda place: dict(op='fill', label=place, gx=area[place][0], gy=area[place][1])
    at = lambda place, s=8: dict(op='crowd', gx=area[place][0], gy=area[place][1], s=s)
    far = dict(op='crowd', gx=-3, gy=-2, s=4)
    row = lambda s, back=False: [dict(op='toboat'), dict(op='board'), wait(2), dict(op='drive', throttle=-1 if back else 1, s=s, keep=True),
                                 dict(op='drive', throttle=0, s=2, keep=True), dict(op='release'), wait(5)]
    return wait, look, fill, at, far, row


def chests():
    """claude/v540/boats: chests and lanterns stay with their boat over an area that is put away and over loads far away; "reset boat positions" with the
    player on the boat, beside it and far from it. At night, so that the lanterns are there too."""
    wait, look, fill, at, far, row = _boats()
    again = [dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'), dict(op='forget')]
    return dict(steps=[
        dict(op='safe'), dict(op='hour', hour=21), DOCK, wait(8), fill('mora'), look('mora', 'mora'), at('ebon'), wait(4), fill('ebon'), look('ebon', 'ebon'),
        far, wait(50, name='away'), at('ebon'), wait(4), look('ebon', 'ebon-walk'),
        far, *again, at('ebon'), wait(4), look('ebon', 'ebon-load'), far, *again, at('ebon'), wait(4), look('ebon', 'ebon-load2'), dict(op='shot', name='ebon'),
        DOCK, wait(8), dict(op='clear'), look('mora', 'mora2'), *row(9), look('mora', 'rowed'), dict(op='shot', name='rowed'),
        dict(op='reset'), look('mora', 'on-board'), DOCK, wait(4), dict(op='reset'), wait(2), look('mora', 'reset'), dict(op='shot', name='reset'),
        *row(9), look('mora', 'rowed2'), far, wait(50, name='away2'), dict(op='reset'), wait(2), DOCK, wait(8), look('mora', 'reset-far'), dict(op='shot', name='reset-far'),
        *row(9), far, *again, dict(op='reset'), wait(2), DOCK, wait(8), look('mora', 'reset-load'), *row(3), look('mora', 'sails'), wait(1)])


def oldchests():
    """A save of the soak with 5.38, in which Ebonheart and Gnaar Mok have two sets of chests in the same places (--save FILE). Gold goes into all of them from
    far away; the new scripts have to put each pair together, without losing any, and keep it that way over the next save."""
    wait, look, fill, at, far, row = _boats()
    steps = [dict(op='safe'), DOCK, wait(3), dict(op='load')]
    first = len(steps) + 1
    steps += [wait(5), dict(op='safe'), dict(op='hour', hour=21), far, fill('ebon'), fill('gnaar'), wait(2), at('ebon'), wait(5), look('ebon', 'ebon'), dict(op='shot', name='ebon'),
              at('gnaar'), wait(5), look('gnaar', 'gnaar'), dict(op='shot', name='gnaar'), dict(op='forget'), far, dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'),
              dict(op='forget'), at('ebon'), wait(5), look('ebon', 'ebon2'), at('gnaar'), wait(5), look('gnaar', 'gnaar2'), dict(op='reset'), wait(2),
              DOCK, wait(8), look('mora', 'mora'), wait(1)]
    return dict(steps=steps, id='oldchests', foreign=first)


def boatpage():
    """"Reset boat positions" by hand: the gondola is rowed away, then Mod Config is steered from outside with live.py (the waiting step's clock stands still)."""
    wait, look, fill, at, far, row = _boats()
    return dict(steps=[dict(op='safe'), DOCK, wait(8), fill('mora'), dict(op='clear'), *row(9), DOCK, wait(4), look('mora', 'rowed'), dict(op='shot', name='rowed'),
                       wait(40, name='live'), look('mora', 'home'), dict(op='shot', name='home'), wait(20, name='live2'), wait(1)])


def clocknight():
    """The owner's console lets night follow the PS3's clock. With --sky 22:58:50: two towns and two inns as 23:00 passes, their areas put
    away, a save and a load while away, back at night, away again and a save that stays behind for clockmorning."""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    at = lambda n, s: dict(op='crowd', gx=(-3, -2)[n], gy=(-2, 6)[n], s=s)
    folk = lambda n, label: dict(op='folk', gx=(-3, -2)[n], gy=(-2, 6)[n], label=label + ('-balmora', '-aldruhn')[n])
    inn = lambda name: dict(op='crowd', cell='Balmora, ' + name, s=12)
    return dict(steps=[
        dict(op='safe'), at(1, 6), folk(1, 'evening'), at(0, 6), folk(0, 'evening'), dict(op='sky', past=23.0), wait(50), folk(0, 'night'),
        inn('Lucky Lockup'), inn('Eight Plates'), at(1, 40), folk(1, 'night'), DOCK, wait(90), report('away'),
        dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'), wait(15), report('loaded'), dict(op='forget'),
        at(0, 35), folk(0, 'late'), at(1, 20), folk(1, 'late'), DOCK, wait(80), report('end'), dict(op='save', s=4), wait(2)], id='clocknight')


def clockmorning():
    """The save clocknight left behind, started again shortly before 6:00 (--save FILE --sky 05:58:00): is everybody back in place?"""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    at = lambda n, s: dict(op='crowd', gx=(-3, -2)[n], gy=(-2, 6)[n], s=s)
    folk = lambda n, label: dict(op='folk', gx=(-3, -2)[n], gy=(-2, 6)[n], label=label + ('-balmora', '-aldruhn')[n])
    steps = [dict(op='safe'), DOCK, wait(3), dict(op='load')]
    first = len(steps) + 1
    steps += [wait(5), dict(op='safe'), report('loaded'), dict(op='sky', past=6.0), wait(75), report('morning'), at(0, 10), folk(0, 'morning'),
              at(1, 10), folk(1, 'morning'), DOCK, wait(70), report('end'), dict(op='forget'), wait(2)]
    return dict(steps=steps, id='clockmorning', foreign=first)


def taunted():
    """AURA's taunt option on (--taunts): everybody near gets its script; the area is put away and comes back; do they have it again?"""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    at = lambda n, s: dict(op='crowd', gx=(-3, -2)[n], gy=(-2, 6)[n], s=s)
    folk = lambda n, label: dict(op='folk', gx=(-3, -2)[n], gy=(-2, 6)[n], label=label + ('-balmora', '-aldruhn')[n])
    return dict(steps=[dict(op='safe'), at(0, 12), folk(0, 'first'), at(1, 12), folk(1, 'first'), DOCK, wait(95), report('away'),
                       at(0, 12), folk(0, 'again'), at(1, 12), folk(1, 'again'), wait(2)], id='taunted')


def stuck():
    """A save of the two-hour soak in which 23 areas hold people with NPC Schedule's script (as on the console): memory after loading it,
    and after three more towns and a save of its own. With --save FILE."""
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    steps = [dict(op='safe'), DOCK, wait(5), report('fresh'), dict(op='load')]
    first = len(steps) + 1
    steps += [wait(5), dict(op='safe'), DOCK, wait(8), report('loaded'), wait(70), report('settled')]
    for gx, gy in ((-3, -2), (-2, 6), (13, 14)):
        steps += [dict(op='crowd', gx=gx, gy=gy, s=8), dict(op='turn', s=8)]
    steps += [DOCK, wait(70), report('towns'), dict(op='forget'), dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'), DOCK, wait(30),
              report('again')]
    return dict(steps=steps + [wait(2)], id='stuck', foreign=first)


def cursed():
    """A follower who loses all strength to a greater bonewalker's curse: what the share window says, that nobody can follow in that state, and
    that strength potions out of the own pack (R3 in the share window) put it right."""
    ashore = dict(op='goto', x=143030, y=37530, z=200, yaw=-0.1814)
    gap = lambda label: dict(op='gap', label=label)
    share = lambda name: [dict(op='with', mode='Companion', s=2), *_see(name)]
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150,
                                               goods=[['iron_cuirass', 1], ['p_restore_strength_e', 3], ['misc_com_bottle_01', 40]]),
             dict(op='follow', s=4), gap('made'), ashore, dict(op='wait', s=14), gap('healthy'), *share('healthy'), dict(op='close', s=1.5),
             dict(op='curse', times=20, s=4), gap('cursed'), DOCK, dict(op='wait', s=14), gap('left-behind'), ashore, dict(op='wait', s=3),
             *share('cursed'), _press('Y', 'stats', 2), dict(op='shot', name='stats', s=2.6), _press('B', 'stats-closed', 1.6),
             _down(1, 'to-potions'), dict(op='dump', label='on-potions'), _press('RS', 'drink1', 2), _press('RS', 'drink2', 2), *_see('drunk'),
             dict(op='close', s=3), gap('drunk'), DOCK, dict(op='wait', s=14), gap('follows-again'), *share('after'), dict(op='close', s=1.5)]
    return dict(steps=steps, needs='inventory')


def cured():
    """Who drinks a potion used in the share window (player and follower both weakened), and is the follower well again once they drink themselves?"""
    ashore = dict(op='goto', x=143030, y=37530, z=200, yaw=-0.1814)
    gap = lambda label: dict(op='gap', label=label)
    drink = dict(op='drink', item='p_restore_strength_e', s=2.5)
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150,
                                               goods=[['iron_cuirass', 1], ['p_restore_strength_e', 6], ['misc_com_bottle_01', 40]]),
             dict(op='follow', s=3), dict(op='curse', times=20, s=3), dict(op='curse', times=3, me=True, s=3), gap('both-cursed'),
             dict(op='with', mode='Companion', s=2), _down(1, 'to-potions'), _press('RS', 'use1', 2), dict(op='close', s=3), gap('used-in-window'),
             ashore, dict(op='wait', s=12), gap('left-behind'), drink, gap('drank1'), drink, gap('drank2'), dict(op='wait', s=12), gap('follows'),
             DOCK, dict(op='wait', s=12), gap('follows-back'), *_see('cured')]
    return dict(steps=steps, needs='inventory')


def reading(hands=False, shut=False):
    """claude/v539/take: Cross takes the scroll or the book that is open, wherever the pointer is; T does not, nor Cross on a page arrow, nor with a
    scroll of the player's own. hands: the fake wand (its pointer stays in the middle of the picture) and Navigation; else the DualShock 3, whose
    pointer aim.py steers onto the arrow in the step 'hold Arrow'."""
    # shut: close what is still open before the next thing is laid down (its timer stands still while something is open): for the old behaviour of Cross
    scroll, book = 'sc_ondusisunhinging', 'bk_BriefHistoryEmpire1'
    lay = lambda item, label: [dict(op='close', s=1)] * shut + [dict(op='lay', item=item, s=2), dict(op='taken', label=label + '-open'), dict(op='shot', name=label, s=1.6)]
    said = lambda label: dict(op='taken', label=label)
    steps = [DOCK, dict(op='wait', s=10)]
    if hands:
        cross, circle = f'b=A@{TAP}', f'b=B@{TAP}'
        steps += [*lay(scroll, 'scroll'), _wand(cross, 'cross', 1.5), said('scroll-cross'), dict(op='shot', name='after-scroll', s=1.6),
                  *lay(book, 'book'), _wand(cross, 'cross', 1.5), said('book-cross'),
                  *lay(book, 'book-nav'), pad(f'b=A/n@{TAP}', 'nav-cross', 1.5), said('book-nav-cross'),
                  *lay(scroll, 'scroll-t'), _wand(T, 'trigger', 1.5), said('scroll-trigger'), _wand(circle, 'circle', 1.5), said('scroll-circle')]
    else:
        steps += [*lay(scroll, 'scroll'), _press('A', 'cross', 1.5), said('scroll-cross'),
                  *lay(scroll, 'pointer'), pad('lx=0.3@0.12 n@0.3', 'stick', 1), dict(op='shot', name='pointer-shown', s=1.6), _press('A', 'cross', 1.5), said('pointer-cross'),
                  *lay(book, 'book'), pad('lx=0.3@0.12 n@0.3', 'stick', 1), dict(op='hold', name='Arrow', s=25), said('book-arrow'), dict(op='shot', name='book-arrow', s=1.6),
                  _press('B', 'circle', 1.5), said('book-circle')]
    steps += [dict(op='close', s=1), dict(op='make', item=scroll), dict(op='mode', mode='Scroll', item=scroll, s=2), dict(op='shot', name='own', s=1.6),
              _wand(f'b=A@{TAP}', 'cross-own', 1.5) if hands else _press('A', 'cross-own', 1.5), said('own-cross'), dict(op='close', s=1)]
    return dict(steps=steps, needs='inventory')


def stealing(hands=False):
    """A book lies in front of a guard who looks on: first one that belongs to nobody, then one of the guard's. Cross takes both, and only the second is theft (crime=).
    hands: the wand's Cross with its pointer in the middle; else the DualShock 3 without a pointer, the game's own way since ever."""
    book, cross = 'bk_BriefHistoryEmpire1', (_wand(f'b=A@{TAP}', 'cross', 1.5) if hands else _press('A', 'cross', 1.5))
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150, goods=[['common_shirt_01', 1]])]
    for name, owner in (('free', None), ('owned', 'imperial guard')):
        steps += [dict(op='close', s=1), dict(op='lay', item=book, s=2, **({'owner': owner} if owner else {})), dict(op='taken', label=name + '-open'),
                  dict(cross), dict(op='taken', label=name + '-cross')]
    return dict(steps=steps + [dict(op='wait', s=2), dict(op='taken', label='later'), dict(op='shot', name='later', s=1.6), dict(op='close', s=1)], needs='inventory')


def readedges():
    """DualShock 3, its pointer steered by aim.py: Cross on Close of a scroll, on Close of a book, on the scroll bar of a long scroll and then beside it."""
    steps = [DOCK, dict(op='wait', s=10)]
    for name, item in (('CloseScroll', 'sc_ondusisunhinging'), ('CloseBook', 'bk_BriefHistoryEmpire1'), ('Bar', 'longest scroll')):
        steps += [dict(op='close', s=1), dict(op='lay', item=item, s=2), dict(op='taken', label=name + '-open'), pad('lx=0.3@0.12 n@0.3', 'stick', 1),
                  dict(op='hold', name=name, s=240 if name == 'Bar' else 40), dict(op='taken', label=name + '-after')]
    return dict(steps=steps + [dict(op='close', s=1)], needs='inventory')


def drinkold():
    """The DualShock 3 with "PS3 button layout" switched off: a potion used in the companion's pack is for the player, as before 5.39 (there nothing is selected until the
    D-pad is pressed, and Cross is Use, Square picks up, R3 takes all). Then a creature as companion."""
    goods = [['p_restore_strength_e', 6], ['ingred_kwama_cuttle_01', 3]]
    use = lambda label: [_press('RS', label, 2), *_see(label)]
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150, goods=goods), dict(op='curse', times=20, s=3), dict(op='curse', times=5, me=True, s=3),
             dict(op='gap', label='cursed'), dict(op='binds', set={'b_Ps3Layout': False}, label='layout-off', s=2), dict(op='with', mode='Companion', s=2), *_see('old-share'), _down(1, 'old-down'), *_see('old-selected'), _press('A', 'old-cross', 2), *_see('old-cross'), *use('old-r3'), _press('X', 'old-square', 2), *_see('old-square'), _press('B', 'old-back', 1),
             dict(op='close', s=3), dict(op='gap', label='old-used'), dict(op='binds', set={'b_Ps3Layout': True}, label='layout-on', s=2),
             dict(op='make', id='guar_pack', npc=True, dx=120, dy=-100, goods=goods), dict(op='curse', times=20, s=3), dict(op='gap', label='guar-cursed'),
             dict(op='with', mode='Companion', s=2), *_see('guar-share'), *use('guar-use'), dict(op='close', s=3), dict(op='gap', label='guar-used')]
    return dict(steps=steps, needs='inventory')


def drinkoldhand():
    """The wand with "PS3 button layout" switched off, its pointer on the potion in the companion's pack: Cross is Use there and means the player, as before 5.39.
    Then the layout on again and Square on the same row: the companion."""
    goods = [['p_restore_strength_e', 6], ['ingred_kwama_cuttle_01', 3]]
    use = lambda button, label: [_under('Companion', 1), _wand(f'b={button}@{TAP}', label, 2), *_see(label), dict(op='close', s=3), dict(op='gap', label=label)]
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150, goods=goods), dict(op='curse', times=20, s=3), dict(op='curse', times=5, me=True, s=3),
             dict(op='gap', label='cursed'), dict(op='binds', set={'b_Ps3Layout': False}, label='layout-off', s=2), dict(op='with', mode='Companion', s=2), *use('A', 'old-cross'),
             dict(op='binds', set={'b_Ps3Layout': True}, label='layout-on', s=2), dict(op='with', mode='Companion', s=2), *use('X', 'new-square')]
    return dict(steps=steps, needs='inventory')


def drinkdpad():
    """Move and Navigation: the potion in the guard's pack is selected with the D-pad while the wand points elsewhere; Square gives it to him, on the shirt it
    picks up. Then the same with the button layout switched off, where a potion is for the player."""
    down, up = pad('b=DOWN/n@0.22 n@0.5', 'down', 1), pad('b=UP/n@0.22 n@0.5', 'up', 1)
    aside = dict(op='under', window='Companion', x=-120, y=200)
    square = lambda label: [_wand(f'b=X@{TAP}', label, 2), *_see(label)]
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150,
                                               goods=[['common_shirt_01', 1], ['p_restore_strength_e', 6], ['ingred_kwama_cuttle_01', 3], ['misc_com_bottle_01', 40]]),
             dict(op='curse', times=20, s=3), dict(op='curse', times=3, me=True, s=3), dict(op='gap', label='both-cursed'), dict(op='with', mode='Companion', s=2), aside, *_see('share'),
             down, down, *_see('selected', False), *square('square-potion'), *square('square-again'), up, *square('square-shirt'), _wand(f'b=B@{TAP}', 'back', 1), dict(op='close', s=3), dict(op='gap', label='used'),
             dict(op='binds', set={'b_Ps3Layout': False}, label='layout-off', s=2), dict(op='with', mode='Companion', s=2), dict(op='dump', label='old-layout'), dict(op='shot', name='old-layout', s=1.6), dict(op='close', s=1)]
    return dict(steps=steps, needs='inventory')


def drinkshare(hands=False):
    """claude/v539/drink: a potion and food used in a follower's own pack are for the follower, a shirt still for the player; then he follows again.
    hands: the fake Move wand and Navigation (Square), else the DualShock 3 (R3)."""
    ashore = dict(op='goto', x=143030, y=37530, z=200, yaw=-0.1814)
    gap = lambda label: dict(op='gap', label=label)
    steps = [DOCK, dict(op='wait', s=10), dict(op='make', id='imperial guard', npc=True, dy=-150,
                                               goods=[['common_shirt_01', 1], ['p_restore_strength_e', 6], ['ingred_kwama_cuttle_01', 3], ['misc_com_bottle_01', 40]]),
             dict(op='follow', s=3), dict(op='curse', times=20, s=3), dict(op='curse', times=3, me=True, s=3), gap('both-cursed'), dict(op='with', mode='Companion', s=2), *_see('share')]
    if hands:
        for row in (1, 2, 3, 4):
            steps += [_under('Companion', row), _wand(f'b=X@{TAP}', f'square{row}', 2), *_see(f'square{row}'), _wand(f'b=B@{TAP}', f'back{row}', 1)] if row in (1, 4) else [
                _under('Companion', row), _wand(f'b=X@{TAP}', f'square{row}', 2), *_see(f'square{row}')]
        steps += [_under('Companion', 2), _wand(T, 'pick-up'), *_see('pick-up'), _wand(f'b=B@{TAP}', 'back')]
    else:
        up = pad(' '.join(['b=UP@0.22 n@0.5'] * 2), 'up2', 1.2)
        steps += [_down(1, 'to-potions'), _press('RS', 'potion1', 1), dict(op='shot', name='potion1', s=1.2), *_see('potion1', False), _press('RS', 'potion2', 2), *_see('potion2', False),
                  _down(1, 'to-food'), _press('RS', 'food', 1), dict(op='shot', name='food', s=1.2), *_see('food', False), up, _press('RS', 'shirt', 2), *_see('shirt')]
    steps += [dict(op='close', s=3), gap('used'), ashore, dict(op='wait', s=12), gap('ashore'), dict(op='with', mode='Companion', s=2), *_see('later'), dict(op='close', s=1)]
    return dict(steps=steps, needs='inventory')


PLANS = dict(lanterns=lanterns, chests=chests, oldchests=oldchests, boatpage=boatpage, drinkdpad=drinkdpad, readhand=lambda: reading(True), readhandshut=lambda: reading(True, True), stealing=stealing, stealinghand=lambda: stealing(True), readedges=readedges, drinkold=drinkold, drinkoldhand=drinkoldhand, readpad=reading, cursed=cursed, cured=cured, drinkshare=drinkshare, drinkhands=lambda: drinkshare(True), nightfolk=nightfolk, clocknight=clocknight, clockmorning=clockmorning, taunted=taunted, stuck=stuck, nightcells=nightcells, nighttowns=nighttowns, outside=outside, outsidehidden=outsidehidden, outsidehold=outsidehold, outsideground=outsideground, outsidepadground=outsidepadground, outsidelayout=outsidelayout, outsidepad=outsidepad, outsidepad536=lambda: outsidepad('X'), pushes=pushes, lift=lift, padlast=padlast, boxpack=boxpack, shownshort=shownshort, loadsix=lambda: loads(6), padmine=padmine, padstock=padstock, padquestion=lambda: padhand(6), padbefore=padbefore, padclicks=padclicks, padclicks2=lambda: padclicks(1), padtour=padtour, padhand=padhand, closing=closing, boxcircle=boxcircle, moveoffer=moveoffer, switched=switched, mapstep=mapstep, quitting=quitting, movecount=movecount, storing=storing, stored=stored, movehands=movehands, moveshare=lambda: moveshare(second=False), movetrade=lambda: moveshare(first=False), buttonsshare=buttonsshare, buttonsmore=buttonsmore, movewhere=movewhere, movelive=movelive, buttonspack=buttonspack, buttonschest=buttonschest, buttonstrade=buttonstrade, vivec=vivec, vivecstay=lambda: vivec(False), sharelive=sharelive, own=own, maps=maps, mapsagain=mapsagain, mapstwice=lambda: mapsagain(2), split=split, splitlive=splitlive, splitleave=splitleave, lastcreatures=lastcreatures, stand=stand, loads=loads, walks=walks, big=big, musterlong=musterlong, musterpics=musterpics, muster=muster, parade=parade, creatures=creatures, ashore=ashore, tour=tour, crowd=crowd, shown=shown, sides=sides, fleet=fleet, crew=crew, boats=boats, cycles=cycles, scrape=scrape, boarding=boarding, first=first, ride=ride, pack=pack, browse=browse, look=look, idle=idle, helm=helm, row=row, uses=uses)
