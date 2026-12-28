#!/usr/bin/env python3
"""Check the real bridge with its configured PPU compiler, without writing an object."""
import argparse
import shlex
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--build", type=Path, required=True)
parser.add_argument("--unit", choices=("OsgNativeWorldBridge", "OsgRenderLeafBridge", "OsgNativeResourceSink", "RsxNativeWorldBackend"), default="OsgNativeWorldBridge")
args = parser.parse_args()
folder = "rsx" if args.unit == "RsxNativeWorldBackend" else "osg"
target = (f"platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_runtime.dir/{args.unit}.cpp.obj" if folder == "rsx"
          else f"components/CMakeFiles/components.dir/home/kevums/.cache/openmw-ps3/repo-link/platform/ps3/osg/{args.unit}.cpp.obj")
commands = subprocess.check_output(["ninja", "-t", "commands", target], cwd=args.build, text=True)
parsed = [shlex.split(line) for line in commands.splitlines()]
matches = [command for command in parsed
           if command and command[-1].endswith(f"/platform/ps3/{folder}/{args.unit}.cpp")]
if len(matches) != 1:
    raise RuntimeError("Expected exactly one configured bridge compile command")
command = matches[0]
if not command[0].endswith("/ppu-g++"):
    raise RuntimeError("Expected the configured PPU compiler")
syntax = []
index = 0
while index < len(command):
    arg = command[index]
    if arg in ("-o", "-MF", "-MT", "-MQ"):
        index += 2
        continue
    if arg not in ("-MD", "-MMD", "-c"):
        syntax.append(arg)
    index += 1
syntax.append("-fsyntax-only")
subprocess.run(syntax, cwd=args.build, check=True)
print(f"WP1299_PPU_BRIDGE_SYNTAX unit={args.unit} passed=1 object_written=0")
