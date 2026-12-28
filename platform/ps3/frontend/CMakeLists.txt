add_executable(openmw_ps3_pregame_probe
    Ps3CpuDisplay.cpp
    Ps3CpuDisplay.hpp
    Ps3MenuPad.cpp
    Ps3MenuPad.hpp
    Ps3PreGameRuntime.cpp
    Ps3PreGameRuntime.hpp
    Ps3PreGameSavedata.cpp
    Ps3PreGameSavedata.hpp
    pregame_probe_main.cpp
    ../input/InputContracts.hpp
    ../input/GameplayConfigurationBinding.hpp
    ../input/InputRouter.cpp
    ../input/InputRouter.hpp
    ../input/MoveTracking.cpp
    ../input/MoveTracking.hpp
    ../input/PreGameInput.cpp
    ../input/PreGameInput.hpp
    ../input/PreGamePage.cpp
    ../input/PreGamePage.hpp
    ../input/PreGamePageRenderer.cpp
    ../input/PreGamePageRenderer.hpp
    ../input/Ps3MoveHardware.cpp
    ../input/Ps3MoveHardware.hpp
    ../input/TrackingSpace.cpp
    ../input/TrackingSpace.hpp)
set_target_properties(openmw_ps3_pregame_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_pregame_probe
    SUFFIX ".elf")
target_include_directories(openmw_ps3_pregame_probe BEFORE PRIVATE
    "${CMAKE_SOURCE_DIR}/platform/ps3/compat/include"
    "${CMAKE_SOURCE_DIR}")
target_include_directories(openmw_ps3_pregame_probe SYSTEM PRIVATE
    "${PSL1GHT_ROOT}/ppu/include"
    "${PSL1GHT_ROOT}/ppu/include/simdmath"
    "${PS3DEV_ROOT}/portlibs/ppu/include")
target_link_directories(openmw_ps3_pregame_probe PRIVATE
    "${PSL1GHT_ROOT}/ppu/lib"
    "${PS3DEV_ROOT}/portlibs/ppu/lib")
target_compile_definitions(openmw_ps3_pregame_probe PRIVATE
    __PSL1GHT__=1
    _GNU_SOURCE=1
    _POSIX_C_SOURCE=200809L)
option(OPENMW_PS3_PREGAME_AUTOMATION
    "Drive the WP-350 menu automatically for RPCS3 evidence" OFF)
if(OPENMW_PS3_PREGAME_AUTOMATION)
    target_compile_definitions(openmw_ps3_pregame_probe PRIVATE
        OPENMW_PS3_PREGAME_AUTOMATION=1)
endif()
option(OPENMW_PS3_PREGAME_TES3MP_STARTUP
    "Start a TES3MP session after the WP-690 pre-game handoff" OFF)
if(OPENMW_PS3_PREGAME_TES3MP_STARTUP)
    set(OPENMW_PS3_TES3MP_SOURCE_DIR "" CACHE PATH
        "Pinned TES3MP 0.8.1 source tree")
    set(OPENMW_PS3_CRABNET_INCLUDE_DIR "" CACHE PATH
        "Pinned TES3MP CrabNet include/raknet directory")
    set(OPENMW_PS3_CRABNET_LIBRARY "" CACHE FILEPATH
        "Pinned TES3MP CrabNet static library")
    set(OPENMW_PS3_TES3MP_SERVER_HOST "127.0.0.1" CACHE STRING
        "TES3MP pre-game startup server host")
    set(OPENMW_PS3_TES3MP_SERVER_PORT "25565" CACHE STRING
        "TES3MP pre-game startup server port")
    foreach(required_path
        "${OPENMW_PS3_TES3MP_SOURCE_DIR}/components/openmw-mp/NetworkMessages.hpp"
        "${OPENMW_PS3_TES3MP_SOURCE_DIR}/components/openmw-mp/Version.hpp"
        "${OPENMW_PS3_CRABNET_INCLUDE_DIR}/RakPeerInterface.h"
        "${OPENMW_PS3_CRABNET_INCLUDE_DIR}/RakNetVersion.h"
        "${OPENMW_PS3_CRABNET_LIBRARY}")
        if(NOT EXISTS "${required_path}")
            message(FATAL_ERROR "Missing pinned TES3MP input: ${required_path}")
        endif()
    endforeach()
    if(NOT OPENMW_PS3_PTHREAD_INCLUDE_DIR
        OR NOT EXISTS "${OPENMW_PS3_PTHREAD_INCLUDE_DIR}/pthread.h")
        message(FATAL_ERROR
            "OPENMW_PS3_PTHREAD_INCLUDE_DIR must identify the WP-390 include root")
    endif()
    if(NOT OPENMW_PS3_PTHREAD_LIBRARY
        OR NOT EXISTS "${OPENMW_PS3_PTHREAD_LIBRARY}")
        message(FATAL_ERROR
            "OPENMW_PS3_PTHREAD_LIBRARY must identify the WP-390 archive")
    endif()

    target_sources(openmw_ps3_pregame_probe PRIVATE
        ../../common/hash/Sha256.cpp
        ../../common/hash/Sha256.hpp
        ../multiplayer/Tes3mpEndpoint.cpp
        ../multiplayer/Tes3mpEndpoint.hpp
        ../multiplayer/Tes3mpProtocol.cpp
        ../multiplayer/Tes3mpProtocol.hpp
        ../multiplayer/Tes3mpPlayerState.cpp
        ../multiplayer/Tes3mpPlayerState.hpp
        ../multiplayer/Tes3mpSession.cpp
        ../multiplayer/Tes3mpSession.hpp)
    target_include_directories(openmw_ps3_pregame_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_PTHREAD_INCLUDE_DIR}")
    target_include_directories(openmw_ps3_pregame_probe SYSTEM PRIVATE
        "${OPENMW_PS3_TES3MP_SOURCE_DIR}"
        "${OPENMW_PS3_CRABNET_INCLUDE_DIR}")
    target_compile_definitions(openmw_ps3_pregame_probe PRIVATE
        OPENMW_PS3_PREGAME_TES3MP_STARTUP=1
        OPENMW_PS3_TES3MP_SERVER_HOST="${OPENMW_PS3_TES3MP_SERVER_HOST}"
        OPENMW_PS3_TES3MP_SERVER_PORT=${OPENMW_PS3_TES3MP_SERVER_PORT}
        _CRABNET_SUPPORT_TelnetTransport=0
        _CRABNET_SUPPORT_PacketizedTCP=0
        _CRABNET_SUPPORT_EmailSender=0
        _CRABNET_SUPPORT_HTTPConnection=0
        _CRABNET_SUPPORT_TCPInterface=0
        INCLUDE_NP=1)
    target_link_libraries(openmw_ps3_pregame_probe PRIVATE
        "-Wl,--start-group"
        "${OPENMW_PS3_CRABNET_LIBRARY}"
        "${OPENMW_PS3_PTHREAD_LIBRARY}"
        "-Wl,--end-group"
        net)
endif()
target_compile_options(openmw_ps3_pregame_probe PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
target_link_options(openmw_ps3_pregame_probe PRIVATE
    "-Wl,-Map,${CMAKE_BINARY_DIR}/openmw_ps3_pregame_probe.map")
target_link_libraries(openmw_ps3_pregame_probe PRIVATE
    rsx
    gcm_sys
    camera
    gem
    io
    spurs
    sysmodule
    sysutil
    rt
    lv2
    m)
