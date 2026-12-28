set(OPENMW_PS3_EVIDENCE_LABEL "compile_only" CACHE STRING
    "Evidence label embedded in the probe")
set_property(CACHE OPENMW_PS3_EVIDENCE_LABEL PROPERTY STRINGS
    compile_only emulator_tested real_hardware_tested not_tested)

set(_valid_evidence_labels compile_only emulator_tested real_hardware_tested not_tested)
if(NOT OPENMW_PS3_EVIDENCE_LABEL IN_LIST _valid_evidence_labels)
    message(FATAL_ERROR "Invalid OPENMW_PS3_EVIDENCE_LABEL=${OPENMW_PS3_EVIDENCE_LABEL}")
endif()

add_executable(openmw_ps3_cxx20_probe
    main.cpp
    ../input/ArcDash.cpp
    ../input/ArcDash.hpp
    ../input/HandPresentation.cpp
    ../input/HandPresentation.hpp
    ../input/InputRouter.cpp
    ../input/InputRouter.hpp
    ../input/InputContracts.hpp
    ../input/InputTrace.cpp
    ../input/InputTrace.hpp
    ../input/MotionCombat.cpp
    ../input/MotionCombat.hpp
    ../input/MoveTracking.cpp
    ../input/MoveTracking.hpp
    ../input/PreGameInput.cpp
    ../input/PreGameInput.hpp
    ../input/PreGamePage.cpp
    ../input/PreGamePage.hpp
    ../input/PreGamePageRenderer.cpp
    ../input/PreGamePageRenderer.hpp
    ../input/TrackingSpace.cpp
    ../input/TrackingSpace.hpp)
set_target_properties(openmw_ps3_cxx20_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_cxx20_probe
    SUFFIX ".elf")

target_include_directories(openmw_ps3_cxx20_probe BEFORE PRIVATE
    "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
    "${CMAKE_SOURCE_DIR}")
target_include_directories(openmw_ps3_cxx20_probe SYSTEM PRIVATE
    "${PSL1GHT_ROOT}/ppu/include"
    "${PSL1GHT_ROOT}/ppu/include/simdmath"
    "${PS3DEV_ROOT}/portlibs/ppu/include")
target_link_directories(openmw_ps3_cxx20_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")

target_compile_definitions(openmw_ps3_cxx20_probe PRIVATE
    __PSL1GHT__=1
    _GNU_SOURCE=1
    _POSIX_C_SOURCE=200809L
    OPENMW_PS3_EVIDENCE_LABEL="${OPENMW_PS3_EVIDENCE_LABEL}")
target_compile_options(openmw_ps3_cxx20_probe PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
target_link_options(openmw_ps3_cxx20_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_cxx20_probe.map")
target_link_libraries(openmw_ps3_cxx20_probe PRIVATE
    net
    sysmodule
    sysutil
    rt
    lv2
    m)
