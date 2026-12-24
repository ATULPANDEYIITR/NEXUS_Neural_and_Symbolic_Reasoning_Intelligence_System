cmake_minimum_required(VERSION 3.20)

project(NEXUS VERSION 1.1.0 LANGUAGES CXX)

include(CTest)

add_library(nexus_core cpp/reasoner.cpp)
target_include_directories(nexus_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/cpp)
target_compile_features(nexus_core PUBLIC cxx_std_17)

if(MSVC)
    target_compile_options(nexus_core PRIVATE /W4 /permissive-)
else()
    target_compile_options(nexus_core PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
endif()

add_executable(nexus_cpp cpp/main.cpp)
target_link_libraries(nexus_cpp PRIVATE nexus_core)

if(BUILD_TESTING)
    add_executable(nexus_cpp_tests tests/cpp/test_reasoner.cpp)
    target_link_libraries(nexus_cpp_tests PRIVATE nexus_core)
    add_test(NAME nexus_cpp_tests COMMAND nexus_cpp_tests)
endif()
