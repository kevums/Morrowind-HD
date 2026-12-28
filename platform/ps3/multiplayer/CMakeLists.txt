set(OPENMW_PS3_TES3MP_SOURCE_DIR "" CACHE PATH
    "Pinned TES3MP 0.8.1 source tree")
set(OPENMW_PS3_CRABNET_INCLUDE_DIR "" CACHE PATH
    "Pinned TES3MP CrabNet include/raknet directory")
set(OPENMW_PS3_CRABNET_LIBRARY "" CACHE FILEPATH
    "Pinned TES3MP CrabNet static library")
set(OPENMW_PS3_TES3MP_SERVER_HOST "127.0.0.1" CACHE STRING
    "TES3MP transport probe server host")
set(OPENMW_PS3_TES3MP_SERVER_PORT "25565" CACHE STRING
    "TES3MP transport probe server port")
option(OPENMW_PS3_TES3MP_STOCK_SMOKE_DEFAULT
    "Run the bounded stock TES3MP server smoke client by default" OFF)
option(OPENMW_PS3_TES3MP_STOCK_INTEROP_DEFAULT
    "Run the bounded stock TES3MP two-client peer by default" OFF)

foreach(required_path
    "${OPENMW_PS3_TES3MP_SOURCE_DIR}/components/openmw-mp/NetworkMessages.hpp"
    "${OPENMW_PS3_TES3MP_SOURCE_DIR}/components/openmw-mp/Version.hpp"
    "${OPENMW_PS3_CRABNET_INCLUDE_DIR}/RakPeerInterface.h"
    "${OPENMW_PS3_CRABNET_INCLUDE_DIR}/RakNetVersion.h"
    "${OPENMW_PS3_CRABNET_LIBRARY}")
    if(NOT EXISTS "${required_path}")
        message(FATAL_ERROR "Missing pinned WP-685 input: ${required_path}")
    endif()
endforeach()

add_executable(openmw_ps3_tes3mp_probe
    ../../common/hash/Sha256.cpp
    ../../common/hash/Sha256.hpp
    Tes3mpGameplayBridge.cpp
    Tes3mpGameplayBridge.hpp
    Tes3mpEndpoint.cpp
    Tes3mpEndpoint.hpp
    Tes3mpProtocol.cpp
    Tes3mpProtocol.hpp
    Tes3mpRemoteActorMotion.cpp
    Tes3mpRemoteActorMotion.hpp
    Tes3mpRemotePlayerRegistry.cpp
    Tes3mpRemotePlayerRegistry.hpp
    Tes3mpPlayerState.cpp
    Tes3mpPlayerState.hpp
    Tes3mpSession.cpp
    Tes3mpSession.hpp
    Tes3mpTransportProbe.cpp)
set_target_properties(openmw_ps3_tes3mp_probe PROPERTIES
    OUTPUT_NAME openmw_ps3_tes3mp_probe)
target_compile_features(openmw_ps3_tes3mp_probe PRIVATE cxx_std_20)
target_compile_options(openmw_ps3_tes3mp_probe PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
target_compile_definitions(openmw_ps3_tes3mp_probe PRIVATE
    OPENMW_PS3_TES3MP_SERVER_HOST="${OPENMW_PS3_TES3MP_SERVER_HOST}"
    OPENMW_PS3_TES3MP_SERVER_PORT=${OPENMW_PS3_TES3MP_SERVER_PORT}
    _CRABNET_SUPPORT_TelnetTransport=0
    _CRABNET_SUPPORT_PacketizedTCP=0
    _CRABNET_SUPPORT_EmailSender=0
    _CRABNET_SUPPORT_HTTPConnection=0
    _CRABNET_SUPPORT_TCPInterface=0)
if(OPENMW_PS3_TES3MP_STOCK_SMOKE_DEFAULT)
    target_compile_definitions(openmw_ps3_tes3mp_probe PRIVATE
        OPENMW_PS3_TES3MP_STOCK_SMOKE_DEFAULT=1)
endif()
if(OPENMW_PS3_TES3MP_STOCK_INTEROP_DEFAULT)
    target_compile_definitions(openmw_ps3_tes3mp_probe PRIVATE
        OPENMW_PS3_TES3MP_STOCK_INTEROP_DEFAULT=1)
endif()
target_include_directories(openmw_ps3_tes3mp_probe PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}")
target_include_directories(openmw_ps3_tes3mp_probe SYSTEM PRIVATE
    "${OPENMW_PS3_TES3MP_SOURCE_DIR}"
    "${OPENMW_PS3_CRABNET_INCLUDE_DIR}")

if(CMAKE_SYSTEM_NAME STREQUAL "Generic"
    AND CMAKE_SYSTEM_PROCESSOR STREQUAL "cell-ppu")
    set_target_properties(openmw_ps3_tes3mp_probe PROPERTIES
        SUFFIX ".elf"
        CXX_EXTENSIONS ON)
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
    target_include_directories(openmw_ps3_tes3mp_probe SYSTEM BEFORE PRIVATE
        "${OPENMW_PS3_PTHREAD_INCLUDE_DIR}"
        "${PSL1GHT_ROOT}/ppu/include")
    target_compile_definitions(openmw_ps3_tes3mp_probe PRIVATE
        __PSL1GHT__=1
        INCLUDE_NP=1)
    target_link_directories(openmw_ps3_tes3mp_probe PRIVATE
        "${PSL1GHT_ROOT}/ppu/lib")
    target_link_libraries(openmw_ps3_tes3mp_probe PRIVATE
        "-Wl,--start-group"
        "${OPENMW_PS3_CRABNET_LIBRARY}"
        "${OPENMW_PS3_PTHREAD_LIBRARY}"
        "-Wl,--end-group"
        net sysmodule sysutil rt lv2 m)
elseif(WIN32)
    target_link_libraries(openmw_ps3_tes3mp_probe PRIVATE
        "${OPENMW_PS3_CRABNET_LIBRARY}"
        ws2_32)
else()
    find_package(Threads REQUIRED)
    target_link_libraries(openmw_ps3_tes3mp_probe PRIVATE
        "${OPENMW_PS3_CRABNET_LIBRARY}"
        Threads::Threads ${CMAKE_DL_LIBS})
endif()
