add_executable(openmw_ps3_move_probe
    ArcDash.cpp
    ArcDash.hpp
    HandPresentation.cpp
    HandPresentation.hpp
    InputRouter.cpp
    InputRouter.hpp
    InputContracts.hpp
    MotionCombat.cpp
    MotionCombat.hpp
    MoveTracking.cpp
    MoveTracking.hpp
    PreGameInput.cpp
    PreGameInput.hpp
    PreGamePage.cpp
    PreGamePage.hpp
    PreGamePageRenderer.cpp
    PreGamePageRenderer.hpp
    Ps3MoveHardware.cpp
    Ps3MoveHardware.hpp
    TrackingSpace.cpp
    TrackingSpace.hpp
    move_probe_main.cpp)
set_target_properties(openmw_ps3_move_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_move_probe
    SUFFIX ".elf")
target_include_directories(openmw_ps3_move_probe BEFORE PRIVATE
    "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
    "${CMAKE_SOURCE_DIR}")
target_include_directories(openmw_ps3_move_probe SYSTEM PRIVATE
    "${PSL1GHT_ROOT}/ppu/include"
    "${PSL1GHT_ROOT}/ppu/include/simdmath"
    "${PS3DEV_ROOT}/portlibs/ppu/include")
target_link_directories(openmw_ps3_move_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_compile_definitions(openmw_ps3_move_probe PRIVATE
    __PSL1GHT__=1
    _GNU_SOURCE=1
    _POSIX_C_SOURCE=200809L)
target_compile_options(openmw_ps3_move_probe PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
target_link_options(openmw_ps3_move_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_move_probe.map")
target_link_libraries(openmw_ps3_move_probe PRIVATE
    camera
    gem
    io
    spurs
    sysmodule
    sysutil
    rt
    lv2
    m)
