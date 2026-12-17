#include "uavsd/web/video_jobs.hpp"

#include <chrono>
#include <filesystem>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>

#include <gtest/gtest.h>
#include <opencv2/videoio.hpp>

namespace uavsd {

namespace {

class FakeEngine final : public DetectionEngine {
public:
    explicit FakeEngine(bool fail = false) : fail_(fail) {}
    [[nodiscard]] std::string_view name() const override { return "fake"; }
    void load(const std::filesystem::path&) override {
        if (fail_) {
            throw std::runtime_error("detection service not reachable");
        }
    }
    void warmup() override {}
    [[nodiscard]] std::vector<Detection> detect(const cv::Mat& frame, std::int64_t frameIndex,
                                                double timestamp) override {
        Detection d;
        d.className = "drone";
        d.confidence = 0.9F;
        d.bbox = {1.0, 2.0, static_cast<double>(frame.cols) / 2.0, 4.0};
        d.frameIndex = frameIndex;
        d.timestamp = timestamp;
        return {d};
    }
    void close() override {}

private:
    bool fail_;
};

std::filesystem::path writeVideo(const std::string& name, int frames) {
    const auto path = std::filesystem::temp_directory_path() / name;
    cv::VideoWriter writer(path.string(), cv::VideoWriter::fourcc('M', 'J', 'P', 'G'), 10.0, cv::Size(64, 48));
    for (int i = 0; i < frames; ++i) {
        writer.write(cv::Mat(48, 64, CV_8UC3, cv::Scalar::all(i * 20)));
    }
    return path;
}

JobSnapshot waitUntilFinished(const VideoJobs& jobs, const std::string& id) {
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(10);
    while (std::chrono::steady_clock::now() < deadline) {
        auto snapshot = jobs.snapshot(id);
        if (snapshot && snapshot->status != JobStatus::Running) {
            return *snapshot;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    throw std::runtime_error("job did not finish");
}

}  // namespace

TEST(VideoJobsTest, AnalysesEveryStrideFrame) {
    VideoJobs jobs([] { return std::make_unique<FakeEngine>(); });
    const auto video = writeVideo("uavsd_jobs_stride.avi", 12);
    const std::string id = jobs.start(video, 3);

    const JobSnapshot done = waitUntilFinished(jobs, id);
    EXPECT_EQ(done.status, JobStatus::Done);
    EXPECT_FALSE(std::filesystem::exists(video));  // the job deletes the upload once analysed
    EXPECT_EQ(done.framesRead, 12);
    EXPECT_EQ(done.video.width, 64);
    EXPECT_NEAR(done.video.fps, 10.0, 1e-6);
    ASSERT_EQ(done.resultCount, 4U);
    ASSERT_EQ(done.results.size(), 4U);
    EXPECT_EQ(done.results[1].index, 3);
    EXPECT_NEAR(done.results[1].timestamp, 0.3, 1e-6);
    ASSERT_EQ(done.results[1].detections.size(), 1U);
    EXPECT_DOUBLE_EQ(done.results[1].detections[0].bbox.width, 32.0);

    const auto later = jobs.snapshot(id, 3);  // incremental polling
    ASSERT_TRUE(later);
    ASSERT_EQ(later->results.size(), 1U);
    EXPECT_EQ(later->results[0].index, 9);
    EXPECT_TRUE(jobs.snapshot(id, 99)->results.empty());

    EXPECT_TRUE(jobs.remove(id));
    EXPECT_FALSE(jobs.snapshot(id));
    EXPECT_FALSE(jobs.remove(id));
}

TEST(VideoJobsTest, RejectsFilesThatAreNotVideos) {
    VideoJobs jobs([] { return std::make_unique<FakeEngine>(); });
    const auto path = std::filesystem::temp_directory_path() / "uavsd_jobs_not_video.mp4";
    std::ofstream(path) << "not a video";
    EXPECT_THROW(static_cast<void>(jobs.start(path, 1)), std::invalid_argument);
    std::filesystem::remove(path);
}

TEST(VideoJobsTest, ReportsDetectorErrors) {
    VideoJobs jobs([] { return std::make_unique<FakeEngine>(true); });
    const std::string id = jobs.start(writeVideo("uavsd_jobs_fail.avi", 3), 1);
    const JobSnapshot failed = waitUntilFinished(jobs, id);
    EXPECT_EQ(failed.status, JobStatus::Failed);
    EXPECT_EQ(failed.error, "detection service not reachable");
}

TEST(VideoJobsTest, DropsTheOldestFinishedVideoWhenFull) {
    VideoJobs jobs([] { return std::make_unique<FakeEngine>(); }, 1);
    const std::string first = jobs.start(writeVideo("uavsd_jobs_a.avi", 2), 1);
    static_cast<void>(waitUntilFinished(jobs, first));
    const std::string second = jobs.start(writeVideo("uavsd_jobs_b.avi", 2), 1);
    EXPECT_FALSE(jobs.snapshot(first));
    EXPECT_TRUE(jobs.snapshot(second));
}

}  // namespace uavsd
