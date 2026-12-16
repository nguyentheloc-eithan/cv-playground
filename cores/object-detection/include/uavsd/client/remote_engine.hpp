#pragma once

#include <memory>
#include <string>

#include "uavsd/client/protocol.hpp"
#include "uavsd/engines/detection_engine.hpp"

namespace uavsd {

// A DetectionEngine that sends each frame to the detection service. Apps use this; the service owns the model.
class RemoteDetectionEngine final : public DetectionEngine {
public:
    explicit RemoteDetectionEngine(std::string url, int jpegQuality = 95, int timeoutMs = 2000);
    ~RemoteDetectionEngine() override;

    [[nodiscard]] std::string_view name() const override { return "remote"; }
    void load(const std::filesystem::path& modelPath) override;  // checks the service; the path is ignored
    void warmup() override {}
    [[nodiscard]] std::vector<Detection> detect(const cv::Mat& frame, std::int64_t frameIndex,
                                                double timestamp) override;
    void close() override {}

    [[nodiscard]] const protocol::ServiceInfo& service() const { return info_; }

private:
    struct Http;
    std::unique_ptr<Http> http_;
    std::string url_;
    int jpegQuality_;
    protocol::ServiceInfo info_;
};

}
