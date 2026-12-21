cmake_minimum_required(VERSION 3.20)
project(bonaire_engine VERSION 0.1.0 LANGUAGES C)
include(CTest)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
option(BONAIRE_JAGUAR "Compile host code for PS4 Jaguar" ON)
if(BONAIRE_JAGUAR)
  add_compile_options(-march=btver2 -mtune=btver2)
endif()
add_compile_options(-Wall -Wextra -Wpedantic -Werror=implicit-function-declaration -Werror=format)
add_library(bonaire_hash STATIC common/hash.c)
target_include_directories(bonaire_hash PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/common)
if(BUILD_TESTING)
  add_executable(hash_test common/test_hash.c)
  target_link_libraries(hash_test PRIVATE bonaire_hash)
  add_test(NAME hash_known_vectors COMMAND hash_test)
endif()
add_subdirectory(governor)
add_subdirectory(device)
add_subdirectory(engines/common)
add_subdirectory(engines/qwen35)
add_subdirectory(engines/loyal)
add_subdirectory(diag)
if(BUILD_TESTING AND TARGET bonaire-diag)
  find_package(Python3 COMPONENTS Interpreter)
  if(Python3_FOUND)
    add_test(NAME control_cli_admission_contract
      COMMAND ${CMAKE_COMMAND} -E env BONAIRE_CONTROL=$<TARGET_FILE:bonaire-control>
        ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/tests/test_control_cli.py)
    add_test(NAME diagnostic_results_contract
      COMMAND ${CMAKE_COMMAND} -E env
        BONAIRE_DIAG=$<TARGET_FILE:bonaire-diag>
        BONAIRE_GOVERNOR=$<TARGET_FILE:bonaire-governor>
        ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/tests/test_diag.py)
  endif()
endif()
install(FILES README.md NOTICE LICENSE pins.json DESTINATION share/bonaire)
install(DIRECTORY LICENSES/ DESTINATION share/bonaire/licenses)
install(FILES STATUS.md ADAPTATION-COVERAGE.md qualification/gates.json DESTINATION share/bonaire)
# Preserve the source-relative document hierarchy so the arrival/run-card links
# remain usable after extraction, without consulting the embedded source tar.
install(DIRECTORY docs/ DESTINATION share/bonaire/docs)
install(DIRECTORY qualification/run-cards qualification/templates qualification/prompts
        DESTINATION share/bonaire/qualification)
install(FILES qualification/gates.json DESTINATION share/bonaire/qualification)
install(FILES kernels/garlic-control/manifest.json DESTINATION share/bonaire/garlic-control)
install(FILES engines/qwen35/tests/donor/mtp.idx DESTINATION share/bonaire/garlic-control)
install(FILES kernels/diagnostic/kernels.bin kernels/diagnostic/manifest.json DESTINATION share/bonaire/diagnostic)
install(DIRECTORY kernels/diagnostic-linux-vm kernels/garlic-control-linux-vm DESTINATION share/bonaire)
