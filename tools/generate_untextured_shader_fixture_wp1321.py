#!/usr/bin/env python3
"""Generate actual host OSG shader objects from the verified missing-UV capture."""
import argparse
import json
from pathlib import Path

from inspect_particle_shaders_wp1318 import final_source, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    capture = json.loads(args.capture.read_bytes())
    stages = {'GL_VERTEX_SHADER': 'osg::Shader::VERTEX', 'GL_FRAGMENT_SHADER': 'osg::Shader::FRAGMENT'}
    shaders = capture['shaders']
    description, generated = [], []
    if not 0 < len(shaders) <= 8:
        raise ValueError('Unexpected shader count')
    for index, shader in enumerate(shaders):
        raw, defines = shader['raw_source'].encode(), shader['define_string'].encode()
        source = final_source(raw, defines)
        if shader['index'] != index or shader['stage'] not in stages or sha(raw) != shader['source_sha256'] \
                or sha(defines) != shader['define_sha256'] or sha(source) != shader['final_source_sha256']:
            raise ValueError('Captured source identity mismatch')
        if b')WP1321"' in source:
            raise ValueError('Raw literal delimiter collision')
        description.append({'sha256': sha(source), 'stage': shader['stage']})
        generated.append('{ ' + stages[shader['stage']] + ', R"WP1321(' + source.decode() + ')WP1321" },')
    expected = capture['host_reconstructed_program_sha256']
    if sha(json.dumps(description, separators=(',', ':')).encode()) != expected:
        raise ValueError('Program identity mismatch')
    lines = ['#pragma once', '#include <array>', '#include <osg/Shader>', 'namespace WP1321 {',
             'struct Source { osg::Shader::Type type; const char* text; };',
             'inline constexpr const char* ExpectedSha = "' + expected + '";',
             'inline const std::array<Source, ' + str(len(shaders)) + '> Shaders {{',
             *generated, '}};', '}']
    args.output.write_bytes(('\n'.join(lines) + '\n').encode())


if __name__ == '__main__':
    main()
