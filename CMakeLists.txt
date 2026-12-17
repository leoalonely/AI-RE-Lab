cmake_minimum_required(VERSION 3.20)
project(ai_re_lab_samples VERSION 0.1.0 LANGUAGES C)

if(NOT MSVC)
  message(FATAL_ERROR "AI-RE-Lab v0.1 requires MSVC on Windows")
endif()

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(AI_RE_VARIANT "A" CACHE STRING "Experiment variant: A, B, or C")
set_property(CACHE AI_RE_VARIANT PROPERTY STRINGS A B C)
if(NOT AI_RE_VARIANT MATCHES "^[ABC]$")
  message(FATAL_ERROR "AI_RE_VARIANT must be A, B, or C")
endif()

find_package(Python3 3.11 COMPONENTS Interpreter REQUIRED)
enable_testing()

function(ai_re_apply_variant target)
  target_compile_definitions(${target} PRIVATE _CRT_SECURE_NO_WARNINGS)
  # Keep catalogued source functions separate so opaque IDs can be anchored to
  # address-specific disassembly. /Ob0 is identical across A/B/C and is measured
  # as part of the experiment's build/runtime tradeoff.
  target_compile_options(${target} PRIVATE /W4 /WX $<$<CONFIG:Release>:/O2> $<$<CONFIG:Release>:/Ob0>)
  # MAP files stay in the ignored build tree and are used only to anchor local
  # function IDs; source-name mappings are never included in model prompts.
  target_link_options(${target} PRIVATE /INCREMENTAL:NO "/MAP:$<TARGET_FILE_DIR:${target}>/${target}.map")
  if(AI_RE_VARIANT STREQUAL "A")
    target_compile_options(${target} PRIVATE /Zi)
    target_link_options(${target} PRIVATE /DEBUG:FULL)
  elseif(AI_RE_VARIANT STREQUAL "C")
    target_compile_definitions(${target} PRIVATE AI_RE_HIDE_STRINGS=1)
    target_sources(${target} PRIVATE src/common/string_catalog_c.c)
  endif()
endfunction()

function(ai_re_add_sample target source)
  add_executable(${target} ${source})
  target_include_directories(${target} PRIVATE src/common)
  ai_re_apply_variant(${target})
endfunction()

ai_re_add_sample(math_algorithms src/math/math_algorithms.c)
ai_re_add_sample(text_parser src/parser/text_parser.c)
ai_re_add_sample(state_machine src/fsm/state_machine.c)

# Controlled, original scorer fixtures. These are not experiment variants and
# must never be described as model-generated results.
add_executable(fixture_math_correct fixtures/math_rewrite.c)
target_include_directories(fixture_math_correct PRIVATE src/common)
target_compile_definitions(fixture_math_correct PRIVATE _CRT_SECURE_NO_WARNINGS)
target_compile_options(fixture_math_correct PRIVATE /W4 /WX $<$<CONFIG:Release>:/O2>)
add_executable(fixture_math_wrong fixtures/math_rewrite.c)
target_include_directories(fixture_math_wrong PRIVATE src/common)
target_compile_definitions(fixture_math_wrong PRIVATE AI_RE_WRONG_FIXTURE=1 _CRT_SECURE_NO_WARNINGS)
target_compile_options(fixture_math_wrong PRIVATE /W4 /WX $<$<CONFIG:Release>:/O2>)

foreach(sample math parser fsm)
  if(sample STREQUAL "math")
    set(target math_algorithms)
  elseif(sample STREQUAL "parser")
    set(target text_parser)
  else()
    set(target state_machine)
  endif()
  add_test(
    NAME "public_${AI_RE_VARIANT}_${sample}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/run_behavior_tests.py"
            --exe "$<TARGET_FILE:${target}>"
            --suite "${CMAKE_SOURCE_DIR}/tests/suites/public/${sample}.json"
            --sample "${sample}"
  )
endforeach()

add_test(
  NAME fixture_math_correct_public
  COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/run_behavior_tests.py"
          --exe "$<TARGET_FILE:fixture_math_correct>"
          --suite "${CMAKE_SOURCE_DIR}/tests/suites/public/math.json"
          --sample math
)
