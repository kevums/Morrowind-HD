#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
    echo "usage: $0 OPENMW_RUNTIME OSG_SOURCE OSG_GENERATED_INCLUDE OUTPUT_SO" >&2
    exit 2
fi

runtime="$(realpath "$1")"
osg_source="$(realpath "$2")"
osg_generated="$(realpath "$3")"
output="$(realpath -m "$4")"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
objects="$output.objects"

for required in \
    "$runtime/lib/libosg.so" \
    "$runtime/lib/libosgUtil.so" \
    "$runtime/lib/libOpenThreads.so" \
    "$osg_source/include/osg/Node" \
    "$osg_generated/osg/Config"; do
    if [[ ! -e "$required" ]]; then
        echo "missing required preload-build input: $required" >&2
        exit 1
    fi
done

mkdir -p "$(dirname "$output")" "$objects"
sources=(
    "$repo/platform/common/hash/Sha256.cpp"
    "$repo/platform/ps3/osg/OsgRenderLeafBridge.cpp"
    "$repo/platform/ps3/osg/OsgProgramPermutation.cpp"
    "$repo/platform/ps3/osg/OsgFiniteShaderSink.cpp"
    "$repo/platform/ps3/osg/OsgResourceLowering.cpp"
    "$repo/platform/ps3/osg/OsgNativeResourceSink.cpp"
    "$repo/platform/ps3/osg/OsgLiveCullCapture.cpp"
    "$repo/platform/ps3/osg/OpenMWLiveCullPreload.cpp"
)
common_flags=(
    -fPIC -pipe -O3 -DNDEBUG -std=c++20
    -Wall -Wextra -Wpedantic -Werror
    -I"$repo/platform/common/hash"
    -I"$repo/platform/ps3/osg"
    -I"$repo/platform/ps3/shader_pack"
    -isystem "$osg_generated"
    -isystem "$osg_source/include"
)

pids=()
object_files=()
for source in "${sources[@]}"; do
    object="$objects/$(basename "${source%.cpp}").o"
    object_files+=("$object")
    /usr/bin/c++ "${common_flags[@]}" -c "$source" -o "$object" &
    pids+=("$!")
    if [[ ${#pids[@]} -ge 4 ]]; then
        wait "${pids[0]}"
        pids=("${pids[@]:1}")
    fi
done
for pid in "${pids[@]}"; do
    wait "$pid"
done

/usr/bin/c++ -shared "${object_files[@]}" \
    -L"$runtime/lib" -losgUtil -losg -lOpenThreads -ldl -lGL \
    -o "$output"
sha256sum "$output"
