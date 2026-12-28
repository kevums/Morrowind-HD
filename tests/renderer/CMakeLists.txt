add_executable(natural_selection_sequential_pairs_test test_natural_selection_sequential_pairs.cpp)
target_include_directories(natural_selection_sequential_pairs_test PRIVATE ../../platform/ps3/renderer)
target_compile_options(natural_selection_sequential_pairs_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME natural_selection_sequential_pairs COMMAND natural_selection_sequential_pairs_test)

add_executable(frontend_comparison_test
    test_frontend_comparison.cpp
    ../../platform/ps3/renderer/FrontendReplayTypes.cpp
    ../../platform/ps3/renderer/GlRsxMembrane.cpp
    ../../platform/ps3/renderer/DirectRecordAdapter.cpp
    ../../platform/ps3/renderer/FrontendComparison.cpp)
target_include_directories(frontend_comparison_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(frontend_comparison_test PRIVATE cxx_std_20)
add_test(NAME frontend_comparison COMMAND frontend_comparison_test)

add_executable(nif_scene_record_test
    test_nif_scene_records.cpp
    ../../platform/ps3/content/NifSceneDirectRecords.cpp
    ../../platform/ps3/renderer/FrontendReplayTypes.cpp)
target_include_directories(nif_scene_record_test PRIVATE
    ../../platform/ps3/content
    ../../platform/ps3/renderer)
target_compile_features(nif_scene_record_test PRIVATE cxx_std_20)
target_compile_options(nif_scene_record_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME nif_scene_record COMMAND nif_scene_record_test)

add_executable(native_world_capture_replay_test
    test_native_world_capture_replay.cpp
    ../../platform/ps3/renderer/NativeWorldCaptureReplay.cpp)
target_include_directories(native_world_capture_replay_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(native_world_capture_replay_test PRIVATE cxx_std_20)
target_compile_options(native_world_capture_replay_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME native_world_capture_replay COMMAND native_world_capture_replay_test)

add_executable(stereo_presentation_policy_test
    test_stereo_presentation_policy.cpp
    ../../platform/ps3/stereo/StereoPresentationPolicy.cpp)
target_include_directories(stereo_presentation_policy_test PRIVATE
    ../../platform/ps3/stereo)
target_compile_features(stereo_presentation_policy_test PRIVATE cxx_std_20)
target_compile_options(stereo_presentation_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME stereo_presentation_policy COMMAND stereo_presentation_policy_test)

add_executable(display_profile_policy_test
    test_display_profile_policy.cpp)
target_include_directories(display_profile_policy_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(display_profile_policy_test PRIVATE cxx_std_20)
target_compile_options(display_profile_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME display_profile_policy COMMAND display_profile_policy_test)

add_executable(stereo_layout_policy_test
    test_stereo_layout_policy.cpp)
target_include_directories(stereo_layout_policy_test PRIVATE
    ${CMAKE_SOURCE_DIR}/platform/ps3/renderer)
target_compile_features(stereo_layout_policy_test PRIVATE cxx_std_20)
target_compile_options(stereo_layout_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME stereo_layout_policy COMMAND stereo_layout_policy_test)

add_executable(video_mode_restore_policy_test
    test_video_mode_restore_policy.cpp)
target_include_directories(video_mode_restore_policy_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(video_mode_restore_policy_test PRIVATE cxx_std_20)
target_compile_options(video_mode_restore_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME video_mode_restore_policy COMMAND video_mode_restore_policy_test)

add_executable(video_mode_transition_policy_test
    test_video_mode_transition_policy.cpp)
target_include_directories(video_mode_transition_policy_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(video_mode_transition_policy_test PRIVATE cxx_std_20)
target_compile_options(video_mode_transition_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME video_mode_transition_policy COMMAND
    video_mode_transition_policy_test)

add_executable(stereo_draw_routing_policy_test
    test_stereo_draw_routing_policy.cpp)
target_include_directories(stereo_draw_routing_policy_test PRIVATE
    ../../platform/ps3/renderer
    ../../platform/ps3/shader_pack)
target_compile_features(stereo_draw_routing_policy_test PRIVATE cxx_std_20)
target_compile_options(stereo_draw_routing_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME stereo_draw_routing_policy COMMAND stereo_draw_routing_policy_test)

add_executable(presentation_cadence_policy_test
    test_presentation_cadence_policy.cpp)
target_include_directories(presentation_cadence_policy_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(presentation_cadence_policy_test PRIVATE cxx_std_20)
target_compile_options(presentation_cadence_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME presentation_cadence_policy COMMAND presentation_cadence_policy_test)

add_executable(combined_load_performance_test
    test_combined_load_performance.cpp)
target_include_directories(combined_load_performance_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(combined_load_performance_test PRIVATE cxx_std_20)
target_compile_options(combined_load_performance_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME combined_load_performance COMMAND combined_load_performance_test)

add_executable(graphics_quality_policy_test
    test_graphics_quality_policy.cpp)
target_include_directories(graphics_quality_policy_test PRIVATE
    ../../platform/ps3/renderer)
target_compile_features(graphics_quality_policy_test PRIVATE cxx_std_20)
target_compile_options(graphics_quality_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME graphics_quality_policy COMMAND graphics_quality_policy_test)

add_executable(presentation_filter_policy_test
    test_presentation_filter_policy.cpp
    ../../platform/ps3/renderer/PresentationFilterPolicy.cpp)
target_include_directories(presentation_filter_policy_test PRIVATE
    ../../platform/ps3/renderer
    ../../platform/ps3/stereo)
target_compile_features(presentation_filter_policy_test PRIVATE cxx_std_20)
target_compile_options(presentation_filter_policy_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME presentation_filter_policy COMMAND presentation_filter_policy_test)

add_executable(spu_lz4_block_test
    test_spu_lz4_block.cpp)
target_include_directories(spu_lz4_block_test PRIVATE
    ../../platform/ps3/spu)
target_compile_features(spu_lz4_block_test PRIVATE cxx_std_20)
target_compile_options(spu_lz4_block_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME spu_lz4_block COMMAND spu_lz4_block_test)

option(OPENMW_PS3_ENABLE_OSG_BRIDGE_TESTS
    "Build the live OSG 3.6.5 render-leaf bridge test" OFF)
if(OPENMW_PS3_ENABLE_OSG_BRIDGE_TESTS)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    set(OPENMW_PS3_OSG_SOURCE_DIR "" CACHE PATH
        "Pinned OpenSceneGraph 3.6.5 source tree for cache-only bridge tests")
    set(OPENMW_PS3_OSG_BUILD_DIR "" CACHE PATH
        "Pinned OpenSceneGraph 3.6.5 build tree for cache-only bridge tests")
    if(OPENMW_PS3_OSG_SOURCE_DIR AND OPENMW_PS3_OSG_BUILD_DIR)
        foreach(required_path
            "${OPENMW_PS3_OSG_SOURCE_DIR}/include/osg/State"
            "${OPENMW_PS3_OSG_BUILD_DIR}/include/osg/Version"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosg.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgUtil.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libOpenThreads.a")
            if(NOT EXISTS "${required_path}")
                message(FATAL_ERROR "Missing pinned OSG bridge-test input: ${required_path}")
            endif()
        endforeach()
        set(OPENMW_PS3_OSG_INCLUDE_DIRS
            "${OPENMW_PS3_OSG_BUILD_DIR}/include"
            "${OPENMW_PS3_OSG_SOURCE_DIR}/include")
        set(OPENMW_PS3_OSG_LIBRARIES
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgUtil.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosg.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libOpenThreads.a")
        find_package(OpenGL REQUIRED)
        find_package(Threads REQUIRED)
        list(APPEND OPENMW_PS3_OSG_LIBRARIES OpenGL::GL Threads::Threads ${CMAKE_DL_LIBS})
    else()
        find_package(OpenSceneGraph 3.6.5 EXACT REQUIRED COMPONENTS osg osgUtil)
        set(OPENMW_PS3_OSG_INCLUDE_DIRS ${OPENSCENEGRAPH_INCLUDE_DIRS})
        set(OPENMW_PS3_OSG_LIBRARIES ${OPENSCENEGRAPH_LIBRARIES})
    endif()
    add_executable(osg_render_leaf_bridge_test
        test_osg_render_leaf_bridge.cpp
        ../../platform/ps3/osg/OsgRenderLeafBridge.cpp)
    target_include_directories(osg_render_leaf_bridge_test PRIVATE
        ../../platform/ps3/osg)
    target_include_directories(osg_render_leaf_bridge_test SYSTEM PRIVATE
        ${OPENMW_PS3_OSG_INCLUDE_DIRS})
    target_compile_features(osg_render_leaf_bridge_test PRIVATE cxx_std_20)
    target_compile_options(osg_render_leaf_bridge_test PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_link_libraries(osg_render_leaf_bridge_test PRIVATE
        ${OPENMW_PS3_OSG_LIBRARIES})
    add_test(NAME osg_render_leaf_bridge COMMAND osg_render_leaf_bridge_test)

    set(OPENMW_PS3_SHADER_CORPUS_FIXTURE
        "${CMAKE_CURRENT_BINARY_DIR}/generated/ShaderCorpusFixture.hpp")
    execute_process(
        COMMAND ${Python3_EXECUTABLE}
            "${CMAKE_CURRENT_SOURCE_DIR}/../../tools/generate_osg_shader_corpus_fixture.py"
            --corpus "${CMAKE_CURRENT_SOURCE_DIR}/../../reports/renderer/wp110-shader-corpus.json"
            --output "${OPENMW_PS3_SHADER_CORPUS_FIXTURE}"
        COMMAND_ERROR_IS_FATAL ANY)
    add_executable(osg_program_permutation_test
        test_osg_program_permutation.cpp
        ../../platform/common/hash/Sha256.cpp
        ../../platform/ps3/osg/OsgProgramPermutation.cpp
        ../../platform/ps3/osg/OsgFiniteShaderSink.cpp)
    target_include_directories(osg_program_permutation_test PRIVATE
        "${CMAKE_CURRENT_BINARY_DIR}/generated"
        ../../platform/common/hash
        ../../platform/ps3/osg
        ../../platform/ps3/shader_pack)
    target_include_directories(osg_program_permutation_test SYSTEM PRIVATE
        ${OPENMW_PS3_OSG_INCLUDE_DIRS})
    target_compile_features(osg_program_permutation_test PRIVATE cxx_std_20)
    target_compile_options(osg_program_permutation_test PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_link_libraries(osg_program_permutation_test PRIVATE
        ${OPENMW_PS3_OSG_LIBRARIES})
    add_test(NAME osg_program_permutation COMMAND osg_program_permutation_test)

    add_executable(osg_resource_lowering_test
        test_osg_resource_lowering.cpp
        ../../platform/common/hash/Sha256.cpp
        ../../platform/ps3/osg/OsgRenderLeafBridge.cpp
        ../../platform/ps3/osg/OsgProgramPermutation.cpp
        ../../platform/ps3/osg/OsgFiniteShaderSink.cpp
        ../../platform/ps3/osg/OsgResourceLowering.cpp
        ../../platform/ps3/osg/OsgNativeResourceSink.cpp
        ../../platform/ps3/osg/OsgNativeShadowHandoff.cpp
        ../../platform/ps3/osg/OsgNativeWorldBridge.cpp
        ../../platform/ps3/osg/OsgLiveCullCapture.cpp)
    target_include_directories(osg_resource_lowering_test PRIVATE
        ../../platform/common/hash
        ../../platform/ps3/osg
        ../../platform/ps3/renderer
        ../../platform/ps3/shader_pack)
    target_include_directories(osg_resource_lowering_test SYSTEM PRIVATE
        ${OPENMW_PS3_OSG_INCLUDE_DIRS})
    target_compile_features(osg_resource_lowering_test PRIVATE cxx_std_20)
    target_compile_options(osg_resource_lowering_test PRIVATE
        -Wall -Wextra -Wpedantic -Werror)
    target_link_libraries(osg_resource_lowering_test PRIVATE
        ${OPENMW_PS3_OSG_LIBRARIES})
    add_test(NAME osg_resource_lowering COMMAND osg_resource_lowering_test)

    option(OPENMW_PS3_ENABLE_OSG_DDS_CORPUS_PROBE
        "Build a cache-only probe for genuine DDS assets" OFF)
    if(OPENMW_PS3_ENABLE_OSG_DDS_CORPUS_PROBE)
        if(NOT OPENMW_PS3_OSG_SOURCE_DIR OR NOT OPENMW_PS3_OSG_BUILD_DIR)
            message(FATAL_ERROR
                "The static DDS corpus probe requires pinned OSG source/build paths")
        endif()
        foreach(required_path
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgDB.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgdb_dds.a")
            if(NOT EXISTS "${required_path}")
                message(FATAL_ERROR "Missing pinned OSG DDS-probe input: ${required_path}")
            endif()
        endforeach()
        add_executable(osg_dds_corpus_probe
            osg_dds_corpus_probe.cpp
            ../../platform/common/hash/Sha256.cpp
            ../../platform/ps3/osg/OsgResourceLowering.cpp)
        target_include_directories(osg_dds_corpus_probe PRIVATE
            ../../platform/common/hash
            ../../platform/ps3/osg)
        target_include_directories(osg_dds_corpus_probe SYSTEM PRIVATE
            ${OPENMW_PS3_OSG_INCLUDE_DIRS})
        target_compile_features(osg_dds_corpus_probe PRIVATE cxx_std_20)
        target_compile_options(osg_dds_corpus_probe PRIVATE
            -Wall -Wextra -Wpedantic -Werror)
        target_link_libraries(osg_dds_corpus_probe PRIVATE
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgdb_dds.a"
            "${OPENMW_PS3_OSG_BUILD_DIR}/lib/libosgDB.a"
            ${OPENMW_PS3_OSG_LIBRARIES})
    endif()
endif()
