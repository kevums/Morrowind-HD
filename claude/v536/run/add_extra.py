"""Puts the three extra plans and test scripts (NAME.new) in place and lists five extra tests behind twin539. Run once."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path

loader = importlib.machinery.SourceFileLoader('plans_new', 'claude/v536/run/plans.py.new')
module = importlib.util.module_from_spec(importlib.util.spec_from_loader('plans_new', loader))
loader.exec_module(module)
for n in ('stealing', 'stealinghand', 'readedges', 'drinkold', 'readhand', 'drinkdpad', 'shownshort', 'buttonstrade'):
    print(n, len(module.PLANS[n]()['steps']))
name = lambda l: (l.split()[1] if l.split()[0] in ('shots', 'prof') else l.split()[0])
q = Path('claude/v536/run/queue539.txt')
lines = q.read_text(encoding='utf-8').rstrip('\n').split('\n')
at = next(i for i, l in enumerate(lines) if name(l) == 'twin539')
new = ['theft539 --link take539q --mods 539 --mask 7 --plan stealinghand --pad --controller MoveNav --limit 420',
       'theftpad539 --link take539q --mods 539 --mask 7 --plan stealing --pad --limit 420',
       'edges539 --link take539q --mods 539 --mask 7 --plan readedges --pad --limit 700',
       'drinkold539 --link take539q --mods 539 --mask 7 --plan drinkold --pad --limit 420',
       'shots trade539 --link take539q --mods 539 --mask 7 --plan buttonstrade --pad --limit 600']
assert not {name(l) for l in lines} & {name(l) for l in new}
for p in ('claude/v536/run/plans.py', 'claude/v536/run/probe/P536Pack.lua', 'claude/v536/run/probe/P536PackGlobal.lua'):
    os.replace(p + '.new', p)
lines[at + 1:at + 1] = new
n = q.with_suffix('.new')
n.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
os.replace(n, q)
print([f'{i} {name(l)}' for i, l in enumerate(lines, 1)][at:])
