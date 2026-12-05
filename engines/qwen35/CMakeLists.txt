add_library(bonaire_qwen35 STATIC control.c plan.c package.c tuning.c prompt.c spec.c)
target_include_directories(bonaire_qwen35 PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(bonaire_qwen35 PUBLIC bonaire_engine_common bonaire_hash bonaire_pkrn m)
add_executable(bonaire-control main.c runner.c garlic_tokenizer.c ${PROJECT_SOURCE_DIR}/diag/probes.c)
target_link_libraries(bonaire-control PRIVATE bonaire_qwen35 bonaire_governor)
install(TARGETS bonaire-control RUNTIME DESTINATION bin)
if(BUILD_TESTING)
  add_executable(qwen35_schedule_test tests/test_schedule.c)
  target_link_libraries(qwen35_schedule_test PRIVATE bonaire_qwen35)
  target_compile_definitions(qwen35_schedule_test PRIVATE BQ_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/model.idx")
  add_test(NAME qwen35_donor_schedule COMMAND qwen35_schedule_test)
  add_executable(qwen35_spec_schedule_test tests/test_spec_schedule.c)
  target_link_libraries(qwen35_spec_schedule_test PRIVATE bonaire_qwen35)
  target_compile_definitions(qwen35_spec_schedule_test PRIVATE
    BQ_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/model.idx"
    BQ_SPEC_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/mtp.idx")
  add_test(NAME qwen35_mtp_donor_schedule COMMAND qwen35_spec_schedule_test)
  add_executable(qwen35_plan_test tests/test_plan.c)
  target_link_libraries(qwen35_plan_test PRIVATE bonaire_qwen35)
  target_compile_definitions(qwen35_plan_test PRIVATE BQ_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/model.idx")
  target_compile_definitions(qwen35_plan_test PRIVATE BQ_TEST_MTP_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/mtp.idx")
  add_test(NAME qwen35_control_allocation_plan COMMAND qwen35_plan_test)
  find_package(Python3 COMPONENTS Interpreter REQUIRED)
  add_test(NAME qwen35_plan_json_contract
    COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_plan_json.py $<TARGET_FILE:qwen35_plan_test>)
  add_executable(qwen35_package_test tests/test_package.c)
  target_link_libraries(qwen35_package_test PRIVATE bonaire_qwen35 bonaire_mock)
  target_compile_definitions(qwen35_package_test PRIVATE
    BQ_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/model.idx"
    BQ_TEST_BUNDLE="${CMAKE_CURRENT_SOURCE_DIR}/../../kernels/garlic-control/kernels.bin"
    BQ_TEST_LINUX_BUNDLE="${CMAKE_CURRENT_SOURCE_DIR}/../../kernels/garlic-control-linux-vm/kernels.bin"
    BQ_TEST_MTP_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/mtp.idx"
    BQ_TEST_MANIFEST="${CMAKE_CURRENT_SOURCE_DIR}/../../kernels/garlic-control/manifest.json")
  add_test(NAME qwen35_control_load_failure_cleanup COMMAND qwen35_package_test)
  add_test(NAME qwen35_control_mixed_placement COMMAND qwen35_package_test --allocate-mixed)
  add_test(NAME qwen35_mtp_full_allocation COMMAND qwen35_package_test --allocate-mtp)
  add_executable(qwen35_mtp_package_test tests/test_mtp_package.c)
  target_link_libraries(qwen35_mtp_package_test PRIVATE bonaire_qwen35 bonaire_mock)
  target_compile_definitions(qwen35_mtp_package_test PRIVATE
    BQ_ORACLE_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/model.idx"
    BQ_TEST_MTP_INDEX="${CMAKE_CURRENT_SOURCE_DIR}/tests/donor/mtp.idx")
  add_test(NAME qwen35_mtp_acceptance_frontier COMMAND qwen35_mtp_package_test)
  file(SHA256 ${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/tuning.synthetic.json BQ_TUNING_SOURCE_SHA)
  file(SHA256 ${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/tuning.synthetic.btun BQ_TUNING_BINARY_SHA)
  add_executable(qwen35_tuning_test tests/test_tuning_reader.c)
  target_link_libraries(qwen35_tuning_test PRIVATE bonaire_qwen35)
  target_compile_definitions(qwen35_tuning_test PRIVATE
    BQ_TEST_TUNING="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/tuning.synthetic.btun"
    BQ_TEST_SOURCE_SHA="${BQ_TUNING_SOURCE_SHA}"
    BQ_TEST_TUNING_SHA="${BQ_TUNING_BINARY_SHA}")
  add_test(NAME qwen35_tuning_fixture COMMAND qwen35_tuning_test)
endif()
