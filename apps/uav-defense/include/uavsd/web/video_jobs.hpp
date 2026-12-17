#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "uavsd/core/types.hpp"
#include "uavsd/engines/detection_engine.hpp"

namespace uavsd {

struct FrameDetections {
    std::int64_t index = 0;
    double timestamp = 0.0;
    std::vector<Detection> detections;
};

struct VideoInfo {
    double fps = 0.0;
    std::int64_t frameCount = 0;  // 0 when the container does not say
    int width = 0;
    int height = 0;
};

enum class JobStatus { Running, Done, Failed, Cancelled };

[[nodiscard]] std::string_view toString(JobStatus status);

struct JobSnapshot {
    std::string id;
    JobStatus status = JobStatus::Running;
    std::string error;
    VideoInfo video;
    int stride = 1;
    std::int64_t framesRead = 0;          // frames decoded so far
    std::size_t resultCount = 0;          // analysed frames so far
    double avgDetectMs = 0.0;             // per analysed frame, including the network
    std::vector<FrameDetections> results;  // analysed frames from `since` on
};

// Runs detection over uploaded videos in the background, one worker thread per video.
class VideoJobs {
public:
    using EngineFactory = std::function<std::unique_ptr<DetectionEngine>()>;

    explicit VideoJobs(EngineFactory factory, std::size_t maxJobs = 8);
    ~VideoJobs();
    VideoJobs(const VideoJobs&) = delete;
    VideoJobs& operator=(const VideoJobs&) = delete;

    // Starts detecting on every `stride`-th frame of `video`. The job owns the file and deletes it when the
    // analysis ends; the results stay until the job is removed or pushed out by newer ones (at most `maxJobs`).
    // Throws std::invalid_argument if the file is not a readable video, std::runtime_error if `maxJobs` videos
    // are still running.
    [[nodiscard]] std::string start(const std::filesystem::path& video, int stride);

    // The job's state with the results from index `since` of the results list on (for incremental polling).
    [[nodiscard]] std::optional<JobSnapshot> snapshot(const std::string& id, std::size_t since = 0) const;

    // Stops the job if it is running, deletes its file and forgets it.
    bool remove(const std::string& id);

private:
    struct Job;
    static void run(Job& job, const EngineFactory& factory);
    static void stop(Job& job);

    EngineFactory factory_;
    std::size_t maxJobs_;
    mutable std::mutex mutex_;
    std::map<std::string, std::shared_ptr<Job>> jobs_;
};

}  // namespace uavsd
