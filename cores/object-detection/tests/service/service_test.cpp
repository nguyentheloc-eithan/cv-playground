#include <gtest/gtest.h>
#include <httplib.h>

#include <mutex>
#include <opencv2/core.hpp>
#include <stdexcept>
#include <string>
#include <thread>

#include "uavsd/client/remote_engine.hpp"
#include "uavsd/service/server.hpp"

namespace {

class FakeEngine final : public uavsd::DetectionEngine {
public:
    [[nodiscard]] std::string_view name() const override { return "fake"; }
    void load(const std::filesystem::path&) override {}
    void warmup() override {}
    [[nodiscard]] std::vector<uavsd::Detection> detect(const cv::Mat& frame, std::int64_t frameIndex,
                                                       double timestamp) override {
        seenSize = frame.size();
        uavsd::Detection d;
        d.classId = 1;
        d.className = "uav";
        d.confidence = 0.75F;
        d.bbox = {10.5, 20.0, 30.0, 40.0};
        d.frameIndex = frameIndex;
        d.timestamp = timestamp;
        return {d};
    }
    void close() override {}

    cv::Size seenSize;
};

class Service {
public:
    Service() {
        uavsd::mountDetectionRoutes(server_, engine, lock_, {"fake", "fake.onnx", "test"});
        port_ = server_.bind_to_any_port("127.0.0.1");
        thread_ = std::thread([this] { server_.listen_after_bind(); });
        server_.wait_until_ready();
    }
    ~Service() {
        server_.stop();
        thread_.join();
    }
    Service(const Service&) = delete;
    Service& operator=(const Service&) = delete;

    [[nodiscard]] std::string url() const { return "http://127.0.0.1:" + std::to_string(port_); }

    FakeEngine engine;

private:
    std::mutex lock_;
    httplib::Server server_;
    std::thread thread_;
    int port_ = 0;
};

}  // namespace

TEST(DetectionServiceTest, ClientGetsTheEngineDetections) {
    Service service;
    uavsd::RemoteDetectionEngine remote(service.url());
    remote.load({});
    EXPECT_EQ(remote.service().model, "fake.onnx");

    const cv::Mat frame(720, 1280, CV_8UC3, cv::Scalar(40, 80, 120));
    const auto detections = remote.detect(frame, 7, 1.5);

    ASSERT_EQ(detections.size(), 1U);
    EXPECT_EQ(detections[0].className, "uav");
    EXPECT_FLOAT_EQ(detections[0].confidence, 0.75F);
    EXPECT_DOUBLE_EQ(detections[0].bbox.x, 10.5);
    EXPECT_DOUBLE_EQ(detections[0].bbox.height, 40.0);
    EXPECT_EQ(detections[0].frameIndex, 7);
    EXPECT_DOUBLE_EQ(detections[0].timestamp, 1.5);
    EXPECT_EQ(service.engine.seenSize, cv::Size(1280, 720));
}

TEST(DetectionServiceTest, NonImageBodyIsRejected) {
    Service service;
    httplib::Client client(service.url());
    const auto res = client.Post("/v1/detect", "not an image", "image/jpeg");
    ASSERT_TRUE(res);
    EXPECT_EQ(res->status, 400);
}

TEST(DetectionServiceTest, UnreachableServiceThrows) {
    uavsd::RemoteDetectionEngine remote("http://127.0.0.1:9", 95, 300);
    EXPECT_THROW(remote.load({}), std::runtime_error);
}
