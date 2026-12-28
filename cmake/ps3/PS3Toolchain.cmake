set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR cell-ppu)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

set(PS3DEV_ROOT "$ENV{PS3DEV}" CACHE PATH "Pinned PS3 toolchain/SDK root")
if(NOT PS3DEV_ROOT)
    message(FATAL_ERROR "PS3DEV must point at the pinned PS3 toolchain root")
endif()

set(PSL1GHT_ROOT "$ENV{PSL1GHT}" CACHE PATH "Pinned PSL1GHT root")
if(NOT PSL1GHT_ROOT)
    set(PSL1GHT_ROOT "${PS3DEV_ROOT}")
endif()

set(PS3_PPU_PREFIX "${PS3DEV_ROOT}/ppu/bin/ppu-")
foreach(tool gcc g++ ar ranlib strip objcopy nm size)
    if(NOT EXISTS "${PS3_PPU_PREFIX}${tool}")
        message(FATAL_ERROR "Missing pinned PPU tool: ${PS3_PPU_PREFIX}${tool}")
    endif()
endforeach()

set(CMAKE_C_COMPILER "${PS3_PPU_PREFIX}gcc")
set(CMAKE_CXX_COMPILER "${PS3_PPU_PREFIX}g++")
set(CMAKE_ASM_COMPILER "${PS3_PPU_PREFIX}gcc")
set(CMAKE_AR "${PS3_PPU_PREFIX}ar")
set(CMAKE_RANLIB "${PS3_PPU_PREFIX}ranlib")
set(CMAKE_STRIP "${PS3_PPU_PREFIX}strip")
set(CMAKE_OBJCOPY "${PS3_PPU_PREFIX}objcopy")
set(CMAKE_NM "${PS3_PPU_PREFIX}nm")
set(CMAKE_SIZE "${PS3_PPU_PREFIX}size")

set(CMAKE_EXECUTABLE_SUFFIX ".elf")

set(CMAKE_FIND_ROOT_PATH
    "${PS3DEV_ROOT}/ppu"
    "${PS3DEV_ROOT}/portlibs/ppu"
    "${PSL1GHT_ROOT}/ppu")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

set(PS3_PPU_ARCH_FLAGS "-mcpu=cell -mhard-float -fmodulo-sched")
set(CMAKE_C_FLAGS_INIT "${PS3_PPU_ARCH_FLAGS} -ffunction-sections -fdata-sections")
set(CMAKE_CXX_FLAGS_INIT "${PS3_PPU_ARCH_FLAGS} -ffunction-sections -fdata-sections -D_GLIBCXX11_USE_C99_STDIO")
set(CMAKE_EXE_LINKER_FLAGS_INIT "${PS3_PPU_ARCH_FLAGS} -Wl,--gc-sections")

set(PS3DEV_ROOT "${PS3DEV_ROOT}" CACHE INTERNAL "Resolved PS3 toolchain root")
set(PSL1GHT_ROOT "${PSL1GHT_ROOT}" CACHE INTERNAL "Resolved PSL1GHT root")
