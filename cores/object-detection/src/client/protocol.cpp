#include "uavsd/client/protocol.hpp"

#include <cstdint>
#include <nlohmann/json.hpp>

namespace uavsd::protocol {

using nlohmann::json;

std::string toJson(const ServiceInfo& info) {
    return json{{"status", "ok"}, {"engine", info.engine}, {"model", info.model}, {"version", info.version}}.dump();
}

std::string toJson(const std::vector<Detection>& detections, const ServiceInfo& info) {
    json list = json::array();
    for (const auto& d : detections) {
        list.push_back({{"class_id", d.classId},
                        {"class_name", d.className},
                        {"confidence", d.confidence},
                        {"bbox", {d.bbox.x, d.bbox.y, d.bbox.width, d.bbox.height}},
                        {"frame_index", d.frameIndex},
                        {"timestamp", d.timestamp}});
    }
    return json{{"engine", info.engine}, {"model", info.model}, {"version", info.version}, {"detections", list}}.dump();
}

std::vector<Detection> detectionsFromJson(const std::string& body) {
    const json in = json::parse(body);
    std::vector<Detection> detections;
    for (const auto& j : in.at("detections")) {
        Detection d;
        d.classId = j.at("class_id").get<int>();
        d.className = j.at("class_name").get<std::string>();
        d.confidence = j.at("confidence").get<float>();
        const auto& box = j.at("bbox");
        d.bbox = {box.at(0).get<double>(), box.at(1).get<double>(), box.at(2).get<double>(), box.at(3).get<double>()};
        d.frameIndex = j.at("frame_index").get<std::int64_t>();
        d.timestamp = j.at("timestamp").get<double>();
        detections.push_back(std::move(d));
    }
    return detections;
}

ServiceInfo serviceInfoFromJson(const std::string& body) {
    const json in = json::parse(body);
    return {in.value("engine", ""), in.value("model", ""), in.value("version", "")};
}

}
