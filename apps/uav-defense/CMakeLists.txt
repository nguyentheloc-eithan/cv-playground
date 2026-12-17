cmake_minimum_required(VERSION 3.22)

project(uavs_defense VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(UAVSD_BUILD_APPS "Build applications" ON)

# object detection core: the client of its service, shared types and warning settings
find_package(OpenCV REQUIRED COMPONENTS core imgproc imgcodecs videoio highgui)
option(UAVSD_BUILD_TESTS "Build unit tests" ON)
set(UAVSD_BUILD_ENGINE OFF)   # the app calls the detection service; it does not build the model runtime
add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../../cores/object-detection object-detection)

add_library(uavsd_app
  src/inference/annotator.cpp
  src/inference/frame_source.cpp
  src/localization/bearing.cpp
  src/web/video_jobs.cpp
)
add_library(uavsd::app ALIAS uavsd_app)
target_include_directories(uavsd_app PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include ${OpenCV_INCLUDE_DIRS})
find_package(Threads REQUIRED)
target_link_libraries(uavsd_app PUBLIC uavsd::core ${OpenCV_LIBS} Threads::Threads)
uavsd_set_warnings(uavsd_app)

if(UAVSD_BUILD_APPS)
  add_subdirectory(apps/video)
  add_subdirectory(apps/web)
endif()

if(UAVSD_BUILD_TESTS)
  enable_testing()
  add_subdirectory(tests)
endif()
