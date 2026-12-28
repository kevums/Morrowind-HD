#!/usr/bin/env python3
"""Snapshot the actual SDL driver and defer focus requests until the event pump."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SDL = Path('/home/kevums/.cache/openmw-ps3/sdl2-psl1ght-wp1054-source-v2')
REL = Path('src/video/psl1ght/SDL_PSL1GHTevents.c')
SOURCE_SHA = 'f2a690958206b7a7835635ae47f0f7a19616b2c9f00567744627a5efca2b7e01'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def candidate(text):
    text = replace_once(text, '    SDL_bool unloadRequested;\n',
        '    SDL_bool unloadRequested;\n    SDL_bool abortRequested;\n')
    text = replace_once(text, 'static PSL1GHT_OskState oskState;\n', '''static PSL1GHT_OskState oskState;

/* Focus can change repeatedly while a modal is being constructed. Reconcile
   its final request once per event pump, before opening the asynchronous OSK. */
typedef enum PSL1GHT_OskRequest
{
    PSL1GHT_OSK_REQUEST_NONE,
    PSL1GHT_OSK_REQUEST_OPEN,
    PSL1GHT_OSK_REQUEST_CLOSE
} PSL1GHT_OskRequest;

static PSL1GHT_OskRequest oskRequest;
''')
    text = replace_once(text, '    oskState.commit = commit;\n',
        '''    oskState.commit = commit && !oskState.abortRequested &&
        oskRequest != PSL1GHT_OSK_REQUEST_CLOSE;
''')
    text = replace_once(text, '    if (oskState.commit && oskState.output.res == OSK_OK &&\n',
        '    if (oskState.commit && oskRequest != PSL1GHT_OSK_REQUEST_CLOSE &&\n'
        '        oskState.output.res == OSK_OK &&\n')
    text = replace_once(text, 'int\nPSL1GHT_BeginOsk(_THIS)\n',
        'static int\nPSL1GHT_LoadOsk(_THIS)\n')
    old = '''void
PSL1GHT_EndOsk(_THIS)
{
    (void)_this;
    if (oskState.active && !oskState.unloadRequested) {
        oskState.commit = SDL_FALSE;
        (void)oskAbort();
    }
}
'''
    new = '''int
PSL1GHT_BeginOsk(_THIS)
{
    (void)_this;
    oskRequest = PSL1GHT_OSK_REQUEST_OPEN;
    return 0;
}

void
PSL1GHT_EndOsk(_THIS)
{
    (void)_this;
    oskRequest = PSL1GHT_OSK_REQUEST_CLOSE;
}

static void
PSL1GHT_ReconcileOsk(_THIS)
{
    if (oskRequest == PSL1GHT_OSK_REQUEST_CLOSE) {
        oskRequest = PSL1GHT_OSK_REQUEST_NONE;
        oskState.commit = SDL_FALSE;
        if (oskState.active && !oskState.unloadRequested && !oskState.abortRequested) {
            const s32 result = oskAbort();
            oskState.commit = SDL_FALSE;
            if (result == 0) {
                oskState.abortRequested = SDL_TRUE;
            } else {
                deprintf(1, "WP1356_OSK_ABORT_FAILED rc=%08x\\n",
                    (unsigned int)result);
            }
        }
    } else if (oskRequest == PSL1GHT_OSK_REQUEST_OPEN) {
        if (oskState.active) {
            /* A previous close may already be in flight. Retain the new
               request until UNLOADED releases the previous OSK/container. */
            if (!oskState.abortRequested && !oskState.unloadRequested) {
                oskRequest = PSL1GHT_OSK_REQUEST_NONE;
            }
        } else {
            oskRequest = PSL1GHT_OSK_REQUEST_NONE;
            if (PSL1GHT_LoadOsk(_this) < 0) {
                deprintf(1, "WP610_OSK_OPEN_FAILED %s\\n", SDL_GetError());
            }
        }
    }
}
'''
    text = replace_once(text, old, new)
    text = replace_once(text, '    PSL1GHT_PumpMouse(_this);\n',
        '    PSL1GHT_PumpMouse(_this);\n    PSL1GHT_ReconcileOsk(_this);\n')
    text = replace_once(text, '    int result;\n    SDL_zero(oskState);\n',
        '    int result;\n    SDL_zero(oskState);\n    oskRequest = PSL1GHT_OSK_REQUEST_NONE;\n')
    text = replace_once(text, '    PSL1GHT_EndOsk(_this);\n    sysUtilCheckCallback();\n',
        '    PSL1GHT_EndOsk(_this);\n    PSL1GHT_ReconcileOsk(_this);\n    sysUtilCheckCallback();\n')
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    if out.exists(): parser.error('Output must be new')
    source = (SDL / REL).read_bytes()
    assert sha(source) == SOURCE_SHA, 'Authoritative SDL events driver changed'
    after = candidate(source.decode()).encode()
    patch = ROOT / 'overlays/sdl2-psl1ght-2.31.0/wp1356-defer-osk-focus-requests.patch'
    patch_bytes = ''.join(difflib.unified_diff(source.decode().splitlines(True),
        after.decode().splitlines(True), fromfile='a/' + str(REL), tofile='b/' + str(REL))).encode()
    if patch.exists():
        assert patch.read_bytes() == patch_bytes
    else:
        patch.write_bytes(patch_bytes)
    for name, data in [('before', source), ('candidate', after)]:
        path = out / name / REL
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
    manifest = dict(work_package='WP-1356', original_source=str(SDL / REL),
        source_sha256=sha(source), candidate_source=str(out / 'candidate' / REL),
        candidate_sha256=sha(after), patch=str(patch), patch_sha256=sha(patch_bytes),
        authoritative_source_unchanged=(SDL / REL).read_bytes() == source,
        game_linked=False, ordinary_chargen_accepted=False)
    (out / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__': main()
