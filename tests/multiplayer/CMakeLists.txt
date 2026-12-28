add_executable(tes3mp_endpoint_test
    test_tes3mp_endpoint.cpp
    ../../platform/ps3/multiplayer/Tes3mpEndpoint.cpp)
target_include_directories(tes3mp_endpoint_test PRIVATE
    ../../platform/ps3/multiplayer)
target_compile_features(tes3mp_endpoint_test PRIVATE cxx_std_20)
target_compile_options(tes3mp_endpoint_test PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
add_test(NAME tes3mp_endpoint COMMAND tes3mp_endpoint_test)
set_property(TEST tes3mp_endpoint PROPERTY LABELS "WP-695;multiplayer")

find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_test(NAME wp750_tes3mp_stock_interop_evidence
    COMMAND ${Python3_EXECUTABLE}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_wp750_tes3mp_stock_interop_evidence.py)
set_property(TEST wp750_tes3mp_stock_interop_evidence PROPERTY
    LABELS "WP-750;multiplayer;evidence")

add_test(NAME wp755_tes3mp_dynamic_stats_evidence
    COMMAND ${Python3_EXECUTABLE}
        ${CMAKE_CURRENT_SOURCE_DIR}/test_wp755_tes3mp_dynamic_stats_evidence.py)
set_property(TEST wp755_tes3mp_dynamic_stats_evidence PROPERTY
    LABELS "WP-755;multiplayer;evidence")
