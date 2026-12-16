#include "uavsd/client/remote_engine.hpp"

#include <httplib.h>

#include <chrono>
#include <opencv2/imgcodecs.hpp>
#include <stdexcept>

namespace uavsd {

struct RemoteDetectionEngine::Http {
    httplib::Client client;
    explicit Http(const std::string& url) : client(url) {}
};

RemoteDetectionEngine::RemoteDetectionEngine(std::string url, int jpegQuality, int timeoutMs)
    : http_(std::make_unique<Http>(url)), url_(std::move(url)), jpegQuality_(jpegQuality) {
    const auto timeout = std::chrono::milliseconds(timeoutMs);
    http_->client.set_connection_timeout(timeout);
    http_->client.set_read_timeout(timeout);
    http_->client.set_write_timeout(timeout);
    http_->client.set_keep_alive(true);
}

RemoteDetectionEngine::~RemoteDetectionEngine() = default;

void RemoteDetectionEngine::load(const std::filesystem::path& /*modelPath*/) {
    const auto res = http_->client.Get(protocol::kHealthPath);
    if (!res || res->status != 200) {
        throw std::runtime_error("detection service not reachable at " + url_ +
                                 " (start it: uavsd_detection_service in cores/object-detection)");
    }
    info_ = protocol::serviceInfoFromJson(res->body);
}

std::vector<Detection> RemoteDetectionEngine::detect(const cv::Mat& frame, std::int64_t frameIndex,
                                                     double timestamp) {
    std::vector<unsigned char> jpeg;
    if (!cv::imencode(".jpg", frame, jpeg, {cv::IMWRITE_JPEG_QUALITY, jpegQuality_})) {
        throw std::runtime_error("cannot encode frame");
    }
    const std::string path = std::string(protocol::kDetectPath) + "?frame_index=" + std::to_string(frameIndex) +
                             "&timestamp=" + std::to_string(timestamp);
    const auto res = http_->client.Post(path, reinterpret_cast<const char*>(jpeg.data()), jpeg.size(), "image/jpeg");
    if (!res) {
        throw std::runtime_error("detection service not reachable at " + url_ + ": " + httplib::to_string(res.error()));
    }
    if (res->status != 200) {
        throw std::runtime_error("detection service error " + std::to_string(res->status) + ": " + res->body);
    }
    return protocol::detectionsFromJson(res->body);
}

}
