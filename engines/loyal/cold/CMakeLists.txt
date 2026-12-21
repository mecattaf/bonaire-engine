add_library(loyal_cold STATIC cold.c)
target_link_libraries(loyal_cold PUBLIC loyal_cache)
target_include_directories(loyal_cold PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
if(BUILD_TESTING)
  add_executable(loyal_cold_test test_cold.c)
  target_link_libraries(loyal_cold_test PRIVATE loyal_cold)
  add_test(NAME loyal_cold_contract COMMAND loyal_cold_test)
  # This binary additionally accepts local verified artifacts for compute-only trials.
endif()
