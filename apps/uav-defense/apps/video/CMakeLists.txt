add_executable(uavsd_video main.cpp)
target_link_libraries(uavsd_video PRIVATE uavsd::detection_client uavsd::app)
uavsd_set_warnings(uavsd_video)
