find_package(Python3 REQUIRED COMPONENTS Interpreter)

set(_spu_cc "${PS3DEV_ROOT}/spu/bin/spu-gcc")
if(NOT EXISTS "${_spu_cc}")
    message(FATAL_ERROR "Missing pinned PSL1GHT SPU compiler: ${_spu_cc}")
endif()
set(_spu_lz4_worker_elf
    "${CMAKE_CURRENT_BINARY_DIR}/openmw_ps3_spu_lz4_worker.elf")
set(_spu_lz4_worker_assembly "${_spu_lz4_worker_elf}.S")
add_custom_command(
    OUTPUT "${_spu_lz4_worker_elf}"
    COMMAND "${_spu_cc}"
        -std=gnu11 -O3 -Wall -Wextra -Werror
        "-I${PSL1GHT_ROOT}/spu/include"
        "${CMAKE_CURRENT_SOURCE_DIR}/../spu/SpuLz4Worker.c"
        "-L${PSL1GHT_ROOT}/spu/lib" -lsputhread
        "-Wl,-Map,${CMAKE_CURRENT_BINARY_DIR}/openmw_ps3_spu_lz4_worker.map"
        -o "${_spu_lz4_worker_elf}"
    DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/../spu/SpuLz4Worker.c"
        "${CMAKE_CURRENT_SOURCE_DIR}/../spu/SpuLz4Block.h"
        "${CMAKE_CURRENT_SOURCE_DIR}/../spu/SpuLz4Shared.h"
    VERBATIM)
add_custom_command(
    OUTPUT "${_spu_lz4_worker_assembly}"
    COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
        "${_spu_lz4_worker_elf}" "${_spu_lz4_worker_assembly}"
        --symbol openmw_ps3_spu_lz4_worker_elf --alignment 128
    DEPENDS "${_spu_lz4_worker_elf}"
        "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
    VERBATIM)
set_property(SOURCE "${_spu_lz4_worker_assembly}" PROPERTY GENERATED TRUE)

set(OPENMW_PS3_CG_LIBRARY_DIR "$ENV{OPENMW_PS3_CG_LIBRARY_DIR}" CACHE PATH
    "Directory containing the separately installed NVIDIA libCg.so")
if(NOT OPENMW_PS3_CG_LIBRARY_DIR OR NOT EXISTS "${OPENMW_PS3_CG_LIBRARY_DIR}/libCg.so")
    message(FATAL_ERROR
        "The native RSX validation probe requires a separately installed NVIDIA Cg runtime. Set "
        "OPENMW_PS3_CG_LIBRARY_DIR to the directory containing libCg.so; it is never bundled.")
endif()

set(_cgcomp "${PS3DEV_ROOT}/bin/cgcomp")
if(NOT EXISTS "${_cgcomp}")
    message(FATAL_ERROR "Missing pinned PSL1GHT cgcomp: ${_cgcomp}")
endif()

set(_shader_lock "${CMAKE_SOURCE_DIR}/config/shader-toolchain-lock.json")
file(READ "${_shader_lock}" _shader_lock_json)
string(JSON _expected_cgcomp_sha GET "${_shader_lock_json}" cgcomp sha256)
string(JSON _expected_libcg_sha GET "${_shader_lock_json}" cg_runtime sha256)
file(SHA256 "${_cgcomp}" _actual_cgcomp_sha)
file(SHA256 "${OPENMW_PS3_CG_LIBRARY_DIR}/libCg.so" _actual_libcg_sha)
if(NOT _actual_cgcomp_sha STREQUAL _expected_cgcomp_sha)
    message(FATAL_ERROR "cgcomp does not match config/shader-toolchain-lock.json")
endif()
if(NOT _actual_libcg_sha STREQUAL _expected_libcg_sha)
    message(FATAL_ERROR "libCg.so does not match config/shader-toolchain-lock.json")
endif()

function(openmw_ps3_compile_shader stage input output symbol)
    if(stage STREQUAL "vertex")
        set(stage_flag -v)
    elseif(stage STREQUAL "fragment")
        set(stage_flag -f)
    else()
        message(FATAL_ERROR "Unknown shader stage: ${stage}")
    endif()

    get_filename_component(source "${input}" ABSOLUTE BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
    set(binary "${CMAKE_CURRENT_BINARY_DIR}/${output}")
    set(assembly "${binary}.S")
    add_custom_command(
        OUTPUT "${binary}"
        COMMAND "${CMAKE_COMMAND}" -E env
            "LD_LIBRARY_PATH=${OPENMW_PS3_CG_LIBRARY_DIR}"
            "${_cgcomp}" "${stage_flag}" -d -e main "${source}" "${binary}"
        DEPENDS "${source}"
        VERBATIM)
    add_custom_command(
        OUTPUT "${assembly}"
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
            "${binary}" "${assembly}" --symbol "${symbol}" --alignment 64
        DEPENDS "${binary}" "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
        VERBATIM)
    set_property(SOURCE "${assembly}" PROPERTY GENERATED TRUE)
    set(OPENMW_PS3_SHADER_ASM ${OPENMW_PS3_SHADER_ASM} "${assembly}" PARENT_SCOPE)
endfunction()

openmw_ps3_compile_shader(vertex shaders/solid_color.vcg solid_color.vpo solid_color_vpo)
openmw_ps3_compile_shader(fragment shaders/solid_color.fcg solid_color.fpo solid_color_fpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_position_constant_color.vcg diagnostic_world_position_constant_color.vpo diagnostic_world_position_constant_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_position_vertex_color.vcg diagnostic_world_position_vertex_color.vpo diagnostic_world_position_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_signature_vertex_color.vcg diagnostic_world_signature_vertex_color.vpo diagnostic_world_signature_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_input_vertex_color.vcg diagnostic_world_input_vertex_color.vpo diagnostic_world_input_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_view_position_vertex_color.vcg diagnostic_world_view_position_vertex_color.vpo diagnostic_world_view_position_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_shadow0_vertex_color.vcg diagnostic_world_shadow0_vertex_color.vpo diagnostic_world_shadow0_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_shadow1_vertex_color.vcg diagnostic_world_shadow1_vertex_color.vpo diagnostic_world_shadow1_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_shadow2_vertex_color.vcg diagnostic_world_shadow2_vertex_color.vpo diagnostic_world_shadow2_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_secondary_vertex_color.vcg diagnostic_world_secondary_vertex_color.vpo diagnostic_world_secondary_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_view_shadows_vertex_color.vcg diagnostic_world_view_shadows_vertex_color.vpo diagnostic_world_view_shadows_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_global_ambient_vertex_color.vcg diagnostic_world_global_ambient_vertex_color.vpo diagnostic_world_global_ambient_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_material_ambient_vertex_color.vcg diagnostic_world_material_ambient_vertex_color.vpo diagnostic_world_material_ambient_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_ambient_emission_vertex_color.vcg diagnostic_world_ambient_emission_vertex_color.vpo diagnostic_world_ambient_emission_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_directional_diffuse_vertex_color.vcg diagnostic_world_directional_diffuse_vertex_color.vpo diagnostic_world_directional_diffuse_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/diagnostic_world_point_light_primary_vertex_color.vcg diagnostic_world_point_light_primary_vertex_color.vpo diagnostic_world_point_light_primary_vertex_color_vpo)
openmw_ps3_compile_shader(vertex shaders/world_lit_branch_free_primary.vcg world_lit_branch_free_primary.vpo world_lit_branch_free_primary_vpo)
openmw_ps3_compile_shader(fragment shaders/diagnostic_constant_magenta.fcg diagnostic_constant_magenta.fpo diagnostic_constant_magenta_fpo)
openmw_ps3_compile_shader(fragment shaders/diagnostic_constant_green.fcg diagnostic_constant_green.fpo diagnostic_constant_green_fpo)
openmw_ps3_compile_shader(fragment shaders/diagnostic_constant_color.fcg diagnostic_constant_color.fpo diagnostic_constant_color_fpo)
openmw_ps3_compile_shader(vertex shaders/textured_lod.vcg textured_lod.vpo textured_lod_vpo)
openmw_ps3_compile_shader(fragment shaders/textured_lod.fcg textured_lod.fpo textured_lod_fpo)

openmw_ps3_compile_shader(vertex ../shader_pack/sources/ui_textured.vcg ui_textured.vpo ui_textured_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/ui_textured.fcg ui_textured.fpo ui_textured_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/ui_textured_stereo_mrt.fcg ui_textured_stereo_mrt.fpo ui_textured_stereo_mrt_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/fullscreen.vcg fullscreen.vpo fullscreen_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/fullscreen_copy.fcg fullscreen_copy.fpo fullscreen_copy_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/shadow_alpha.vcg shadow_alpha.vpo shadow_alpha_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/shadow_alpha.fcg shadow_alpha.fpo shadow_alpha_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/world_lit.vcg world_lit.vpo world_lit_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/world_lit.fcg world_lit.fpo world_lit_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/terrain_base.vcg terrain_base.vpo terrain_base_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/terrain_base.fcg terrain_base.fpo terrain_base_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_terrain_fixed_uv.fcg diagnostic_terrain_fixed_uv.fpo diagnostic_terrain_fixed_uv_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_terrain_interpolated_uv.fcg diagnostic_terrain_interpolated_uv.fpo diagnostic_terrain_interpolated_uv_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/terrain_blend.vcg terrain_blend.vpo terrain_blend_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/terrain_blend.fcg terrain_blend.fpo terrain_blend_fpo)
openmw_ps3_compile_shader(vertex ../shader_pack/sources/sky.vcg sky.vpo sky_vpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/sky.fcg sky.fpo sky_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_wpos_depth.fcg diagnostic_wpos_depth.fpo diagnostic_wpos_depth_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_wpos_depth_centered.fcg diagnostic_wpos_depth_centered.fpo diagnostic_wpos_depth_centered_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_cloud_fragment_inputs.fcg diagnostic_cloud_fragment_inputs.fpo diagnostic_cloud_fragment_inputs_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/diagnostic_cloud_final_output.fcg diagnostic_cloud_final_output.fpo diagnostic_cloud_final_output_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/ripple_blobber.fcg ripple_blobber.fpo ripple_blobber_fpo)
openmw_ps3_compile_shader(fragment ../shader_pack/sources/ripple_simulate.fcg ripple_simulate.fpo ripple_simulate_fpo)

set(OPENMW_PS3_LIVE_WORLD_FIXTURE "" CACHE FILEPATH
    "Cache-only census-office-live-world.bin for the optional native replay probe")
set(OPENMW_PS3_LIVE_WORLD_ASM)
if(OPENMW_PS3_LIVE_WORLD_FIXTURE)
    if(NOT EXISTS "${OPENMW_PS3_LIVE_WORLD_FIXTURE}")
        message(FATAL_ERROR
            "OPENMW_PS3_LIVE_WORLD_FIXTURE does not exist: ${OPENMW_PS3_LIVE_WORLD_FIXTURE}")
    endif()
    set(_live_world_assembly "${CMAKE_CURRENT_BINARY_DIR}/live_world_fixture.S")
    add_custom_command(
        OUTPUT "${_live_world_assembly}"
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
            "${OPENMW_PS3_LIVE_WORLD_FIXTURE}" "${_live_world_assembly}"
            --symbol openmw_ps3_live_world_fixture --alignment 64
        DEPENDS "${OPENMW_PS3_LIVE_WORLD_FIXTURE}"
            "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
        VERBATIM)
    set_property(SOURCE "${_live_world_assembly}" PROPERTY GENERATED TRUE)
    list(APPEND OPENMW_PS3_LIVE_WORLD_ASM "${_live_world_assembly}")
endif()

option(OPENMW_PS3_FRAME_PACKED_PROBE
    "Build a dedicated native 720p frame-packed HDMI mode probe" OFF)
option(OPENMW_PS3_COMPRESSED_TEXTURE_PROBE
    "Run only the native DXT1 mip-chain RSX contract probe" OFF)

set(OPENMW_PS3_LIVE_SHADOW_FIXTURE "" CACHE FILEPATH
    "Cache-only base ShadowAlpha fixture for the optional live producer probe")
set(OPENMW_PS3_LIVE_SHADOW_DELTA "" CACHE FILEPATH
    "Validated JSON delta reconstructing the second live shadow pass")
set(OPENMW_PS3_LIVE_SHADOW_ASM)
if(OPENMW_PS3_LIVE_SHADOW_FIXTURE OR OPENMW_PS3_LIVE_SHADOW_DELTA)
    if(NOT OPENMW_PS3_LIVE_WORLD_FIXTURE)
        message(FATAL_ERROR "Live shadow replay also requires OPENMW_PS3_LIVE_WORLD_FIXTURE")
    endif()
    foreach(required_path
        "${OPENMW_PS3_LIVE_SHADOW_FIXTURE}"
        "${OPENMW_PS3_LIVE_SHADOW_DELTA}")
        if(NOT required_path OR NOT EXISTS "${required_path}")
            message(FATAL_ERROR "Missing live shadow replay input: ${required_path}")
        endif()
    endforeach()
    file(READ "${OPENMW_PS3_LIVE_SHADOW_DELTA}" _live_shadow_delta_json)
    string(JSON _live_shadow_exact GET "${_live_shadow_delta_json}" reconstruction_exact)
    string(JSON _live_shadow_resources_identical
        GET "${_live_shadow_delta_json}" resources_byte_identical)
    string(JSON _live_shadow_delta_finite
        GET "${_live_shadow_delta_json}" packet_delta_finite)
    string(JSON _live_shadow_base_sha256
        GET "${_live_shadow_delta_json}" base_fixture sha256)
    string(JSON _live_shadow_projection_index
        GET "${_live_shadow_delta_json}" projection_override index)
    string(JSON _live_shadow_projection_value
        GET "${_live_shadow_delta_json}" projection_override value)
    string(JSON _live_shadow_model_view_index
        GET "${_live_shadow_delta_json}" model_view_add index)
    string(JSON _live_shadow_model_view_add
        GET "${_live_shadow_delta_json}" model_view_add value)
    file(SHA256 "${OPENMW_PS3_LIVE_SHADOW_FIXTURE}" _live_shadow_actual_sha256)
    if(NOT _live_shadow_exact
        OR NOT _live_shadow_resources_identical
        OR NOT _live_shadow_delta_finite
        OR NOT _live_shadow_actual_sha256 STREQUAL _live_shadow_base_sha256
        OR NOT _live_shadow_projection_index EQUAL 10
        OR NOT _live_shadow_model_view_index EQUAL 11)
        message(FATAL_ERROR "Live shadow delta is not the supported exact finite transform")
    endif()
    set(_live_shadow_assembly "${CMAKE_CURRENT_BINARY_DIR}/live_shadow_fixture.S")
    add_custom_command(
        OUTPUT "${_live_shadow_assembly}"
        COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
            "${OPENMW_PS3_LIVE_SHADOW_FIXTURE}" "${_live_shadow_assembly}"
            --symbol openmw_ps3_live_shadow_fixture --alignment 64
        DEPENDS "${OPENMW_PS3_LIVE_SHADOW_FIXTURE}"
            "${CMAKE_SOURCE_DIR}/tools/embed_binary_as_asm.py"
        VERBATIM)
    set_property(SOURCE "${_live_shadow_assembly}" PROPERTY GENERATED TRUE)
    list(APPEND OPENMW_PS3_LIVE_SHADOW_ASM "${_live_shadow_assembly}")
endif()

set(OPENMW_PS3_RSX_RUNTIME_SOURCES
    ../spu/SpuLz4Runtime.cpp
    ../spu/SpuLz4Runtime.hpp
    ../spu/SpuLz4Shared.h
    "${_spu_lz4_worker_assembly}"
    ../renderer/CombinedLoadPerformancePolicy.hpp
    ../renderer/CombinedLoadPerformanceTelemetry.hpp
    ../renderer/PresentationFilterPolicy.cpp
    ../renderer/PresentationFilterPolicy.hpp
    ../renderer/PresentationCadencePolicy.hpp
    ../renderer/VideoModeRestorePolicy.hpp
    ../renderer/VideoModeTransitionPolicy.hpp
    ../stereo/StereoPresentationPolicy.cpp
    ../stereo/StereoPresentationPolicy.hpp
    RsxNativeWorldBackend.cpp
    RsxNativeWorldBackend.hpp
    RsxRenderDevice.cpp
    RsxRenderDevice.hpp
    LegacyGlRsxCommandSink.cpp
    LegacyGlRsxCommandSink.hpp
    RsxUploadArena.cpp
    RsxUploadArena.hpp
    ../renderer/FrontendReplayTypes.cpp
    ../renderer/FrontendReplayTypes.hpp
    ../renderer/GlRsxMembrane.cpp
    ../renderer/GlRsxMembrane.hpp
    ../renderer/DirectRecordAdapter.cpp
    ../renderer/DirectRecordAdapter.hpp
    ../renderer/FrontendComparison.cpp
    ../renderer/FrontendComparison.hpp
    ../renderer/FrontendReplayFixture.hpp
    ../renderer/NativeWorldCaptureReplay.cpp
    ../renderer/NativeWorldCaptureReplay.hpp
    ../renderer/NativeWorldCaptureFormat.hpp
    ../renderer/LegacyGlRsxBoundary.cpp
    ../renderer/LegacyGlRsxBoundary.hpp
    ../renderer/NativeFrameLifecycle.hpp
    ../renderer/NativeWorldBackendBinding.hpp
    ../content/NifSceneDirectRecords.cpp
    ../content/NifSceneDirectRecords.hpp
    ../content/NifSceneFixtureTypes.hpp
    ../shader_pack/ShaderPackRegistry.cpp
    ../shader_pack/ShaderPackRegistry.hpp
    ${OPENMW_PS3_SHADER_ASM}
    ${OPENMW_PS3_LIVE_WORLD_ASM}
    ${OPENMW_PS3_LIVE_SHADOW_ASM})

# PSL1GHT's ppu-ar defaults to timestamped archive members. Make the reusable
# runtime a stable rolling-baseline input; the linked probe/game outputs were
# already stable, but the intermediate archive otherwise changed every build.
set(CMAKE_CXX_ARCHIVE_CREATE
    "<CMAKE_AR> qcD <TARGET> <LINK_FLAGS> <OBJECTS>")
set(CMAKE_CXX_ARCHIVE_FINISH
    "<CMAKE_RANLIB> -D <TARGET>")

add_library(openmw_ps3_rsx_runtime STATIC ${OPENMW_PS3_RSX_RUNTIME_SOURCES})
set_target_properties(openmw_ps3_rsx_runtime PROPERTIES
    OUTPUT_NAME openmw_ps3_rsx_runtime)

add_executable(openmw_ps3_rsx_probe probe_main.cpp)
set_target_properties(openmw_ps3_rsx_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_rsx_probe
    SUFFIX ".elf")
add_executable(openmw_ps3_cadence_probe cadence_probe_main.cpp)
set_target_properties(openmw_ps3_cadence_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_cadence_probe
    SUFFIX ".elf")
add_executable(openmw_ps3_combined_load_probe combined_load_probe_main.cpp)
set_target_properties(openmw_ps3_combined_load_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_combined_load_probe
    SUFFIX ".elf")
add_executable(openmw_ps3_spu_lz4_probe
    ../spu/spu_lz4_probe_main.cpp)
set_target_properties(openmw_ps3_spu_lz4_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_spu_lz4_probe
    SUFFIX ".elf")
target_include_directories(openmw_ps3_rsx_runtime SYSTEM PUBLIC
    "${PSL1GHT_ROOT}/ppu/include"
    "${PS3DEV_ROOT}/portlibs/ppu/include")
target_include_directories(openmw_ps3_rsx_runtime PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/../spu"
    "${CMAKE_CURRENT_SOURCE_DIR}/../stereo"
    "${CMAKE_CURRENT_SOURCE_DIR}/../renderer"
    "${CMAKE_CURRENT_SOURCE_DIR}/../content")
target_link_directories(openmw_ps3_rsx_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_link_directories(openmw_ps3_cadence_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_link_directories(openmw_ps3_combined_load_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_link_directories(openmw_ps3_spu_lz4_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")

set(OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER "" CACHE FILEPATH
    "Cache-only GeneratedNifSceneFixture.hpp for the optional WP130 probe")
if(OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER)
    if(NOT EXISTS "${OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER}")
        message(FATAL_ERROR
            "OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER does not exist: "
            "${OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER}")
    endif()
    get_filename_component(_nif_scene_fixture_dir
        "${OPENMW_PS3_NIF_SCENE_FIXTURE_HEADER}" DIRECTORY)
    target_include_directories(openmw_ps3_rsx_runtime PRIVATE
        "${_nif_scene_fixture_dir}")
    target_compile_definitions(openmw_ps3_rsx_runtime PUBLIC
        OPENMW_PS3_HAVE_NIF_SCENE_FIXTURE=1)
endif()
if(OPENMW_PS3_LIVE_WORLD_FIXTURE)
    target_compile_definitions(openmw_ps3_rsx_runtime PUBLIC
        OPENMW_PS3_HAVE_LIVE_WORLD_FIXTURE=1)
endif()
if(OPENMW_PS3_LIVE_SHADOW_FIXTURE)
    target_compile_definitions(openmw_ps3_rsx_runtime PUBLIC
        OPENMW_PS3_HAVE_LIVE_SHADOW_FIXTURE=1
        OPENMW_PS3_LIVE_SHADOW_SECOND_PROJECTION_10=${_live_shadow_projection_value}
        OPENMW_PS3_LIVE_SHADOW_SECOND_MODEL_VIEW_11_ADD=${_live_shadow_model_view_add})
endif()
if(OPENMW_PS3_FRAME_PACKED_PROBE)
    target_compile_definitions(openmw_ps3_rsx_runtime PUBLIC
        OPENMW_PS3_FRAME_PACKED_PROBE=1)
endif()
if(OPENMW_PS3_COMPRESSED_TEXTURE_PROBE)
    target_compile_definitions(openmw_ps3_rsx_probe PRIVATE
        OPENMW_PS3_COMPRESSED_TEXTURE_PROBE=1)
endif()
target_compile_definitions(openmw_ps3_rsx_runtime PUBLIC
    __PSL1GHT__=1
    _GNU_SOURCE=1
    _POSIX_C_SOURCE=200809L)
target_compile_options(openmw_ps3_rsx_runtime PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_compile_options(openmw_ps3_rsx_probe PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_compile_options(openmw_ps3_cadence_probe PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_compile_options(openmw_ps3_combined_load_probe PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_compile_options(openmw_ps3_spu_lz4_probe PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_link_options(openmw_ps3_rsx_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_rsx_probe.map")
target_link_options(openmw_ps3_cadence_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_cadence_probe.map")
target_link_options(openmw_ps3_combined_load_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_combined_load_probe.map")
target_link_options(openmw_ps3_spu_lz4_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_spu_lz4_probe.map")
target_link_libraries(openmw_ps3_rsx_runtime PUBLIC
    rsx
    gcm_sys
    sysutil
    io
    pthread
    rt
    lv2
    m)
target_link_libraries(openmw_ps3_rsx_probe PRIVATE openmw_ps3_rsx_runtime)

add_executable(openmw_ps3_first_person_probe first_person_probe_main.cpp)
set_target_properties(openmw_ps3_first_person_probe PROPERTIES SUFFIX ".elf")
target_link_directories(openmw_ps3_first_person_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib" "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_compile_options(openmw_ps3_first_person_probe PRIVATE
    -mminimal-toc -Wall -Wextra -Wpedantic -Werror)
target_link_options(openmw_ps3_first_person_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_first_person_probe.map")
target_link_libraries(openmw_ps3_first_person_probe PRIVATE openmw_ps3_rsx_runtime)

target_link_libraries(openmw_ps3_cadence_probe PRIVATE openmw_ps3_rsx_runtime)
target_link_libraries(openmw_ps3_combined_load_probe PRIVATE
    openmw_ps3_rsx_runtime)
target_link_libraries(openmw_ps3_spu_lz4_probe PRIVATE
    openmw_ps3_rsx_runtime)
