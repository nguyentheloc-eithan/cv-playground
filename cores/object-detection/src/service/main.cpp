// Detection service: the engine behind HTTP, on its own port.
//   uavsd_detection_service [--config configs/engine.yaml] [--host H] [--port P] [--device cpu|coreml|cuda:N]
// Run it from cores/object-detection so the relative model path in the config resolves.
#include <httplib.h>
#include <yaml-cpp/yaml.h>

#include <cstdlib>
#include <exception>
#include <filesystem>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <string>
#include <string_view>

#include "uavsd/config/engine_config.hpp"
#include "uavsd/engines/registry.hpp"
#include "uavsd/service/server.hpp"

int main(int argc, char** argv) {
    std::filesystem::path config = "configs/engine.yaml";
    std::string host;
    std::string device;
    int port = 0;
    for (int i = 1; i < argc; ++i) {
        const std::string_view arg = argv[i];
        const bool hasValue = i + 1 < argc;
        if (arg == "--config" && hasValue) {
            config = argv[++i];
        } else if (arg == "--host" && hasValue) {
            host = argv[++i];
        } else if (arg == "--port" && hasValue) {
            port = std::atoi(argv[++i]);
        } else if (arg == "--device" && hasValue) {
            device = argv[++i];
        } else {
            std::cerr << "Usage: " << argv[0]
                      << " [--config <yaml>] [--host <address>] [--port <port>] [--device cpu|coreml|cuda:N]\n";
            return EXIT_FAILURE;
        }
    }

    try {
        uavsd::EngineConfig engineConfig = uavsd::loadEngineConfig(config);
        if (!device.empty()) {
            engineConfig.device = device;
        }
        const YAML::Node root = YAML::LoadFile(config.string());
        if (const auto service = root["service"]) {
            if (host.empty() && service["host"]) {
                host = service["host"].as<std::string>();
            }
            if (port == 0 && service["port"]) {
                port = service["port"].as<int>();
            }
        }
        if (host.empty()) {
            host = "127.0.0.1";
        }
        if (port == 0) {
            port = 8300;
        }

        auto engine = uavsd::createEngine(engineConfig);
        engine->load(engineConfig.weights);
        engine->warmup();

        std::mutex lock;
        httplib::Server server;
        uavsd::mountDetectionRoutes(server, *engine, lock,
                                    {std::string(engine->name()), engineConfig.weights.filename().string(),
                                     UAVSD_VERSION});
        std::cout << "Detection service " << UAVSD_VERSION << ": http://" << host << ':' << port << " model "
                  << engineConfig.weights.filename().string() << " on " << engineConfig.device << std::endl;
        if (!server.listen(host, port)) {
            throw std::runtime_error("cannot listen on " + host + ":" + std::to_string(port));
        }
        engine->close();
    } catch (const std::exception& error) {
        std::cerr << "error: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
