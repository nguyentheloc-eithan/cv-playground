#pragma once

#include <string>
#include <vector>

#include "uavsd/core/types.hpp"

// HTTP contract of the detection service. Described for other languages in cores/object-detection/README.md.
namespace uavsd::protocol {

inline constexpr const char* kHealthPath = "/healthz";
inline constexpr const char* kDetectPath = "/v1/detect";

struct ServiceInfo {
    std::string engine;
    std::string model;
    std::string version;
};

[[nodiscard]] std::string toJson(const ServiceInfo& info);
[[nodiscard]] std::string toJson(const std::vector<Detection>& detections, const ServiceInfo& info);
[[nodiscard]] std::vector<Detection> detectionsFromJson(const std::string& body);
[[nodiscard]] ServiceInfo serviceInfoFromJson(const std::string& body);

}
