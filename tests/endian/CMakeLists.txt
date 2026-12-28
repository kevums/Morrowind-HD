find_package(Python3 REQUIRED COMPONENTS Interpreter)

function(add_endian_fixture_target target forced_big)
    add_executable(${target} test_little_endian_io.cpp)
    target_include_directories(${target} PRIVATE "${CMAKE_SOURCE_DIR}")
    target_compile_definitions(${target} PRIVATE OPENMW_PS3_TEST_FORCED_BIG=${forced_big})
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4 /WX /permissive-)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Werror)
    endif()

    set(actual "${CMAKE_CURRENT_BINARY_DIR}/${target}.semantic.json")
    add_test(NAME ${target}
        COMMAND ${target}
            --fixture-hex "${CMAKE_SOURCE_DIR}/tests/fixtures/synthetic/endian/scalars.hex"
            --emit-semantic "${actual}")
    set_property(TEST ${target} PROPERTY LABELS "WP-020;endian")
    set(${target}_ACTUAL "${actual}" PARENT_SCOPE)
endfunction()

add_endian_fixture_target(openmw_ps3_endian_native 0)
add_endian_fixture_target(openmw_ps3_endian_forced_big 1)

add_test(NAME openmw_ps3_endian_semantic_compare
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/compare_semantic_fixture.py"
        --expected "${CMAKE_SOURCE_DIR}/tests/fixtures/synthetic/endian/scalars.semantic.json"
        --actual "${openmw_ps3_endian_native_ACTUAL}"
        --actual "${openmw_ps3_endian_forced_big_ACTUAL}")
set_property(TEST openmw_ps3_endian_semantic_compare PROPERTY
    DEPENDS "openmw_ps3_endian_native;openmw_ps3_endian_forced_big")
set_property(TEST openmw_ps3_endian_semantic_compare PROPERTY
    LABELS "WP-020;endian")
