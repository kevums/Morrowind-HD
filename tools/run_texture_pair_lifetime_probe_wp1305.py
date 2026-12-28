#!/usr/bin/env python3
"""Link the texture-pair lifetime probe against the already checked host objects."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expect-bug", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    build = Path("/home/kevums/.cache/openmw-ps3/wp1301-host-tests")
    target = "osg_resource_lowering_test"
    dry = subprocess.check_output(["ninja", "-n", target], cwd=build, text=True)
    if "no work to do" not in dry:
        raise RuntimeError("Host objects require rebuilding; refusing to use stale objects: " + dry)
    commands = [shlex.split(line) for line in subprocess.check_output(
        ["ninja", "-t", "commands", target], cwd=build, text=True).splitlines()]
    compiles = [c for c in commands if c and c[-1].endswith("/test_osg_resource_lowering.cpp")]
    links = [c for c in commands if "-o" in c and c[c.index("-o") + 1] == "tests/renderer/osg_resource_lowering_test"]
    if len(compiles) != 1 or len(links) != 1:
        raise RuntimeError("Expected one configured compile and link command")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    compile = compiles[0][:]
    old_object = compile[compile.index("-o") + 1]
    obj = output / "probe.o"
    for flag, value in (("-o", str(obj)), ("-MF", str(output / "probe.d")), ("-MT", str(obj))):
        if flag in compile: compile[compile.index(flag) + 1] = value
    compile[-1] = str(root / "tests/renderer/texture_pair_lifetime_probe_wp1305.cpp")
    subprocess.run(compile, cwd=build, check=True)
    link = links[0][:]
    if link[:2] == [":", "&&"]: link = link[2:]
    if link[-2:] == ["&&", ":"]: link = link[:-2]
    if any(token in ("&&", ";", "||") for token in link):
        raise RuntimeError("Unexpected shell syntax in configured link")
    if link.count(old_object) != 1:
        raise RuntimeError("Configured test object not uniquely identified")
    link[link.index(old_object)] = str(obj)
    binary = output / "texture-pair-probe"
    link[link.index("-o") + 1] = str(binary)
    subprocess.run(link, cwd=build, check=True)
    run = subprocess.run([str(binary)] + (["--expect-bug"] if args.expect_bug else []),
                         cwd=build, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (output / "run.log").write_text(run.stdout)
    print(run.stdout, end="")
    run.check_returncode()
    result = json.loads(run.stdout.splitlines()[-1])
    result.update({"schema_version": 1, "work_package": "WP-1305-HOST-TEXTURE-LIFETIME-PROBE",
                   "expected_control_bug": args.expect_bug,
                   "source_sink_sha256": hashlib.sha256((root / "platform/ps3/osg/OsgNativeResourceSink.cpp").read_bytes()).hexdigest(),
                   "physical_ps3_evidence": False, "runtime_cause_confirmed": False})
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
