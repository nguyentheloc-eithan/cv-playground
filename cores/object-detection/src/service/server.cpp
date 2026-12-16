#include "uavsd/service/server.hpp"

#include <httplib.h>

#include <exception>
#include <nlohmann/json.hpp>
#include <opencv2/imgcodecs.hpp>
#include <string>
#include <vector>

namespace uavsd {

namespace {

void sendError(httplib::Response& res, int status, const std::string& message) {
    res.status = status;
    res.set_content(nlohmann::json{{"error", message}}.dump(), "application/json");
}

}  // namespace

void mountDetectionRoutes(httplib::Server& server, DetectionEngine& engine, std::mutex& lock,
                          protocol::ServiceInfo info) {
    server.Get(protocol::kHealthPath, [info](const httplib::Request&, httplib::Response& res) {
        res.set_content(protocol::toJson(info), "application/json");
    });

    server.Post(protocol::kDetectPath, [&engine, &lock, info](const httplib::Request& req, httplib::Response& res) {
        const std::vector<unsigned char> bytes(req.body.begin(), req.body.end());
        const cv::Mat frame = bytes.empty() ? cv::Mat() : cv::imdecode(bytes, cv::IMREAD_COLOR);
        if (frame.empty()) {
            sendError(res, 400, "body is not an image");
            return;
        }
        std::int64_t frameIndex = 0;
        double timestamp = 0.0;
        try {
            if (req.has_param("frame_index")) {
                frameIndex = std::stoll(req.get_param_value("frame_index"));
            }
            if (req.has_param("timestamp")) {
                timestamp = std::stod(req.get_param_value("timestamp"));
            }
        } catch (const std::exception&) {
            sendError(res, 400, "frame_index and timestamp must be numbers");
            return;
        }
        std::vector<Detection> detections;
        {
            const std::lock_guard guard(lock);
            detections = engine.detect(frame, frameIndex, timestamp);
        }
        res.set_content(protocol::toJson(detections, info), "application/json");
    });

    server.set_exception_handler([](const httplib::Request&, httplib::Response& res, std::exception_ptr error) {
        try {
            std::rethrow_exception(error);
        } catch (const std::exception& e) {
            sendError(res, 500, e.what());
        } catch (...) {
            sendError(res, 500, "unknown error");
        }
    });
}

}
