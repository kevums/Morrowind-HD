"""One emulator run of a link with the 5.36 (or 5.35) mods, on Codex's route runner. Windows Python.

  python -B claude/v536/run/go.py NAME --link hull536a [--mask 7] [--plan ride] [--mods 535|536] [--display 720p]
      [--switch NAME[=VALUE]]... [--limit SECONDS]

Takes claude/rpcs3.lock like every other build and run, works on temporary copies of the mod folders, checks that the
private fixture is clean before and after, and stops the emulator as soon as the plan reports its end.
Results: claude/v536/run/out/NAME/ (inputs, telemetry copies, summary). Raw logs stay in the emulator's run folder.
"""
from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
V536 = HERE.parent
WORK = V536.parents[1]
LAB = WORK / 'splitscreen/perf/lab'
sys.path[:0] = [str(HERE), str(V536 / 'mods'), str(LAB), str(LAB.parent)]
import display
from display import solo
import make
import mine
import plans
import probe
import shipped

PREFIX = 'psreal-balmora-delivery-v513-split520-'
MODS = Path('USRDIR/userdata/openmw')
# Engine scripts the emulator's folder has in OpenMW's own version; the console has the port's (since v4.56 / 4.78).
SHIPPED = 'USRDIR/openmw/resources/vfs/'
SCRIPTS = ('scripts/omw/settings/menu.lua', 'scripts/omw/settings/renderers.lua', 'scripts/omw/input/playercontrols.lua',
           'scripts/omw/input/smoothmovement.lua')
NAMES = ('inventory-redone', 'watercraft')
FLAGS = {bit: solo.HDD / 'game/OMWP00010' / MODS / f'gameplay-extras.cfg.{bit}' for bit in (1, 2, 4)}
LOCK = WORK / 'claude/rpcs3.lock'
VIEW = 5165   # the route runner's view distance, which is the owner's
OUT = HERE / 'out'

# 'packed' simulates the 1080p eye pair at 24 Hz (Codex's two switches); 'packed720' is the 720p pair, for split screen. Use --quality Balanced with it.
MODES = dict(display.MODES, packed720=display.Mode('frame-packed-720p30', 2, 1, 1280, 720, 30))


def payload(version, out):
    """The two mods as one version ships them: (hashes, names that differ from 5.35)."""
    if version in ('535', '536'):
        return make.make(out, {} if version == '535' else None)
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location('make' + version, WORK / f'claude/v{version}/mods/make{version}.py')
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.make(out)


BESIDE = HERE / 'beside-others'      # made only on the owner's word: another project's emulator may go on beside ours
OWN = "Get-Process -Name rpcs3 -ErrorAction SilentlyContinue"
APART = OWN + " | Where-Object { -not $_.Path -or $_.Path -like '" + str(WORK) + "\\*' }"


def others():
    """An emulator that forbids a start: any at all, or with BESIDE only one from this workspace (or one that hides its path)."""
    return [p for p, path in mine.emulators().items() if not BESIDE.exists() or path is None or path.is_relative_to(WORK)]


@contextmanager
def slot(name):
    """The exclusive build-and-run lock of both work lines (same protocol as splitscreen/build_slot.py)."""
    mark = f'opus-work {datetime.now().isoformat(timespec="seconds")} claude/v536/run/go.py {name}'
    print('Waiting for the emulator slot', flush=True)
    while True:
        try:
            with LOCK.open('x') as f:
                f.write(mark)
            break
        except (FileExistsError, PermissionError):
            time.sleep(1)
    try:
        assert not [p for p, path in mine.emulators().items() if path is None or path.is_relative_to(WORK)], 'our own emulator still runs'
        yield
    finally:
        if LOCK.is_file() and LOCK.read_text() == mark:
            LOCK.unlink()


def entries():
    """What stands in the game's user folder: files the run itself leaves there would reach every later run."""
    user = solo.HDD / 'game/OMWP00010' / MODS
    return {p.name for p in user.iterdir()} | {p.relative_to(user).as_posix() for p in (user / 'saves').rglob('*') if p.is_file()}


# Two mods whose copy in the emulator's folder is older than the released one; the old files are kept in emulator-mods.
OLDER = ('npc-schedule-v1/content/scripts/npcschedule_global.lua',
         'npc-schedule-v1/content/scripts/npcschedule_settings.lua',
         'npc-schedule-v1/content/scripts/npcschedule_shared.lua',
         'npc-schedule-v1/content/l10n/NPCSchedule/en.yaml',
         'weather-sounds-v1/content/claude-weather-sounds.omwscripts',
         'weather-sounds-v1/content/l10n/PS3Aura/en.yaml',
         'weather-sounds-v1/content/scripts/ps3aura/options.lua',
         'weather-sounds-v1/content/scripts/ps3aura/player.lua',
         'weather-sounds-v1/content/scripts/ps3aura/settings.lua',
         'weather-sounds-v1/content/scripts/ps3aura/global.lua',
         'weather-sounds-v1/content/scripts/aura_openmw/outdoor/outdoors_data.lua')


def released(taunts):
    """{file: its bytes in 5.39}, for --released. NPC Schedule writes its own log here; taunts: AURA's taunt option starts switched on."""
    files = {}
    for name in OLDER:
        new = WORK / 'claude/v539/release/stage' / MODS / name
        data = (new if new.is_file() else shipped.source((MODS / name).as_posix())).read_bytes()
        old, wanted = ((b'ENABLE_LOGS            = false', b'ENABLE_LOGS            = true') if name.endswith('npcschedule_shared.lua') else
                       (b'toggle("PC_TAUNT_NPC_ENABLED")', b'toggle("PC_TAUNT_NPC_ENABLED", true)') if taunts and name.endswith('options.lua') else (b'', b''))
        assert not old or data.count(old) == 1, name
        files[solo.HDD / 'game/OMWP00010' / MODS / name] = data.replace(old, wanted) if old else data
    return files


def absent():
    display.clean_fixture()
    for name in OLDER:
        assert (solo.HDD / 'game/OMWP00010' / MODS / name).read_bytes() == (HERE / 'emulator-mods' / name).read_bytes(), (name, 'put the file from emulator-mods back')
    config = solo.HDD / 'game/OMWP00010/USRDIR/config'
    for name in ('hull-scope-off', 'hull-verify', 'oar-native-off', 'old-bones-kept', 'anim-files-dropped', 'lua-share-off', 'lua-pace-off', 'helm-look-original',
                 'view-cache-cleared', 'lua-ui-original', 'lua-ui-verify', 'registry-spent-wins', 'ui-buffers-original', 'hidden-lists-built',
                 'ordinary-census-on', 'local-map-original', 'companion-window-original', 'large-scenery-original', 'file-map-original',
                 'lua-functions-apart', 'park-schedule-off', 'park-scripts-kept'):
        assert not (config / name).exists(), name
    for path in [*FLAGS.values(), *(solo.HDD / 'game/OMWP00010' / MODS / n for n in (*NAMES, 'splitscreen-mp'))]:
        assert not path.exists() and not path.is_symlink(), path


def emulator(options):
    """[(line, line)]: the emulator's own settings to change for one run, 'Shader Mode=Shader Recompiler'; its file has each name once."""
    text, pairs = (solo.HDD.parent / 'config/config.yml').read_text(encoding='utf-8'), []
    for option in options:
        key, value = option.replace('_', ' ').split('=', 1)   # the run list splits at blanks: Shader_Mode=Shader_Recompiler
        found = re.findall(rf'(?m)^ +{re.escape(key)}: .*$', text)
        assert len(found) == 1, (key, found)
        assert re.fullmatch(r'[A-Za-z0-9 ]+', value), value
        pairs.append((found[0], found[0].split(':')[0] + ': ' + value))
    return pairs


TITLE = False


def launcher(temp, seconds, pad=False, options=()):
    """Codex's patched launcher and runner; the world window lasts `seconds` and ends with the plan. pad: padfeed.py plays player 1
    (2: and player 2; 3: as a Navigation controller, beside a fake Move wand)."""
    ps, py = display.sources(temp)
    if BESIDE.exists():
        ps = display.replace(ps, f'    if ({OWN}) {{ throw', f'    if ({APART}) {{ throw')
        py = display.replace(py, f'guard = "if ({OWN}) {{ exit 1 }}"', f'guard = {f"if ({APART}) {{ exit 1 }}"!r}')
    else:   # one at a time: everything is made ready first, and the wait for another project's emulator stands right before the start
        ps = display.replace(ps, f"    if ({OWN}) {{ throw 'RPCS3 already running' }}", '    # looked at right before the start')
        py = display.replace(py, f'guard = "if ({OWN}) {{ exit 1 }}"', 'guard = "exit 0"')
    if TITLE:   # stop at the title screen, no save is loaded: live.py plays from there
        ps = display.replace(ps, '$configText += "`nload-savegame=`"/dev_hdd0/game/OMWP00010/$relativeSave`"`n"', '# title')
    ps = display.replace(ps, 'elseif ($SettledWorldFrame) { 180 }', f'elseif ($SettledWorldFrame) {{ {seconds} }}')
    ps = display.replace(ps, "        if ($SkyVisibilityCheck) {\n            if (Test-Path -LiteralPath (Join-Path $output 'sky-visual-failed')) { break }",
                         """        try {
            $p536 = [IO.File]::Open((Join-Path $emu 'log/TTY.log'), [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
            try { $p536text = [IO.StreamReader]::new($p536).ReadToEnd() } finally { $p536.Dispose() }
            # Only the log of this start: the last run's DONE stays there until the emulator begins a new one.
            if ((Get-Item -LiteralPath (Join-Path $emu 'log/TTY.log')).LastWriteTimeUtc -gt $p536start -and
                $p536text -match '\\[P536\\] (DONE|FAIL)') { Start-Sleep -Seconds 4; break }
        } catch [System.IO.IOException] { }
        if ($SkyVisibilityCheck) {
            if (Test-Path -LiteralPath (Join-Path $output 'sky-visual-failed')) { break }""")
    start = "    $process = Start-Process -FilePath $exe -ArgumentList $argsForLaunch"
    # The look itself can fail while the PC is out of memory (folkkept540, 2026-12-23): then it is not an answer, look again later.
    wait = '' if BESIDE.exists() else f'    while ($true) {{ try {{ if (-not ({OWN})) {{ break }}; Start-Sleep -Milliseconds 300 }} catch {{ Start-Sleep -Seconds 5 }} }}\n'
    ps = display.replace(ps, start, wait + '    $p536start = [DateTime]::UtcNow\n' + start)
    who = {2: ", 'two'", 3: ", 'move'", 4: ", 'movepad'"}.get(pad, '')
    if pad:
        ps = display.replace(ps, "    $argsForLaunch = @('--no-gui', ('\"' + $launchImage + '\"'))\n", f"""    $p536 = @('-B', '{HERE / 'padfeed.py'}', (Join-Path $emulatorSource 'config/input_configs/global/Default.yml'),
        (Join-Path $emu 'config/input_configs/global/Default.yml'), (Join-Path $emu 'log/TTY.log'), $output{who}) | ForEach-Object {{ '"' + $_ + '"' }}
    $p536pad = Start-Process -FilePath (Get-Command python).Source -ArgumentList $p536 -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $output 'p536-pad-errors.log')
    $p536until = [DateTime]::UtcNow.AddSeconds(25)
    while (-not (Test-Path -LiteralPath (Join-Path $output 'p536-pad-ready'))) {{
        if ($p536pad.HasExited -or [DateTime]::UtcNow -gt $p536until) {{ throw 'padfeed.py did not become ready' }}
        Start-Sleep -Milliseconds 200
    }}
    $argsForLaunch = @('--no-gui', ('"' + $launchImage + '"'))
""")
        ps = display.replace(ps, start, """    $p536config = Join-Path $emu 'config/config.yml'
    $p536text = [IO.File]::ReadAllText($p536config).Replace('  Background input enabled: false', '  Background input enabled: true')
    if (-not $p536text.Contains('  Background input enabled: true')) { throw 'no background input setting' }
    [IO.File]::WriteAllText($p536config, $p536text, [Text.UTF8Encoding]::new($false))
""" + start)
    for old, new in emulator(options):
        ps = display.replace(ps, start, f"""    $p536config = Join-Path $emu 'config/config.yml'
    $p536text = [IO.File]::ReadAllText($p536config).Replace("{old}`n", "{new}`n")
    if (-not $p536text.Contains("{new}`n")) {{ throw 'the emulator setting is not there: {new}' }}
    [IO.File]::WriteAllText($p536config, $p536text, [Text.UTF8Encoding]::new($false))
""" + start)
    return ps, py


def put_back(path, before, kept):
    """The game writes the mods' settings when its Options window closes: into the run's folder with them, and the old file back."""
    if path.read_bytes() != before:
        kept.write_bytes(path.read_bytes())
        path.write_bytes(before)


def run(args):
    global TITLE
    TITLE = getattr(args, 'title', False)
    out = OUT / args.name
    assert re.fullmatch('[a-z0-9-]+', args.name) and not out.exists(), out
    link = solo.DIAG / (PREFIX + args.link)
    assert display.read(link / 'result.json')['eboot_sha256'] == solo.digest(link / 'EBOOT.BIN')
    mode = MODES[args.display]
    with slot(args.name), tempfile.TemporaryDirectory(prefix='omw-v536-') as folder:
        absent()
        root = Path(folder)
        hashes, changed = payload(args.mods, root / 'mods')
        if getattr(args, 'trace', False):   # says in the log which line of ps3buttons.lua switches the pointer
            script = root / 'mods' / MODS / 'inventory-redone/content/scripts/inventoryextenderredone/ps3buttons.lua'
            lines = script.read_text(encoding='utf-8').split('\n')
            for number, line in enumerate(lines, 1):
                if 'local pointing' in line:
                    lines[number - 1] = 'local pointing = false local function traced(v, at) if v ~= pointing then print("[P536] POINTING "..tostring(v).." line "..at) end return v end'
                else:
                    lines[number - 1] = re.sub(r'\bpointing = (.+?)(?=( end)?( +--.*)?$)', lambda m: f'pointing = traced({m[1]}, "{number}")', line)
            script.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
        if getattr(args, 'patch', None):    # a test copy of the scripts, changed by the file's patch(root)
            space = {}
            exec(compile(args.patch.read_text(encoding='utf-8'), str(args.patch), 'exec'), space)
            space['patch'](root / 'mods')
        if args.plan:
            plan = plans.PLANS[args.plan]()
            if plan.get('needs') == 'any' and not args.mask & 1:
                assert args.mask & 2, 'the step scripts need one of the two mods'
                probe.stock(root / 'mods' / MODS / 'watercraft/content', plan)
            elif plan.get('needs') in ('any', 'inventory'):
                assert args.mask & 1, 'the step scripts live in the inventory mod'
                probe.inventory(root / 'mods' / MODS / 'inventory-redone/content', plan)
            else:
                assert args.mask & 2, 'the step scripts live in the boat mod'
                probe.instrument(root / 'mods' / MODS / 'watercraft/content', plan)
            # The scripts as they run (the probe moves line numbers), for luaprof.py.
            kept = out / 'scripts'
            for name in NAMES:
                for path in (root / 'mods' / MODS / name / 'content').rglob('*.lua'):
                    target = kept / path.relative_to(root / 'mods' / MODS / name / 'content')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())
        if not args.stock_scripts:
            for name in SCRIPTS:
                target = root / 'overlay' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(shipped.source(SHIPPED + name).read_bytes())
        temp = root / 'display.ps1'
        two = args.pad and any('/' in step.get('seq', '') for step in plan['steps'])
        options = getattr(args, 'emulator', [])   # soak.py brings its own arguments and launcher
        changes = emulator(options)
        controller = getattr(args, 'controller', 'Gamepad')
        ps, py = launcher(temp, args.limit, ((4 if args.wand_pad else 3) if controller == 'MoveNav' else 2 if two else 1) if args.pad else False, **({'options': options} if options else {}))
        view = getattr(args, 'view', VIEW)
        if view != VIEW:
            py = display.replace(py, f'"-ViewDistance", "{VIEW}"', f'"-ViewDistance", "{view}"')
        if getattr(args, 'camera', False):   # the fake wand has no rotation sensors: only with the fake camera does its pointer follow the stick
            assert controller == 'MoveNav'
            py = display.replace(py, 'if gamepad else ["-GyroOnly"]', 'if gamepad else []')
        temp.write_text(ps, encoding='utf-8')
        out.mkdir(parents=True, exist_ok=True)
        command = [sys.executable, '-B', '-', 'trimmed-v2', out / 'route', '--link', link, '--controller', controller,
                   '--quality', args.quality, '--display', mode.display, '--settled-frame', '--resolution', getattr(args, 'resolution', 'Off'),
                   '--mod-dir', WORK / 'splitscreen/stage/USRDIR/userdata/openmw/splitscreen-mp',
                   '--single-traversal-stereo', '--retained-statics',
                   '--sky-overlay', solo.DIAG / 'claude-sky-2048-stage/stage',
                   '--overlay', WORK / 'claude/water/stage/USRDIR/ps3-lowmem', '--seconds', str(args.limit + 200)]
        if not args.stock_scripts:
            command += ['--overlay', root / 'overlay']
        for name in NAMES:
            command += ['--mod-dir', root / 'mods' / MODS / name]
        env = dict(os.environ)
        if getattr(args, 'sky', None):   # a run reaches its first step about 87 s after its launch
            while others():
                time.sleep(1)
            h, m, s = map(int, args.sky.split(':'))
            now = datetime.now()
            env['CLAUDE_CONSOLE_TIME_OFFSET'] = str((h * 3600 + m * 60 + s - now.hour * 3600 - now.minute * 60 - now.second) % 86400 - 87)
            command += ['--switch', 'use-ps3-clock-for-game-time']
        for item in (display.COMMON if args.display == 'packed720' else display.switches(mode)) + args.switch:
            command += ['--switch', item]
        start, before = time.time_ns(), entries()
        stored = solo.HDD / 'game/OMWP00010/USRDIR/config/openmw/player_storage.bin'
        with ExitStack() as stack:
            for bit, marker in FLAGS.items():
                if args.mask & bit:
                    with marker.open('xb') as f:
                        stack.callback(marker.unlink, missing_ok=True)
                        f.write(b'1')
            stack.callback(put_back, stored, stored.read_bytes(), out / 'stored-by-the-run.bin')
            if getattr(args, 'save', None):   # goes when the plan forgets it, else with the other things left behind
                given = solo.HDD / 'game/OMWP00010' / MODS / 'saves/kevy/P536_test.omwsave'
                assert not given.exists(), given
                given.write_bytes(args.save.read_bytes())
            if getattr(args, 'released', False) or getattr(args, 'taunts', False):
                for path, data in released(getattr(args, 'taunts', False)).items():
                    stack.callback(path.write_bytes, path.read_bytes())
                    path.write_bytes(data)
            if getattr(args, 'storage', None):   # the mods' settings another version left behind
                stored.write_bytes(args.storage.read_bytes())
            done = subprocess.run(command, input=py.encode(), cwd=solo.ROOT, env=env)
        # A stopped or crashed run says no end: shots.py and padfeed.py would go on waiting for it.
        log = solo.HDD.parent / 'log/TTY.log'
        if args.plan and log.is_file() and not re.search(rb'\[P536\] (DONE|FAIL)', log.read_bytes()):
            with log.open('ab') as f:
                f.write(b'\n[P536] FAIL the run ended without its own end line (written by go.py)\n')
        for name in sorted(entries() - before):   # a mod switched off in Mod Config, a second player's save: out of the game's folder
            target = out / 'left' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(solo.HDD / 'game/OMWP00010' / MODS / name, target)
            print('Left by the run, moved to its folder:', name, flush=True)
        if args.pad:   # what the PC's keyboard or a pad does must not reach the other runs
            config = solo.HDD.parent / 'config/config.yml'
            config.write_bytes(config.read_bytes().replace(b'  Background input enabled: true', b'  Background input enabled: false'))
        if changes:
            config = solo.HDD.parent / 'config/config.yml'
            text = config.read_bytes()
            for old, new in changes:   # the launcher usually has put its own copy of the file back already
                if text.count(old.encode() + b'\n') != 1:
                    assert text.count(new.encode() + b'\n') == 1, (old, new, 'put this setting back by hand')
                    text = text.replace(new.encode() + b'\n', old.encode() + b'\n')
                    config.write_bytes(text)
        absent()
        for channel in ('spu', 'sink', 'frame', 'sweep', 'ui', 'slowframes', 'luasync'):
            file = solo.HDD / 'tmp' / f'openmw-claude-{channel}.txt'
            if file.is_file() and file.stat().st_mtime_ns >= start:
                (out / file.name).write_bytes(file.read_bytes())
        for file in sorted((solo.HDD / 'tmp').glob('claude-map-*.rgba')):   # raw small maps of the mapshots links (claude/v537/map)
            if file.stat().st_mtime_ns >= start:
                (out / 'maps').mkdir(exist_ok=True)
                shutil.move(file, out / 'maps' / file.name)
        # The engine's own log, with the memory marks of a measuring build; the older part first.
        parts = [solo.HDD / 'tmp' / f'openmw-ps3-session{part}.log' for part in ('.part', '')]
        parts = [f for f in parts if f.is_file() and f.stat().st_mtime_ns >= start]
        (out / 'session.log').write_bytes(b''.join(f.read_bytes() for f in parts))
    record = dict(name=args.name, link=args.link, mods=args.mods, edited=changed, mask=args.mask, plan=args.plan,
                  display=args.display, quality=args.quality, switches=args.switch, sky=getattr(args, 'sky', None), released=getattr(args, 'released', False) or getattr(args, 'taunts', False), controller=controller, resolution=getattr(args, 'resolution', 'Off'), view=view, limit=args.limit, pad=args.pad, emulator=options,
                  eboot=display.read(link / 'result.json')['eboot_sha256'], stock_scripts=args.stock_scripts, exit=done.returncode,
                  seconds=round((time.time_ns() - start) / 1e9))
    route = out / 'route/result.json'
    if route.is_file():
        record['run'] = display.read(route)['run']
    (out / 'run.json').write_text(json.dumps(record, indent=1) + '\n')
    print(json.dumps({k: v for k, v in record.items() if k != 'edited'}), flush=True)
    if 'run' in record:
        if not (solo.ROOT / record['run'] / 'TTY.log').is_file():
            print('The run ended before the emulator began', flush=True)
            return done.returncode or 1
        import rides
        rides.show(args.name)
    return done.returncode


if __name__ == '__main__':
    assert __debug__
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('name')
    cli.add_argument('--link', required=True)
    cli.add_argument('--mask', type=int, default=7, choices=(0, 1, 2, 3, 6, 7))
    cli.add_argument('--plan', choices=sorted(plans.PLANS))
    cli.add_argument('--mods', choices=('535', '536', '537', '538', '539', '540'), default='536')
    cli.add_argument('--display', choices=sorted(MODES), default='720p')
    cli.add_argument('--quality', choices=display.QUALITIES, default='Quality')
    cli.add_argument('--switch', action='append', default=[])
    cli.add_argument('--resolution', choices=('Off', 'On'), default='Off', help='On: the adaptive picture size, as on the owner\'s console')
    cli.add_argument('--view', type=int, default=VIEW, help='view distance, 2048 to 6144; the owner has 5165, the default')
    cli.add_argument('--limit', type=int, default=420)
    cli.add_argument('--emulator', action='append', default=[], help='one of the emulator\'s own settings for this run only: "Shader Mode=Shader Recompiler"')
    cli.add_argument('--pad', action='store_true', help='padfeed.py plays player 1 (steps "pad"); not for timing runs')
    cli.add_argument('--storage', type=Path, help='start with this player_storage.bin (what --plan storing left in stored-by-the-run.bin)')
    cli.add_argument('--released', action='store_true', help='NPC Schedule and AURA as in the package instead of the emulator\'s older copies')
    cli.add_argument('--taunts', action='store_true', help='--released with AURA\'s taunts switched on')
    cli.add_argument('--sky', help='HH:MM:SS of the PS3 clock at the first step; night follows that clock then, as on the owner\'s console')
    cli.add_argument('--save', type=Path, help="a save of an earlier run for the plan's step 'load' (P536_test.omwsave)")
    cli.add_argument('--patch', type=Path, help='a Python file with patch(root) that changes the run\'s own copy of the mod scripts')
    cli.add_argument('--wand-pad', action='store_true', help='with --pad --controller MoveNav: the wand is listed as a pad of its own as well (padfeed.py movepad)')
    cli.add_argument('--camera', action='store_true', help='with --controller MoveNav: the emulator\'s fake camera, so that the wand\'s stick moves the pointer')
    cli.add_argument('--controller', choices=('Gamepad', 'MoveNav'), default='Gamepad', help='MoveNav: the emulator\'s fake wand and a Navigation controller, both played by --pad')
    cli.add_argument('--title', action='store_true', help='start at the title screen instead of loading the save; for live.py')
    cli.add_argument('--trace', action='store_true', help='say in the log what switches the inventory\'s pointer on and off')
    cli.add_argument('--stock-scripts', action='store_true', help="keep the emulator folder's own engine scripts")
    wanted = cli.parse_args()
    for attempt in range(12):
        asked = time.time()
        code = run(wanted)
        place = OUT / wanted.name
        result = place / 'route/result.json'
        began = result.is_file() and (solo.ROOT / display.read(result)['run'] / 'TTY.log').is_file()
        if not code or began or attempt == 11 or (solo.HDD.parent / 'log/TTY.log').stat().st_mtime > asked:
            raise SystemExit(code)
        # The emulator never began a log: another project's emulator started between our look and our start, or the launcher broke off
        # while it waited. Aside with it, wait again.
        (OUT / 'unstarted').mkdir(exist_ok=True)
        aside = OUT / 'unstarted' / f'{wanted.name}-{datetime.now():%H%M%S}'
        shutil.move(place, aside)
        print('Not started, another emulator was quicker; waiting again', aside.name, flush=True)
        time.sleep(5)
