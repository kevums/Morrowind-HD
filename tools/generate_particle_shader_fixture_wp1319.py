#!/usr/bin/env python3
"""Generate host OSG fixtures from the fully verified WP1318 live sources."""
import argparse
import json
from pathlib import Path

from inspect_particle_shaders_wp1318 import EXPECTED, final_source, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.capture.read_text(encoding='utf-8'))
    if data.get('capture_integrity_passed') is not True:
        raise ValueError('Expected verified live source captures')
    stages = {'GL_VERTEX_SHADER': 'osg::Shader::VERTEX', 'GL_FRAGMENT_SHADER': 'osg::Shader::FRAGMENT'}
    lines = ['#pragma once', '#include <array>', '#include <osg/Shader>',
             'namespace WP1319 {', 'struct Source { osg::Shader::Type type; const char* text; };',
             'struct Program { const char* name; const char* sha; std::array<Source, 4> shaders; };',
             'inline const std::array<Program, 2> Programs {{']
    for kind in ('fire', 'smoke'):
        program = data['captures'][kind]
        shaders = program['shaders']
        if len(shaders) != 4 or program['program_sha256'] != EXPECTED[kind][0]:
            raise ValueError('Unexpected captured program')
        description, generated = [], []
        for index, s in enumerate(shaders):
            raw, defines = s['raw_source'].encode(), s['define_string'].encode()
            if s['index'] != index or s['stage'] not in stages or defines \
                    or sha(raw) != s['source_sha256'] or sha(defines) != s['define_sha256'] \
                    or sha(final_source(raw, defines)) != s['final_source_sha256']:
                raise ValueError('Captured source or effective define identity changed')
            if ')WP1319"' in s['raw_source']:
                raise ValueError('Raw literal delimiter collision')
            description.append({'sha256': s['final_source_sha256'], 'stage': s['stage']})
            generated.append('{ ' + stages[s['stage']] + ', R"WP1319(' + s['raw_source'] + ')WP1319" },')
        if sha(json.dumps(description, separators=(',', ':')).encode()) != EXPECTED[kind][0]:
            raise ValueError('Full attached source set no longer reproduces the program identity')
        lines.append('{ "' + kind + '", "' + EXPECTED[kind][0] + '", {{')
        lines.extend(generated)
        lines.append('}} },')
    lines.extend(['}};', '}'])
    if args.output.exists():
        parser.error('Fixture output must be new')
    args.output.write_bytes(('\n'.join(lines) + '\n').encode())
    print('WP1319_PARTICLE_FIXTURE_GENERATED programs=2 shaders=8')


if __name__ == '__main__':
    main()
