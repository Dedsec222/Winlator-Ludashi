#!/usr/bin/env python3
"""V2 opt-in compatibility switches and bounded graphics diagnostics."""
import sys
from pathlib import Path
kind,root=sys.argv[1],Path(sys.argv[2])
def change(path,old,new,count=1):
    p=root/path
    s=p.read_text()
    if s.count(old)!=count: raise SystemExit(f"Unexpected {path}: {old[:100]} ({s.count(old)})")
    p.write_text(s.replace(old,new))
if kind=="dxvk":
    p="src/dxgi/dxgi_swapchain.cpp"
    change(p,"#include <cstring>","#include <cstring>\n#include <atomic>")
    change(p,"    std::lock_guard<dxvk::recursive_mutex> lockWin(m_lockWindow);\n    HRESULT hr = S_OK;",
r'''    const char* traceEnv = std::getenv("ALIEN_RENDER_RECOVERY");
    const bool alienTrace = traceEnv && std::strcmp(traceEnv, "1") == 0 && m_is_d3d12;
    static std::atomic<uint64_t> sequence { 0 };
    const uint64_t id = alienTrace ? ++sequence : 0;
    const bool sample = id && !(id & (id - 1));
    const auto begin = dxvk::high_resolution_clock::now();
    if (sample) Logger::info(str::format("ALIEN DXGI begin #", id, " interval=", SyncInterval, " flags=", PresentFlags));
    std::lock_guard<dxvk::recursive_mutex> lockWin(m_lockWindow);
    HRESULT hr = S_OK;''')
    change(p,"      hr = m_presenter->Present(SyncInterval, PresentFlags, pPresentParameters);",
r'''      if (sample) Logger::info(str::format("ALIEN DXGI presenter enter #", id));
      hr = m_presenter->Present(SyncInterval, PresentFlags, pPresentParameters);
      if (alienTrace && (sample || FAILED(hr))) {
        const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
          dxvk::high_resolution_clock::now() - begin).count();
        Logger::info(str::format("ALIEN DXGI presenter end #", id, " hr=", hr, " ms=", elapsed));
      }''')
    change(p,'      if (alien && std::strcmp(alien, "1") == 0 && m_is_d3d12)\n        return DXGI_STATUS_OCCLUDED;',
r'''      if ((alienTrace || (alien && std::strcmp(alien, "1") == 0)) && m_is_d3d12) {
        if (sample) Logger::warn("ALIEN DXGI: invalid window, no frame submitted");
        return DXGI_STATUS_OCCLUDED;
      }''')
elif kind=="vkd3d":
    p="libs/vkd3d/device.c"
    change(p,'            vkd3d_config_flag_global_add(VKD3D_CONFIG_FLAG(NO_DESCRIPTOR_HEAP));\n            INFO("ALIEN: using non-heap descriptor backend.\\n");',
r'''            char heap[8] = {0};
            vkd3d_get_env_var("ALIEN_DESCRIPTOR_HEAP_NATIVE", heap, sizeof(heap));
            if (strcmp(heap, "1"))
            {
                vkd3d_config_flag_global_add(VKD3D_CONFIG_FLAG(NO_DESCRIPTOR_HEAP));
                INFO("ALIEN: using non-heap descriptor backend.\n");
            }''')
    change(p,"        /* Avoid identifier-only shader cache hits on the opt-in mobile path.",
r'''        /* Optional monolithic PSO path: isolate GPL linking without fabricating support. */
        if (!strcmp(extension_name, VK_EXT_GRAPHICS_PIPELINE_LIBRARY_EXTENSION_NAME))
        {
            char monolithic[8] = {0};
            vkd3d_get_env_var("ALIEN_MONOLITHIC_PSO", monolithic, sizeof(monolithic));
            if (!strcmp(monolithic, "1"))
            {
                *supported = false;
                INFO("ALIEN: graphics pipeline library disabled by request.\n");
                continue;
            }
        }
        /* Avoid identifier-only shader cache hits on the opt-in mobile path.''')
    p="libs/vkd3d/state.c"
    # Preserve compile-required fallback. Trace only at real API boundaries.
    for line, label, count in [
        ("vr = VK_CALL(vkCreateGraphicsPipelines(device->vk_device, vk_cache, 1, &pipeline_desc, NULL, &vk_pipeline));","graphics",2),
        ("vr = VK_CALL(vkCreateComputePipelines(device->vk_device,\n            vk_cache, 1, &pipeline_info, NULL, &state->compute.vk_pipeline));","compute",1),
        ("vr = VK_CALL(vkCreateComputePipelines(device->vk_device,\n                vk_cache, 1, &pipeline_info, NULL, &state->compute.vk_pipeline));","compute fallback",1),
    ]:
        change(p,line,'{\n        char trace[8] = {0};\n        vkd3d_get_env_var("ALIEN_RENDER_RECOVERY", trace, sizeof(trace));\n        if (!strcmp(trace, "1")) INFO("ALIEN '+label+' PSO begin.\\n");\n        '+line+'\n        if (!strcmp(trace, "1")) INFO("ALIEN '+label+' PSO end result=%d.\\n", (int)vr);\n    }',count)
else: raise SystemExit("unknown engine")
print("ALIEN V2 patches applied",kind)
