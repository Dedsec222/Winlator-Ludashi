#include "AlienRendererCache.h"
#include <cassert>
#include <cstdlib>
int main() {
    VkPhysicalDeviceProperties p{};
    p.vendorID=0x5143; p.deviceID=0x830; p.driverVersion=1;
    p.pipelineCacheUUID[0]=42;
    std::vector<uint8_t> valid(64,0);
    uint32_t fields[]={32,VK_PIPELINE_CACHE_HEADER_VERSION_ONE,p.vendorID,p.deviceID};
    std::memcpy(valid.data(),fields,16);
    std::memcpy(valid.data()+16,p.pipelineCacheUUID,VK_UUID_SIZE);
    assert(alien_cache::matches(valid,p));
    auto truncated=valid; truncated.resize(31);
    assert(!alien_cache::matches(truncated,p));
    auto wrong=p; wrong.pipelineCacheUUID[0]++;
    assert(!alien_cache::matches(valid,wrong));
    assert(alien_cache::filename("/tmp",p)!=alien_cache::filename("/tmp",wrong));
    auto newer=p; newer.driverVersion++;
    assert(alien_cache::filename("/tmp",p)!=alien_cache::filename("/tmp",newer));
    char dir[]="/tmp/alien-cache-test-XXXXXX";
    assert(mkdtemp(dir));
    auto path=alien_cache::filename(dir,p);
    assert(alien_cache::load(path,p).empty());
    assert(alien_cache::save(path,valid));
    assert(alien_cache::load(path,p)==valid);
    assert(alien_cache::load(path,wrong).empty());
    assert(!alien_cache::save(path,truncated));
    assert(alien_cache::load(path,p)==valid);
    valid[33]=9;
    assert(alien_cache::save(path,valid));
    assert(alien_cache::load(path,p)==valid);
    unlink(path.c_str()); rmdir(dir);
}
