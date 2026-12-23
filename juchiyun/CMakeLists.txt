cmake_minimum_required(VERSION 3.18)
include("${CMAKE_CURRENT_LIST_DIR}/gpu.cmake")
project(juchiyun_probe LANGUAGES CUDA)

if(NOT CMAKE_CUDA_COMPILER_ID STREQUAL "NVIDIA")
  message(FATAL_ERROR "Use nvcc for this probe")
endif()

# Compile a CUDA object and a separate cubin with the flags intended for OCCA.
# No GPU, MPI, solver, or OCCA installation is required.
add_library(probe OBJECT probe.cu)
separate_arguments(jit_args UNIX_COMMAND "${OCCA_CUDA_COMPILER_FLAGS}")
add_custom_command(OUTPUT jit-flags.cubin
  COMMAND "${CMAKE_CUDA_COMPILER}" ${jit_args} --cubin "${CMAKE_CURRENT_SOURCE_DIR}/probe.cu" -o jit-flags.cubin
  DEPENDS probe.cu "${CMAKE_CURRENT_LIST_DIR}/gpu.cmake"
  VERBATIM)
add_custom_target(check_flags ALL DEPENDS jit-flags.cubin)
add_custom_command(TARGET check_flags POST_BUILD
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different "$<TARGET_OBJECTS:probe>" probe.o
  VERBATIM)
add_dependencies(check_flags probe)
