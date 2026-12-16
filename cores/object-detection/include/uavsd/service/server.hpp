#pragma once

#include <mutex>

#include "uavsd/client/protocol.hpp"
#include "uavsd/engines/detection_engine.hpp"

namespace httplib {
class Server;
}

namespace uavsd {

// Adds the service routes (protocol.hpp) to an HTTP server. The engine is called under the mutex.
void mountDetectionRoutes(httplib::Server& server, DetectionEngine& engine, std::mutex& lock,
                          protocol::ServiceInfo info);

}
