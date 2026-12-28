add_executable(input_router_test
    test_input_router.cpp
    ../../platform/ps3/input/InputRouter.cpp)
target_include_directories(input_router_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(input_router_test PRIVATE cxx_std_20)
target_compile_options(input_router_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME input_router COMMAND input_router_test)

add_executable(input_trace_test
    test_input_trace.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/InputTrace.cpp)
target_include_directories(input_trace_test PRIVATE
    ../..
    ../../platform/ps3/input)
target_compile_features(input_trace_test PRIVATE cxx_std_20)
target_compile_options(input_trace_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME input_trace COMMAND input_trace_test)

add_executable(move_tracking_test
    test_move_tracking.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/MoveTracking.cpp)
target_include_directories(move_tracking_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(move_tracking_test PRIVATE cxx_std_20)
target_compile_options(move_tracking_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME move_tracking COMMAND move_tracking_test)

add_executable(motion_interaction_test
    test_motion_interaction.cpp
    ../../platform/ps3/input/HandPresentation.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/InputTrace.cpp
    ../../platform/ps3/input/MotionCombat.cpp
    ../../platform/ps3/input/TrackingSpace.cpp)
target_include_directories(motion_interaction_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(motion_interaction_test PRIVATE cxx_std_20)
target_compile_options(motion_interaction_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME motion_interaction COMMAND motion_interaction_test)

add_executable(arcdash_test
    test_arcdash.cpp
    ../../platform/ps3/input/ArcDash.cpp
    ../../platform/ps3/input/HandPresentation.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/OpenMwArcDashMovement.cpp)
target_include_directories(arcdash_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(arcdash_test PRIVATE cxx_std_20)
target_compile_options(arcdash_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME arcdash COMMAND arcdash_test)

add_executable(pregame_input_test
    test_pregame_input.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/PreGameInput.cpp)
target_include_directories(pregame_input_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(pregame_input_test PRIVATE cxx_std_20)
target_compile_options(pregame_input_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME pregame_input COMMAND pregame_input_test)

add_executable(pregame_page_test
    test_pregame_page.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/PreGameInput.cpp
    ../../platform/ps3/input/PreGamePage.cpp
    ../../platform/ps3/input/PreGamePageRenderer.cpp)
target_include_directories(pregame_page_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(pregame_page_test PRIVATE cxx_std_20)
target_compile_options(pregame_page_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME pregame_page COMMAND pregame_page_test)

add_executable(gameplay_configuration_binding_test
    test_gameplay_configuration_binding.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/TrackingSpace.cpp)
target_include_directories(gameplay_configuration_binding_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(gameplay_configuration_binding_test PRIVATE cxx_std_20)
target_compile_options(gameplay_configuration_binding_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME gameplay_configuration_binding
    COMMAND gameplay_configuration_binding_test)

add_executable(openmw_input_adapter_test
    test_openmw_input_adapter.cpp
    ../../platform/ps3/input/GameplaySidebandBinding.cpp
    ../../platform/ps3/input/HandPresentation.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/MotionCombat.cpp
    ../../platform/ps3/input/OpenMwInputAdapter.cpp
    ../../platform/ps3/input/OpenMwHandPresentationTransform.cpp)
target_include_directories(openmw_input_adapter_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(openmw_input_adapter_test PRIVATE cxx_std_20)
target_compile_options(openmw_input_adapter_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME openmw_input_adapter COMMAND openmw_input_adapter_test)

add_executable(profile_reference_readiness_wp1545_test
    profile_reference_readiness_wp1545.cpp
    ../../platform/ps3/input/HandPresentation.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/MotionCombat.cpp
    ../../platform/ps3/input/OpenMwInputAdapter.cpp
    ../../platform/ps3/input/TrackingSpace.cpp)
target_include_directories(profile_reference_readiness_wp1545_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(profile_reference_readiness_wp1545_test PRIVATE cxx_std_20)
target_compile_options(profile_reference_readiness_wp1545_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME profile_reference_readiness_wp1545
    COMMAND profile_reference_readiness_wp1545_test)

add_executable(live_profile_setup_wp1546_test
    live_profile_setup_wp1546.cpp
    ../../platform/ps3/input/MoveTracking.cpp
    ../../platform/ps3/input/HandPresentation.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/MotionCombat.cpp
    ../../platform/ps3/input/OpenMwInputAdapter.cpp
    ../../platform/ps3/input/TrackingSpace.cpp)
target_include_directories(live_profile_setup_wp1546_test PRIVATE
    ../../platform/ps3/input)
target_compile_features(live_profile_setup_wp1546_test PRIVATE cxx_std_20)
target_compile_options(live_profile_setup_wp1546_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME live_profile_setup_wp1546 COMMAND live_profile_setup_wp1546_test)

add_executable(safe_video_wp1711_test
    safe_video_wp1711.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/PreGameInput.cpp)
target_include_directories(safe_video_wp1711_test PRIVATE ../..)
target_compile_features(safe_video_wp1711_test PRIVATE cxx_std_20)
target_compile_options(safe_video_wp1711_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME safe_video_wp1711
    COMMAND safe_video_wp1711_test "${CMAKE_CURRENT_BINARY_DIR}/safe-video-cases")

add_executable(safe_video_recovery_wp1711_test
    safe_video_recovery_wp1711.cpp
    ../../platform/ps3/input/InputRouter.cpp
    ../../platform/ps3/input/PreGameInput.cpp)
target_include_directories(safe_video_recovery_wp1711_test PRIVATE ../..)
target_compile_features(safe_video_recovery_wp1711_test PRIVATE cxx_std_20)
target_compile_options(safe_video_recovery_wp1711_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME safe_video_recovery_wp1711
    COMMAND safe_video_recovery_wp1711_test "${CMAKE_CURRENT_BINARY_DIR}/safe-video-recovery-cases")

add_executable(natural_selection_move_packets_test test_natural_selection_move_packets.cpp)
target_include_directories(natural_selection_move_packets_test PRIVATE ../../platform/ps3/input)
target_compile_options(natural_selection_move_packets_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME natural_selection_move_packets COMMAND natural_selection_move_packets_test)

add_executable(psreal_voice_test test_psreal_voice.cpp)
target_compile_features(psreal_voice_test PRIVATE cxx_std_17)
add_test(NAME psreal_voice COMMAND psreal_voice_test)

add_executable(psreal_reconnect_test test_psreal_reconnect.cpp)
target_compile_features(psreal_reconnect_test PRIVATE cxx_std_17)
add_test(NAME psreal_reconnect COMMAND psreal_reconnect_test)

add_executable(psreal_lifecycle_test test_psreal_lifecycle.cpp)
target_include_directories(psreal_lifecycle_test PRIVATE ../..)
target_compile_features(psreal_lifecycle_test PRIVATE cxx_std_17)
add_test(NAME psreal_lifecycle COMMAND psreal_lifecycle_test)
