include(GoogleTest)

add_executable(uavsd_app_tests
  localization/bearing_test.cpp
  runtime/frame_source_test.cpp
  web/video_jobs_test.cpp
)
target_link_libraries(uavsd_app_tests PRIVATE uavsd::app GTest::gtest_main)
gtest_discover_tests(uavsd_app_tests DISCOVERY_MODE PRE_TEST DISCOVERY_TIMEOUT 60)
