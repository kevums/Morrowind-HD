cmake_minimum_required(VERSION 3.20)

project(OpenMWPS3KeyframeContentAnalyzer LANGUAGES CXX)

if(NOT DEFINED NIFLY_SOURCE OR NOT EXISTS "${NIFLY_SOURCE}/CMakeLists.txt")
    message(FATAL_ERROR "Set NIFLY_SOURCE to the pinned nifly checkout")
endif()

set(BUILD_TESTING OFF CACHE BOOL "" FORCE)
add_subdirectory("${NIFLY_SOURCE}" nifly EXCLUDE_FROM_ALL)

add_executable(openmw_ps3_keyframe_content_analyzer main.cpp)
target_link_libraries(openmw_ps3_keyframe_content_analyzer PRIVATE nifly)
target_compile_features(openmw_ps3_keyframe_content_analyzer PRIVATE cxx_std_17)
target_compile_options(openmw_ps3_keyframe_content_analyzer PRIVATE
    -Wall -Wextra -Wpedantic -Werror)
