#include "dxgi_versioned_state.h"
#include <cassert>
#include <thread>
#include <vector>

struct CountingMutex {
  static inline std::atomic<unsigned> locks{0};
  std::mutex mutex;
  void lock() { mutex.lock(); ++locks; }
  void unlock() { mutex.unlock(); }
};
struct State { uint32_t Serial=0, x=0, y=0; };
int main() {
  dxvk::DxgiVersionedState<State,CountingMutex> state;
  State out{};
  for (int i=0;i<100000;++i) assert(!state.readIfChanged(0,out));
  assert(CountingMutex::locks==0);
  state.update([](State& s){s.x=1;s.y=3;});
  assert(state.readIfChanged(0,out) && out.Serial==1 && out.x==1 && out.y==3);
  unsigned before=CountingMutex::locks;
  for(int i=0;i<100000;++i) assert(!state.readIfChanged(1,out));
  assert(CountingMutex::locks==before);
  std::atomic<bool> done{false};
  std::thread writer([&]{for(unsigned i=2;i<=20000;++i) state.update([&](State& s){s.x=i;s.y=i*3;});done.store(true,std::memory_order_release);});
  std::vector<std::thread> readers;
  for(int i=0;i<4;++i) readers.emplace_back([&]{State s{};do {if(state.readIfChanged(s.Serial,s)){assert(s.Serial==s.x);assert(s.y==s.x*3);}}while(!done.load(std::memory_order_acquire));state.readIfChanged(s.Serial,s);assert(s.Serial==20000 && s.y==60000);});
  writer.join();for(auto& t:readers)t.join();
  auto final=state.read();assert(final.Serial==20000 && final.x==20000);
}
