#pragma once
#include <vulkan/vulkan.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include <unistd.h>
#include <cstdlib>

namespace alien_cache {
constexpr size_t MAX_BYTES = 16u * 1024u * 1024u;
inline bool matches(const std::vector<uint8_t>& data, const VkPhysicalDeviceProperties& p) {
    if (data.size() < 32 || data.size() > MAX_BYTES) return false;
    uint32_t fields[4];
    std::memcpy(fields, data.data(), sizeof(fields));
    return fields[0] >= 32 && fields[0] <= data.size() &&
        fields[1] == VK_PIPELINE_CACHE_HEADER_VERSION_ONE &&
        fields[2] == p.vendorID && fields[3] == p.deviceID &&
        std::memcmp(data.data() + 16, p.pipelineCacheUUID, VK_UUID_SIZE) == 0;
}
inline std::string filename(const std::string& dir, const VkPhysicalDeviceProperties& p) {
    char prefix[80];
    std::snprintf(prefix, sizeof(prefix), "/alien-renderer-%08x-%08x-%08x-",
                  p.vendorID, p.deviceID, p.driverVersion);
    std::string result = dir + prefix;
    for (uint8_t byte : p.pipelineCacheUUID) {
        char pair[3]; std::snprintf(pair, sizeof(pair), "%02x", unsigned(byte));
        result += pair;
    }
    return result + ".bin";
}
inline std::vector<uint8_t> load(const std::string& path, const VkPhysicalDeviceProperties& p) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in) return {};
    const auto size = in.tellg();
    if (size < 32 || size > static_cast<std::streamoff>(MAX_BYTES)) return {};
    std::vector<uint8_t> data(static_cast<size_t>(size));
    in.seekg(0);
    if (!in.read(reinterpret_cast<char*>(data.data()), data.size()) || !matches(data,p)) return {};
    return data;
}
inline bool save(const std::string& path, const std::vector<uint8_t>& data) {
    if (data.size() < 32 || data.size() > MAX_BYTES) return false;
    std::string temp = path + ".XXXXXX";
    std::vector<char> name(temp.begin(), temp.end());
    name.push_back(0);
    int fd = mkstemp(name.data());
    if (fd < 0) return false;
    FILE* file = fdopen(fd, "wb");
    if (!file) { close(fd); unlink(name.data()); return false; }
    bool ok = std::fwrite(data.data(),1,data.size(),file) == data.size();
    if (std::fflush(file) != 0) ok = false;
    if (ok && fsync(fd) != 0) ok = false;
    if (std::fclose(file) != 0) ok = false;
    if (ok) ok = std::rename(name.data(),path.c_str()) == 0;
    if (!ok) unlink(name.data());
    return ok;
}
}
