// UAV defense web app: the operator UI and its backend. Detection runs in the detection service.
//   uavsd_web [--detector <url>] [--host 127.0.0.1] [--port 8310] [--web <dir>] [--max-upload-mb 2048]
#include <httplib.h>

#include <atomic>
#include <cctype>
#include <chrono>
#include <csignal>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <nlohmann/json.hpp>
#include <optional>
#include <random>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>

#include "uavsd/client/protocol.hpp"
#include "uavsd/client/remote_engine.hpp"
#include "uavsd/web/video_jobs.hpp"

namespace {

using nlohmann::json;

struct Options {
    std::string detector;
    std::string host = "127.0.0.1";
    int port = 8310;
    std::filesystem::path web = UAVSD_WEB_DIR;
    std::size_t maxUploadBytes = std::size_t{2048} * 1024 * 1024;
};

void printUsage(std::string_view program) {
    std::cerr << "Usage: " << program
              << " [--detector <url>] [--host <address>] [--port <port>] [--web <dir>] [--max-upload-mb <n>]\n"
              << "  --detector  detection service, default $UAVSD_DETECTION_URL or http://127.0.0.1:8300\n";
}

std::optional<Options> parseArgs(int argc, char** argv) {
    Options options;
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const bool hasValue = i + 1 < argc;
        if (arg == "--detector" && hasValue) {
            options.detector = argv[++i];
        } else if (arg == "--host" && hasValue) {
            options.host = argv[++i];
        } else if (arg == "--port" && hasValue) {
            options.port = std::atoi(argv[++i]);
        } else if (arg == "--web" && hasValue) {
            options.web = argv[++i];
        } else if (arg == "--max-upload-mb" && hasValue) {
            options.maxUploadBytes = static_cast<std::size_t>(std::atoll(argv[++i])) * 1024 * 1024;
        } else {
            return std::nullopt;
        }
    }
    if (options.detector.empty()) {
        const char* env = std::getenv("UAVSD_DETECTION_URL");
        options.detector = env != nullptr ? env : "http://127.0.0.1:8300";
    }
    return options;
}

void sendJson(httplib::Response& res, const json& body, int status = 200) {
    res.status = status;
    res.set_header("Cache-Control", "no-store");
    res.set_content(body.dump(), "application/json");
}

void sendError(httplib::Response& res, int status, const std::string& message) {
    sendJson(res, {{"error", message}}, status);
}

json toJson(const uavsd::Detection& d) {
    return {{"class_id", d.classId},
            {"class_name", d.className},
            {"confidence", d.confidence},
            {"bbox", {d.bbox.x, d.bbox.y, d.bbox.width, d.bbox.height}}};
}

json toJson(const uavsd::JobSnapshot& s, std::size_t since) {
    json results = json::array();
    for (const auto& frame : s.results) {
        json detections = json::array();
        for (const auto& d : frame.detections) {
            detections.push_back(toJson(d));
        }
        results.push_back({{"index", frame.index}, {"timestamp", frame.timestamp}, {"detections", detections}});
    }
    return {{"id", s.id},
            {"status", std::string(uavsd::toString(s.status))},
            {"error", s.error},
            {"video",
             {{"fps", s.video.fps},
              {"frame_count", s.video.frameCount},
              {"width", s.video.width},
              {"height", s.video.height}}},
            {"stride", s.stride},
            {"frames_read", s.framesRead},
            {"result_count", s.resultCount},
            {"avg_detect_ms", s.avgDetectMs},
            {"since", since},
            {"results", results}};
}

// Keeps a short, safe extension so the video decoder can guess the container.
std::string extensionOf(const std::string& name) {
    const std::string ext = std::filesystem::path(name).extension().string();
    if (ext.size() < 2 || ext.size() > 6) {
        return ".bin";
    }
    for (std::size_t i = 1; i < ext.size(); ++i) {
        if (std::isalnum(static_cast<unsigned char>(ext[i])) == 0) {
            return ".bin";
        }
    }
    return ext;
}

std::string uploadName() {
    static std::mt19937_64 generator{std::random_device{}()};
    static std::mutex lock;
    const std::lock_guard guard(lock);
    return "upload-" + std::to_string(generator());
}

std::atomic<httplib::Server*> runningServer{nullptr};

void onSignal(int /*signal*/) {
    if (auto* server = runningServer.load()) {
        server->stop();
    }
}

}  // namespace

int main(int argc, char** argv) {
    const auto options = parseArgs(argc, argv);
    if (!options) {
        printUsage(argv[0]);
        return EXIT_FAILURE;
    }
    if (!std::filesystem::is_regular_file(options->web / "index.html")) {
        std::cerr << "error: no index.html in " << options->web << " (set --web)\n";
        return EXIT_FAILURE;
    }

    const std::filesystem::path uploads =
        std::filesystem::temp_directory_path() / ("uavsd-web-" + uploadName());
    std::filesystem::create_directories(uploads);

    try {
        const std::string detector = options->detector;
        auto jobs = std::make_unique<uavsd::VideoJobs>(
            [detector] { return std::make_unique<uavsd::RemoteDetectionEngine>(detector, 95, 15000); });

        httplib::Server server;
        server.set_payload_max_length(options->maxUploadBytes);
        server.set_read_timeout(std::chrono::minutes(5));

        server.Get("/api/health", [&](const httplib::Request&, httplib::Response& res) {
            httplib::Client client(detector);
            client.set_connection_timeout(std::chrono::seconds(1));
            client.set_read_timeout(std::chrono::seconds(2));
            json body{{"status", "ok"}, {"detector", {{"url", detector}, {"reachable", false}}}};
            if (const auto r = client.Get(uavsd::protocol::kHealthPath); r && r->status == 200) {
                const auto info = uavsd::protocol::serviceInfoFromJson(r->body);
                body["detector"] = {{"url", detector},
                                    {"reachable", true},
                                    {"engine", info.engine},
                                    {"model", info.model},
                                    {"version", info.version}};
            }
            sendJson(res, body);
        });

        // One image: the body goes to the detection service as it is.
        server.Post("/api/detect", [&](const httplib::Request& req, httplib::Response& res) {
            if (req.body.empty()) {
                sendError(res, 400, "send the image as the request body");
                return;
            }
            httplib::Client client(detector);
            client.set_connection_timeout(std::chrono::seconds(2));
            client.set_read_timeout(std::chrono::seconds(30));
            const std::string type =
                req.has_header("Content-Type") ? req.get_header_value("Content-Type") : "application/octet-stream";
            const auto begin = std::chrono::steady_clock::now();
            const auto r = client.Post(uavsd::protocol::kDetectPath, req.body, type);
            if (!r) {
                sendError(res, 502, "detection service not reachable at " + detector + " (" +
                                        httplib::to_string(r.error()) + ")");
                return;
            }
            if (r->status != 200) {
                res.status = r->status == 400 ? 400 : 502;
                res.set_content(r->body, "application/json");
                return;
            }
            json body = json::parse(r->body);
            body["elapsed_ms"] =
                std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - begin).count();
            sendJson(res, body);
        });

        // One video: streamed to a temporary file, then analysed in the background.
        server.Post("/api/videos", [&](const httplib::Request& req, httplib::Response& res,
                                       const httplib::ContentReader& reader) {
            if (req.is_multipart_form_data()) {
                sendError(res, 400, "send the video as the request body, not as a form");
                return;
            }
            int stride = 1;
            if (req.has_param("stride")) {
                stride = std::atoi(req.get_param_value("stride").c_str());
            }
            const auto file = uploads / (uploadName() + extensionOf(req.get_param_value("name")));
            std::size_t received = 0;
            {
                std::ofstream out(file, std::ios::binary);
                reader([&](const char* data, std::size_t length) {
                    received += length;
                    out.write(data, static_cast<std::streamsize>(length));
                    return static_cast<bool>(out);
                });
            }
            if (received == 0) {
                std::filesystem::remove(file);
                sendError(res, 400, "the video is empty");
                return;
            }
            try {
                const std::string id = jobs->start(file, stride);
                sendJson(res, toJson(*jobs->snapshot(id), 0), 201);
            } catch (const std::invalid_argument&) {
                std::filesystem::remove(file);
                sendError(res, 415, "cannot read this video; try MP4 (H.264)");
            } catch (const std::runtime_error& error) {
                std::filesystem::remove(file);
                sendError(res, 429, error.what());
            }
        });

        server.Get(R"(/api/videos/([0-9a-f]+))", [&](const httplib::Request& req, httplib::Response& res) {
            std::size_t since = 0;
            if (req.has_param("since")) {
                since = static_cast<std::size_t>(std::atoll(req.get_param_value("since").c_str()));
            }
            const auto snapshot = jobs->snapshot(req.matches[1], since);
            if (!snapshot) {
                sendError(res, 404, "no such video");
                return;
            }
            sendJson(res, toJson(*snapshot, since));
        });

        server.Delete(R"(/api/videos/([0-9a-f]+))", [&](const httplib::Request& req, httplib::Response& res) {
            if (!jobs->remove(req.matches[1])) {
                sendError(res, 404, "no such video");
                return;
            }
            res.status = 204;
        });

        if (!server.set_mount_point("/", options->web.string())) {
            throw std::runtime_error("cannot serve " + options->web.string());
        }
        server.set_exception_handler([](const httplib::Request&, httplib::Response& res, std::exception_ptr error) {
            try {
                std::rethrow_exception(error);
            } catch (const std::exception& e) {
                sendError(res, 500, e.what());
            } catch (...) {
                sendError(res, 500, "unknown error");
            }
        });

        runningServer = &server;
        std::signal(SIGINT, onSignal);
        std::signal(SIGTERM, onSignal);
        std::cout << "UAV defense web: http://" << options->host << ':' << options->port << "  detector "
                  << detector << std::endl;
        const bool listened = server.listen(options->host, options->port);
        runningServer = nullptr;
        jobs.reset();  // stops running videos and deletes their files
        if (!listened) {
            throw std::runtime_error("cannot listen on " + options->host + ":" + std::to_string(options->port));
        }
    } catch (const std::exception& error) {
        std::cerr << "error: " << error.what() << '\n';
        std::error_code ignored;
        std::filesystem::remove_all(uploads, ignored);
        return EXIT_FAILURE;
    }
    std::error_code ignored;
    std::filesystem::remove_all(uploads, ignored);
    return EXIT_SUCCESS;
}
