add_executable(uavsd_web main.cpp)
target_link_libraries(uavsd_web PRIVATE uavsd::detection_client uavsd::app httplib::httplib nlohmann_json::nlohmann_json)
# the UI it serves; override with --web
target_compile_definitions(uavsd_web PRIVATE UAVSD_WEB_DIR="${PROJECT_SOURCE_DIR}/web")
uavsd_set_warnings(uavsd_web)
