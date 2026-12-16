include(GoogleTest)

add_executable(uavsd_core_tests
  core/letterbox_test.cpp
  core/metadata_test.cpp
  core/nms_test.cpp
  core/yolo_decode_test.cpp
)
target_link_libraries(uavsd_core_tests PRIVATE uavsd::core GTest::gtest_main)
gtest_discover_tests(uavsd_core_tests DISCOVERY_MODE PRE_TEST)

add_executable(uavsd_service_tests service/service_test.cpp)
target_link_libraries(uavsd_service_tests PRIVATE uavsd_detection_server httplib::httplib GTest::gtest_main)
gtest_discover_tests(uavsd_service_tests DISCOVERY_MODE PRE_TEST DISCOVERY_TIMEOUT 60)

if(UAVSD_BUILD_ENGINE)
  add_executable(uavsd_detection_tests
    runtime/engine_config_test.cpp
    runtime/registry_test.cpp
  )
  target_link_libraries(uavsd_detection_tests PRIVATE uavsd::detection GTest::gtest_main)
  gtest_discover_tests(uavsd_detection_tests DISCOVERY_MODE PRE_TEST DISCOVERY_TIMEOUT 60)
endif()
