"""Assemble a pinned traversal-r6 release with the owner's complete GOTY data.

Prepare/export/finish with Windows Python; pack with the pinned WSL toolchain.
No engine rebuild or emulator launch. Only the owned temporary stages are removed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tarfile

from audit_hardware_package_wp1362 import sfo_strings
from optimize_ps3_pkg import optimize_source
from ps3_content_tool import build_audit
from verify_ps3_raw_pkg import inspect_raw_package, load_host_pkg

ROOT = Path(__file__).resolve().parents[1]
LABEL = 'wp1444-v2.71-traversal-r6-ui'
UPDATE = ROOT / 'artifacts/updates' / LABEL
NATIVE = ROOT / 'artifacts/diagnostics/wp1444-traversal-r6-ui-nativepack-v1'
OUT = ROOT / 'artifacts/baseline' / LABEL
STAGE = OUT / '.stage'
LINUX_STAGE = Path('/home/kevums/.cache/openmw-ps3/wp1444-standalone-r6-ui-stage-v1')
OWNER = ROOT.parent / 'Morrowind'
HOST = Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
CONTENT_ID = 'UP0001-OMWP00010_00-0000000000000000'
PREFIX = 'USRDIR/userdata/openmw/owned-goty-v1/'
PACKAGE_SHA = 'f6b6abf507df8dfc5f3e5c40ee8ad8c5161aed719a5e3df8113b9f689b3d7e9f'
EBOOT_SHA = '4d4ef895272826dadb6365fb017c9d542dcf182a544acea721ed03eb002f2da0'
IDENTITY_SHA = 'd3c9d5fae31587ed86d57b92e7c335ef760f5063e16606131f561e77208cc9ca'
RELEASE = 'r6-ui'
UPDATE_RECEIPT = ROOT / 'reports/input/wp1444-traversal-r6-ui-package.json'


def select_release(release):
    global RELEASE, LABEL, UPDATE, NATIVE, OUT, STAGE, LINUX_STAGE
    global PACKAGE_SHA, EBOOT_SHA, IDENTITY_SHA, UPDATE_RECEIPT
    RELEASE = release
    if release == 'r6-ui':
        return
    assert release == 'r6'
    LABEL = 'wp1444-v2.71-traversal-r6'
    UPDATE = ROOT / 'artifacts/updates' / LABEL
    NATIVE = ROOT / 'artifacts/diagnostics/wp1444-traversal-nativepack-v19'
    OUT = ROOT / 'artifacts/baseline' / LABEL
    STAGE = OUT / '.stage'
    LINUX_STAGE = Path('/home/kevums/.cache/openmw-ps3/wp1444-standalone-r6-stage-v1')
    PACKAGE_SHA = '641e2feb731cdbce272d36ba85e9e0bc25c07a030e87bce5240d25fbd9571a5b'
    EBOOT_SHA = '59f4e81e6c7506b746c0fff49f7d07b5637917166323e390fa76e6ae6bbf568d'
    IDENTITY_SHA = 'fc288435f4ef0b338668c82b469535c40c800b75594cb782543c7a8db4904011'
    UPDATE_RECEIPT = ROOT / 'reports/input/wp1444-hardware-package-v6.json'


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def input_name(path):
    return Path(path).relative_to(ROOT.parent).as_posix()


def input_path(record):
    path = Path(record['source'])
    assert not path.is_absolute() and '..' not in path.parts
    return ROOT.parent / path


def update_rows():
    receipt = json.loads(UPDATE_RECEIPT.read_text())
    assert receipt['passed']
    if 'label' in receipt:
        assert receipt['label'] == LABEL
    assert receipt['final_package_sha256'] == PACKAGE_SHA
    assert digest(UPDATE / f'openmw-ps3-{LABEL}-update.gnpdrm.pkg') == PACKAGE_SHA
    assert digest(NATIVE / 'candidate-identity.json') == IDENTITY_SHA
    assert receipt['native_identity_sha256'] == IDENTITY_SHA
    assert receipt['eboot_sha256'] == digest(NATIVE / 'EBOOT.BIN') == EBOOT_SHA
    assert digest(UPDATE / 'PAYLOAD-SHA256SUMS') == receipt['payload_manifest_sha256']
    rows = {}
    for line in (UPDATE / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
        checksum, name = line.split('  ./', 1)
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts and name not in rows
        source = UPDATE / 'stage' / relative
        assert not source.is_symlink() and digest(source) == checksum
        rows[name] = dict(bytes=source.stat().st_size, sha256=checksum, source=input_name(source))
    assert len(rows) == 401
    assert {p.relative_to(UPDATE/'stage').as_posix() for p in (UPDATE/'stage').rglob('*') if p.is_file()} == set(rows)
    return rows


def validate_layout(rows):
    assert len(rows) == len({name.casefold() for name in rows})
    sfo = sfo_strings((STAGE / 'PARAM.SFO').read_bytes())
    assert sfo['APP_VER'] == sfo['VERSION'] == '02.71'
    assert sfo['TITLE_ID'] == 'OMWP00010' and sfo['CATEGORY'] == 'HG'
    assert digest(STAGE / 'USRDIR/EBOOT.BIN') == EBOOT_SHA
    config = (STAGE / 'USRDIR/openmw/openmw.cfg').read_text()
    assert re.findall(r'^content=(.+)$', config, re.M) == ['Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']
    assert re.findall(r'^fallback-archive=(.+)$', config, re.M) == ['Morrowind.bsa', 'Tribunal.bsa', 'Bloodmoon.bsa']
    assert re.search(r'^skip-menu=false$', config, re.M)
    assert not re.search(r'^(load-savegame|start|script-run)=|^new-game=true', config, re.M)
    install_root = '/dev_hdd0/game/OMWP00010/'
    for data in re.findall(r'^data="([^"]+)"$', config, re.M):
        assert data.startswith(install_root), data
        assert (STAGE / data[len(install_root):]).is_dir(), data
    for name in rows:
        parts = Path(name).parts
        assert 'saves' not in parts and 'savedata' not in parts
        assert Path(name).suffix.lower() not in {'.omwsave', '.ess'}
        assert Path(name).name not in {'INPUTCFG', 'force-2d.enabled'}
        assert not re.search(r'\.w\d+of$', name)
    managed_config = STAGE/'USRDIR/config/openmw/openmw.cfg'
    assert not managed_config.read_text().strip(), 'Keep the accepted empty managed config, not the obsolete content supplement'
    assert {n for n in rows if n.startswith('USRDIR/config/')} == {
        'USRDIR/config/openmw/openmw.cfg', 'USRDIR/config/openmw/settings.cfg'}
    for required in ('Morrowind.esm','Tribunal.esm','Bloodmoon.esm','Morrowind.bsa','Tribunal.bsa','Bloodmoon.bsa'):
        assert PREFIX + 'content/' + required in rows
    assert PREFIX + 'media/Video/mw_intro.bik' in rows
    assert sum(name.startswith(PREFIX+'content/Video/') and name.endswith('.bik') for name in rows) == 10
    assert sum(name.startswith(PREFIX+'media/Video/') and name.endswith('.bik') for name in rows) == 7


def prepare(resume=False):
    if resume:
        assert OUT.is_dir() and STAGE.is_dir() and not (OUT/'STAGE-IDENTITY.json').exists()
    else:
        assert not OUT.exists(), 'Refusing to overwrite an existing baseline'
    assert OUT.parent.resolve(strict=True) == (ROOT/'artifacts/baseline').resolve(strict=True)
    original = update_rows()
    print('Auditing the complete owner GOTY source against its pinned content lock', flush=True)
    audit, scans, _ = build_audit(ROOT/'config/content-profile-goty-hardware-v1.json', ['goty='+str(OWNER)])
    pinned = json.loads((ROOT/'artifacts/owned-content/wp620-owned-goty-hardware-supplement/goty-content-lock.json').read_text())
    assert audit['release_ready'] and len(audit['components']) == 1
    for key in ('files','bytes','tree_sha256','required_goty_files'):
        assert audit['components'][0][key] == pinned['components'][0][key], key
    assert audit['components'][0]['files'] == 7212
    rows = dict(original)
    for record in scans['goty'].records:
        name = PREFIX + 'content/' + record.relative_path
        assert name not in rows
        rows[name] = dict(bytes=record.bytes, sha256=record.sha256, source=input_name(record.source_path))
    movies = sorted((OWNER/'Video').iterdir())
    assert len(movies) == 7 and all(p.is_file() and p.suffix == '.bik' and not p.is_symlink() for p in movies)
    for movie in movies:
        name = PREFIX + 'media/Video/' + movie.name
        record = dict(bytes=movie.stat().st_size, sha256=digest(movie), source=input_name(movie))
        if name in rows:
            assert rows[name]['sha256'] == record['sha256'], 'Owner intro differs from the accepted runtime'
        else:
            rows[name] = record
    assert len(rows) == 7619
    if resume:
        assert json.loads((OUT/'OWNER-CONTENT-AUDIT.json').read_text()) == audit
    else:
        OUT.mkdir()
        write_json(OUT/'OWNER-CONTENT-AUDIT.json', audit)
    for index, (name, record) in enumerate(sorted(rows.items()), 1):
        destination = STAGE / name
        if resume:
            assert destination.is_file() and not destination.is_symlink(), name
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(input_path(record), destination)
        assert destination.stat().st_size == record['bytes'] and digest(destination) == record['sha256'], name
        if index % 1000 == 0:
            print(f'Staged and verified {index}/{len(rows)} files', flush=True)
    validate_layout(rows)
    assert {p.relative_to(STAGE).as_posix() for p in STAGE.rglob('*') if p.is_file()} == set(rows)
    directories = sum(p.is_dir() for p in STAGE.rglob('*'))
    manifest = ''.join(r['sha256']+'  ./'+n+'\n' for n,r in sorted(rows.items()))
    (OUT/'PAYLOAD-SHA256SUMS').write_text(manifest)
    write_json(OUT/'STAGE-IDENTITY.json', dict(label=LABEL, files=rows, directories=directories,
        original_update_sha256=PACKAGE_SHA, original_update_files=401, owner_content_files=7212,
        additional_base_videos=6, eboot_sha256=EBOOT_SHA, native_identity_sha256=IDENTITY_SHA,
        payload_bytes=sum(r['bytes'] for r in rows.values()), manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS')))
    print(f'Standalone stage ready: {len(rows)} files, {directories} directories', flush=True)


def export_linux():
    assert os.name == 'nt'
    identity = json.loads((OUT/'STAGE-IDENTITY.json').read_text())
    assert digest(OUT/'PAYLOAD-SHA256SUMS') == identity['manifest_sha256']
    subprocess.run(['wsl','-d','Ubuntu-24.04','--','mkdir',LINUX_STAGE.as_posix()],check=True)
    command = ['wsl','-d','Ubuntu-24.04','--','tar','--no-same-owner','-xf','-','-C',LINUX_STAGE.as_posix()]
    process = subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        with tarfile.open(fileobj=process.stdin,mode='w|',format=tarfile.PAX_FORMAT) as archive:
            for index,(name,row) in enumerate(identity['files'].items(),1):
                source = STAGE/name
                assert not source.is_symlink() and source.stat().st_size == row['bytes']
                archive.add(source,arcname=name,recursive=False)
                if index % 2000 == 0: print(f'Transferred {index} files to local packing stage',flush=True)
    finally:
        process.stdin.close()
    assert process.wait() == 0
    print('Local Linux packing stage transferred; package phase verifies all hashes',flush=True)


def package():
    assert os.name != 'nt' and STAGE == LINUX_STAGE
    identity = json.loads((OUT/'STAGE-IDENTITY.json').read_text())
    rows = identity['files']
    assert digest(OUT/'PAYLOAD-SHA256SUMS') == identity['manifest_sha256']
    assert identity['original_update_sha256'] == PACKAGE_SHA and identity['eboot_sha256'] == EBOOT_SHA
    original = update_rows()
    for name, record in rows.items():
        assert digest(STAGE/name) == record['sha256'] and (STAGE/name).stat().st_size == record['bytes'], name
        if name in original:
            assert record == original[name]
    assert {p.relative_to(STAGE).as_posix() for p in STAGE.rglob('*') if p.is_file()} == set(rows)
    validate_layout(rows)
    raw = OUT / f'openmw-ps3-{LABEL}-baseline.raw.pkg'
    final = OUT / f'openmw-ps3-{LABEL}-baseline.gnpdrm.pkg'
    assert not raw.exists() and not final.exists()
    optimized = OUT / 'pkg-bytearray.py'
    optimized.write_text(optimize_source((HOST/'pkg.py').read_text()))
    environment = dict(os.environ, PYTHONPATH=str(HOST))
    print('Building the complete standalone PKG', flush=True)
    subprocess.run([sys.executable,str(optimized),'--contentid',CONTENT_ID,str(STAGE)+'/',str(raw)],env=environment,check=True)
    print('Checking every decrypted packaged file against its full source hash', flush=True)
    verified, inventory = inspect_raw_package(raw,load_host_pkg(HOST),expected_content_id=CONTENT_ID,
        expected_items=len(rows)+identity['directories'], expected_files=len(rows),
        expected_directories=identity['directories'],expected_paths=['/'+n for n in rows],
        forbidden_paths=['/USRDIR/openmw/force-2d.enabled','/USRDIR/userdata/openmw/openmw.cfg'],
        expected_file_prefixes=[('/'+n,r['bytes'],r['sha256']) for n,r in rows.items()])
    assert {name for kind,size,name in inventory if kind=='file'} == {'/'+n for n in rows}
    for kind,size,name in inventory:
        if kind != 'file': continue
        expected = rows[name.lstrip('/')]['bytes']
        if name == '/USRDIR/EBOOT.BIN': expected = ((expected-0x30+63)&~63)+0x30
        assert size == expected, name
    write_json(OUT/'PACKAGE-VERIFICATION.json', verified)
    (OUT/'PACKAGE-CONTENTS.txt').write_text(''.join(f'{kind}\t{size}\t{name}\n' for kind,size,name in inventory))
    raw_sha = digest(raw)
    subprocess.run([str(SDK/'bin/package_finalize'),str(raw)],check=True)
    with raw.open('rb') as stream: header = stream.read(128)
    assert struct.unpack_from('>II',header) == (0x7f504b47,0x80000001)
    assert header[48:96].rstrip(b'\0').decode() == CONTENT_ID
    assert struct.unpack_from('>Q',header,24)[0] == raw.stat().st_size
    final_sha = digest(raw)
    assert final_sha != raw_sha
    raw.rename(final)
    write_json(OUT/'ASSEMBLY.json',dict(passed=True,final_package=final.relative_to(ROOT).as_posix(),
        final_package_sha256=final_sha,raw_package_sha256=raw_sha,raw_payloads_verified=len(rows),
        verification_sha256=digest(OUT/'PACKAGE-VERIFICATION.json'),
        stage_identity_sha256=digest(OUT/'STAGE-IDENTITY.json')))
    print('Assembly and full payload verification passed; run the native finish phase',flush=True)


def cleanup_linux():
    assert os.name != 'nt'
    assembly = json.loads((OUT/'ASSEMBLY.json').read_text())
    assert assembly['passed'] and digest(ROOT/assembly['final_package']) == assembly['final_package_sha256']
    assert LINUX_STAGE.resolve(strict=True).parent == Path('/home/kevums/.cache/openmw-ps3').resolve(strict=True)
    assert not LINUX_STAGE.is_symlink()
    identity = json.loads((OUT/'STAGE-IDENTITY.json').read_text())
    paths = list(LINUX_STAGE.rglob('*'))
    assert all(not p.is_symlink() and LINUX_STAGE in p.resolve().parents for p in paths)
    assert {p.relative_to(LINUX_STAGE).as_posix() for p in paths if p.is_file()} == set(identity['files'])
    for p in paths:
        if p.is_file():
            assert digest(p) == identity['files'][p.relative_to(LINUX_STAGE).as_posix()]['sha256']
    shutil.rmtree(LINUX_STAGE)
    print('Verified local Linux packing stage removed',flush=True)


def finish():
    assert os.name == 'nt'
    assembly = json.loads((OUT/'ASSEMBLY.json').read_text())
    assert assembly['passed']
    assert digest(OUT/'PACKAGE-VERIFICATION.json') == assembly['verification_sha256']
    assert digest(OUT/'STAGE-IDENTITY.json') == assembly['stage_identity_sha256']
    identity = json.loads((OUT/'STAGE-IDENTITY.json').read_text())
    rows = identity['files']
    final = ROOT/assembly['final_package']
    final_sha = digest(final)
    assert final_sha == assembly['final_package_sha256']
    raw_sha = assembly['raw_package_sha256']
    with final.open('rb') as stream: header = stream.read(128)
    assert struct.unpack_from('>II',header) == (0x7f504b47,0x80000001)
    assert header[48:96].rstrip(b'\0').decode() == CONTENT_ID
    assert struct.unpack_from('>Q',header,24)[0] == final.stat().st_size
    print('Rechecking original update and owner inputs before removing the temporary stage', flush=True)
    for record in rows.values():
        assert digest(input_path(record)) == record['sha256'], record['source']
    original = update_rows()
    assert all(rows[name] == row for name,row in original.items())
    if RELEASE == 'r6-ui':
        for name in ('RECOVERY-2D.txt','force-2d.enabled'):
            shutil.copyfile(UPDATE/name,OUT/name)
        video_notes = '''The UI variant includes bounded mode setup and manual recovery. The owner
reported boot-to-black on PS3; this variant is no longer the accepted baseline.
See RECOVERY-2D.txt for its manual recovery mechanism.
The optional force-2d.enabled file is supplied beside the package, not installed.'''
    else:
        video_notes = '''This restores the original accepted r6 executable and settings layout.
The later r6-ui executable/menu/recovery merge is excluded; the earlier WP1441
UI and loading screens already present in original r6 are retained unchanged.
Original r6 does not support the force-2d.enabled recovery marker.
Saved display preferences are retained; this package does not reset them.'''
    notes = f'''WP1444 v2.71 traversal-{RELEASE} - complete standalone baseline

Install {final.name} through the PS3 Package Manager.
No previous OpenMW base, content supplement or update package is required.
Title ID OMWP00010 / version 02.71. Install over an existing copy to retain saves.
This package includes no gameplay saves or saved controller/display profiles.
It installs the same managed settings defaults as the original {RELEASE} update.

Includes the exact traversal-{RELEASE} executable and all 401 runtime/UI files,
Morrowind + Tribunal + Bloodmoon masters/archives, complete original loose
audio/fonts/content, and all 17 original base/expansion videos. The existing
low-memory resource overrides and 11 HDLoading images are preserved.
This is a private package assembled from the owner's local game files.

Start with 720p 2D. Frame-packed 3D was reported to prevent boot on original r6.
{video_notes}

No executable rebuild or RPCS3/hardware test was performed for this packaging.
All {len(rows)} packaged payloads were checked against their full source hashes.
No claim of completed stereo, target FPS, advanced water or the full port.

SHA256: {final_sha}
'''
    (OUT/'INSTALL.txt').write_text(notes)
    report = dict(passed=True,label=LABEL,kind='standalone-baseline',title_id='OMWP00010',version='02.71',
        final_package=final.relative_to(ROOT).as_posix(),final_package_sha256=final_sha,
        final_package_bytes=final.stat().st_size,raw_package_sha256=raw_sha,
        eboot_sha256=EBOOT_SHA,native_identity_sha256=IDENTITY_SHA,
        update_package_sha256=PACKAGE_SHA,update_payloads_preserved=401,raw_payloads_verified=len(rows),
        directories=identity['directories'],owner_content_files=7212,base_videos=7,expansion_videos=10,
        prior_installation_required=False,saves_included=False,saved_input_profiles_included=False,
        managed_settings_defaults_included=True,
        source_inputs_unchanged=True,executable_rebuilt=False,rpcs3_run=False,hardware_tested=False,
        finalized_header_verified=True,temporary_stage_removed=False)
    # Validate the complete deletion set within this new baseline before unlinking.
    assert OUT.resolve().parent == (ROOT/'artifacts/baseline').resolve(strict=True)
    assert STAGE.resolve(strict=True).parent == OUT.resolve(strict=True) and not STAGE.is_symlink()
    paths = list(STAGE.rglob('*'))
    assert all(not p.is_symlink() and STAGE.resolve() in p.resolve().parents for p in paths)
    assert {p.relative_to(STAGE).as_posix() for p in paths if p.is_file()} == set(rows)
    linux_script = '/mnt/' + str(Path(__file__).resolve()).replace('\\','/')[0].lower() + str(Path(__file__).resolve()).replace('\\','/')[2:]
    subprocess.run(['wsl','-d','Ubuntu-24.04','--','python3',linux_script,'cleanup-linux','--release',RELEASE],check=True)
    for path in paths:
        if path.is_file(): path.unlink()
    for path in sorted((p for p in paths if p.is_dir()),key=lambda p:len(p.parts),reverse=True): path.rmdir()
    STAGE.rmdir()
    report['temporary_stage_removed'] = True
    report['temporary_linux_stage_removed'] = True
    write_json(OUT/'BASELINE.json',report)
    write_json(ROOT/f'reports/input/wp1444-traversal-{RELEASE}-standalone-baseline.json',report)
    retained = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != 'SHA256SUMS')
    (OUT/'SHA256SUMS').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in retained))
    print(json.dumps(report,indent=2),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','export-linux','package','finish','cleanup-linux'])
    parser.add_argument('--release',choices=['r6','r6-ui'],required=True)
    parser.add_argument('--resume-stage',action='store_true')
    args = parser.parse_args()
    select_release(args.release)
    assert not args.resume_stage or args.phase == 'prepare'
    if args.phase == 'prepare': prepare(args.resume_stage)
    elif args.phase == 'export-linux': export_linux()
    elif args.phase == 'package':
        STAGE = LINUX_STAGE
        package()
    elif args.phase == 'cleanup-linux': cleanup_linux()
    else: finish()
