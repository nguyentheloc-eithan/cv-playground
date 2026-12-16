cmake_minimum_required(VERSION 3.22)

project(uavsd_object_detection VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)   # for editors (VS Code IntelliSense, clangd)

option(UAVSD_BUILD_TESTS "Build unit tests" ON)
option(UAVSD_BUILD_ENGINE "Build the ONNX engine and the detection service (needs ONNX Runtime, yaml-cpp)" ON)
option(UAVSD_WARNINGS_AS_ERRORS "Treat compiler warnings as errors" OFF)

list(APPEND CMAKE_MODULE_PATH ${CMAKE_CURRENT_SOURCE_DIR}/cmake)
include(Dependencies)

# the app that adds this directory uses these too
function(uavsd_set_warnings target)
  if(MSVC)
    target_compile_options(${target} PRIVATE /W4)
    if(UAVSD_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE /WX)
    endif()
  else()
    target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Wshadow -Wconversion)
    if(UAVSD_WARNINGS_AS_ERRORS)
      target_compile_options(${target} PRIVATE -Werror)
    endif()
  endif()
endfunction()

add_library(uavsd_core
  src/core/letterbox.cpp
  src/core/metadata.cpp
  src/core/nms.cpp
  src/core/types.cpp
  src/core/yolo_decode.cpp
)
add_library(uavsd::core ALIAS uavsd_core)
target_include_directories(uavsd_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
uavsd_set_warnings(uavsd_core)

# contract and client: all an app links to use the service
add_library(uavsd_detection_client
  src/client/protocol.cpp
  src/client/remote_engine.cpp
)
add_library(uavsd::detection_client ALIAS uavsd_detection_client)
target_include_directories(uavsd_detection_client PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include ${OpenCV_INCLUDE_DIRS})
target_link_libraries(uavsd_detection_client
  PUBLIC uavsd::core ${OpenCV_LIBS}
  PRIVATE httplib::httplib nlohmann_json::nlohmann_json
)
uavsd_set_warnings(uavsd_detection_client)

# service routes, independent of the model (tests run them with a fake engine)
add_library(uavsd_detection_server src/service/server.cpp)
target_link_libraries(uavsd_detection_server
  PUBLIC uavsd::detection_client httplib::httplib
  PRIVATE nlohmann_json::nlohmann_json
)
uavsd_set_warnings(uavsd_detection_server)

if(UAVSD_BUILD_ENGINE)
  add_library(uavsd_detection
    src/config/engine_config.cpp
    src/engines/registry.cpp
    src/engines/yolo_onnx_engine.cpp
  )
  add_library(uavsd::detection ALIAS uavsd_detection)
  target_link_libraries(uavsd_detection
    PUBLIC uavsd::core ${OpenCV_LIBS}
    PRIVATE uavsd::onnxruntime uavsd::yaml
  )
  target_include_directories(uavsd_detection PUBLIC ${OpenCV_INCLUDE_DIRS})
  uavsd_set_warnings(uavsd_detection)

  add_executable(uavsd_detection_service src/service/main.cpp)
  target_link_libraries(uavsd_detection_service PRIVATE uavsd::detection uavsd_detection_server uavsd::yaml)
  target_compile_definitions(uavsd_detection_service PRIVATE UAVSD_VERSION="${PROJECT_VERSION}")
  uavsd_set_warnings(uavsd_detection_service)
endif()

if(UAVSD_BUILD_TESTS)
  enable_testing()
  add_subdirectory(tests)
endif()
