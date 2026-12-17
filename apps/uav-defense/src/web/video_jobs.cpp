#include "uavsd/web/video_jobs.hpp"

#include <atomic>
#include <chrono>
#include <exception>
#include <random>
#include <sstream>
#include <stdexcept>
#include <system_error>
#include <thread>
#include <utility>

#include "uavsd/inference/frame_source.hpp"

namespace uavsd {

struct VideoJobs::Job {
    std::string id;
    std::filesystem::path file;
    int stride = 1;
    VideoInfo video;
    std::chrono::steady_clock::time_point created = std::chrono::steady_clock::now();
    std::atomic<bool> cancel{false};
    std::thread worker;

    mutable std::mutex mutex;  // guards the fields below
    JobStatus status = JobStatus::Running;
    std::string error;
    std::int64_t framesRead = 0;
    double detectMsTotal = 0.0;
    std::vector<FrameDetections> results;
};

namespace {

std::string randomId() {
    static std::mutex lock;
    static std::mt19937_64 generator{std::random_device{}()};
    const std::lock_guard guard(lock);
    std::ostringstream out;
    out << std::hex << generator();
    return out.str();
}

}  // namespace

std::string_view toString(JobStatus status) {
    switch (status) {
        case JobStatus::Running:
            return "running";
        case JobStatus::Done:
            return "done";
        case JobStatus::Failed:
            return "failed";
        case JobStatus::Cancelled:
            return "cancelled";
    }
    return "unknown";
}

VideoJobs::VideoJobs(EngineFactory factory, std::size_t maxJobs)
    : factory_(std::move(factory)), maxJobs_(maxJobs == 0 ? 1 : maxJobs) {}

VideoJobs::~VideoJobs() {
    std::map<std::string, std::shared_ptr<Job>> jobs;
    {
        const std::lock_guard guard(mutex_);
        jobs.swap(jobs_);
    }
    for (auto& [id, job] : jobs) {
        stop(*job);
    }
}

std::string VideoJobs::start(const std::filesystem::path& video, int stride) {
    auto job = std::make_shared<Job>();
    job->file = video;
    job->stride = stride < 1 ? 1 : stride;
    try {
        const FrameSource source(video.string());
        const cv::Size size = source.frameSize();
        job->video = {source.fps(), source.frameCount(), size.width, size.height};
    } catch (const std::exception&) {
        throw std::invalid_argument("not a video that can be read");
    }

    std::shared_ptr<Job> evicted;
    {
        const std::lock_guard guard(mutex_);
        if (jobs_.size() >= maxJobs_) {
            // make room by dropping the oldest finished video
            auto oldest = jobs_.end();
            for (auto it = jobs_.begin(); it != jobs_.end(); ++it) {
                const std::lock_guard jobGuard(it->second->mutex);
                if (it->second->status != JobStatus::Running &&
                    (oldest == jobs_.end() || it->second->created < oldest->second->created)) {
                    oldest = it;
                }
            }
            if (oldest == jobs_.end()) {
                throw std::runtime_error("too many videos are being analysed; wait or stop one");
            }
            evicted = oldest->second;
            jobs_.erase(oldest);
        }
        do {
            job->id = randomId();
        } while (jobs_.contains(job->id));
        jobs_[job->id] = job;
        // the job outlives its worker: every path that drops a job joins the worker first (stop)
        job->worker = std::thread([raw = job.get(), factory = factory_] { run(*raw, factory); });
    }
    if (evicted) {
        stop(*evicted);
    }
    return job->id;
}

void VideoJobs::run(Job& job, const EngineFactory& factory) {
    try {
        auto engine = factory();
        engine->load({});
        FrameSource source(job.file.string());
        Frame frame;
        while (!job.cancel && source.read(frame)) {
            const bool analyse = frame.index % job.stride == 0;
            FrameDetections result{frame.index, frame.timestamp, {}};
            double elapsedMs = 0.0;
            if (analyse) {
                const auto begin = std::chrono::steady_clock::now();
                result.detections = engine->detect(frame.image, frame.index, frame.timestamp);
                elapsedMs = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - begin).count();
            }
            const std::lock_guard guard(job.mutex);
            job.framesRead = frame.index + 1;
            if (analyse) {
                job.results.push_back(std::move(result));
                job.detectMsTotal += elapsedMs;
            }
        }
        engine->close();
        const std::lock_guard guard(job.mutex);
        job.status = job.cancel ? JobStatus::Cancelled : JobStatus::Done;
    } catch (const std::exception& error) {
        const std::lock_guard guard(job.mutex);
        job.status = JobStatus::Failed;
        job.error = error.what();
    }
    std::error_code ignored;
    std::filesystem::remove(job.file, ignored);  // only the results are kept
}

void VideoJobs::stop(Job& job) {
    job.cancel = true;
    if (job.worker.joinable()) {
        job.worker.join();
    }
    std::error_code ignored;
    std::filesystem::remove(job.file, ignored);
}

std::optional<JobSnapshot> VideoJobs::snapshot(const std::string& id, std::size_t since) const {
    std::shared_ptr<Job> job;
    {
        const std::lock_guard guard(mutex_);
        const auto it = jobs_.find(id);
        if (it == jobs_.end()) {
            return std::nullopt;
        }
        job = it->second;
    }
    JobSnapshot snapshot;
    snapshot.id = job->id;
    snapshot.video = job->video;
    snapshot.stride = job->stride;
    const std::lock_guard guard(job->mutex);
    snapshot.status = job->status;
    snapshot.error = job->error;
    snapshot.framesRead = job->framesRead;
    snapshot.resultCount = job->results.size();
    snapshot.avgDetectMs =
        job->results.empty() ? 0.0 : job->detectMsTotal / static_cast<double>(job->results.size());
    if (since < job->results.size()) {
        snapshot.results.assign(job->results.begin() + static_cast<std::ptrdiff_t>(since), job->results.end());
    }
    return snapshot;
}

bool VideoJobs::remove(const std::string& id) {
    std::shared_ptr<Job> job;
    {
        const std::lock_guard guard(mutex_);
        const auto it = jobs_.find(id);
        if (it == jobs_.end()) {
            return false;
        }
        job = it->second;
        jobs_.erase(it);
    }
    stop(*job);
    return true;
}

}  // namespace uavsd
