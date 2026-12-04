#!/usr/bin/env python3
"""Apply opt-in ALIEN driver-path workarounds to pinned upstream engines."""
import sys
from pathlib import Path
kind, root = sys.argv[1], Path(sys.argv[2])
def change(path, old, new):
    p = root / path
    text = p.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected upstream context: {path}: {old[:80]}")
    p.write_text(text.replace(old, new, 1))
if kind == "dxvk":
    change("src/dxgi/dxgi_adapter.cpp", "    pVideoMemoryInfo->CurrentReservation = m_memReservation[segmentId];",
r'''    pVideoMemoryInfo->CurrentReservation = m_memReservation[segmentId];
    // UMA: a reservation cannot safely be advertised beyond the remaining
    // live budget. Keep usage and budget truthful; do not invent VRAM.
    const char* alien = std::getenv("ALIEN_GTA6_COMPAT");
    if (alien && std::strcmp(alien, "1") == 0 && m_adapter->isUnifiedMemoryArchitecture()) {
      const UINT64 remaining = pVideoMemoryInfo->Budget > pVideoMemoryInfo->CurrentUsage
        ? pVideoMemoryInfo->Budget - pVideoMemoryInfo->CurrentUsage : 0;
      if (pVideoMemoryInfo->AvailableForReservation > remaining)
        pVideoMemoryInfo->AvailableForReservation = remaining;
    }''')
    change("src/dxgi/dxgi_swapchain.cpp", "#include <d3d12.h>", "#include <d3d12.h>\n#include <cstdlib>\n#include <cstring>")
    change("src/dxgi/dxgi_swapchain.cpp",
r'''      hr = m_presenter->Present(SyncInterval, PresentFlags, pPresentParameters);
    }

    if (PresentFlags & DXGI_PRESENT_TEST)''',
r'''      hr = m_presenter->Present(SyncInterval, PresentFlags, pPresentParameters);
    } else {
      // The original path returns S_OK and advances frame statistics even
      // though no presenter was invoked. Under ALIEN, report occlusion instead.
      const char* alien = std::getenv("ALIEN_GTA6_COMPAT");
      if (alien && std::strcmp(alien, "1") == 0 && m_is_d3d12)
        return DXGI_STATUS_OCCLUDED;
    }

    if (PresentFlags & DXGI_PRESENT_TEST)''')
elif kind == "vkd3d":
    change("libs/vkd3d/device.c", "    vkd3d_instance_deduce_config_flags_from_environment();\n    vkd3d_instance_apply_global_shader_quirks();",
r'''    vkd3d_instance_deduce_config_flags_from_environment();
    {
        char alien[8] = {0};
        vkd3d_get_env_var("ALIEN_GTA6_COMPAT", alien, sizeof(alien));
        if (!strcmp(alien, "1"))
        {
            /* Prefer the maintained descriptor-buffer path on this experimental
             * mobile profile. Do not expose unsupported descriptor features. */
            vkd3d_config_flag_global_add(VKD3D_CONFIG_FLAG(NO_DESCRIPTOR_HEAP));
            INFO("ALIEN: using non-heap descriptor backend.\n");
        }
    }
    vkd3d_instance_apply_global_shader_quirks();''')
    change("libs/vkd3d/device.c", "        if ((*supported = has_extension(extensions, count, extension_name, minimum_spec_version)))",
r'''        /* Avoid identifier-only shader cache hits on the opt-in mobile path.
         * The full SPIR-V/module path stays subject to real Vulkan validation. */
        if (!strcmp(extension_name, VK_EXT_SHADER_MODULE_IDENTIFIER_EXTENSION_NAME))
        {
            char alien[8] = {0};
            vkd3d_get_env_var("ALIEN_GTA6_COMPAT", alien, sizeof(alien));
            if (!strcmp(alien, "1"))
            {
                *supported = false;
                INFO("ALIEN: shader module identifier extension disabled.\n");
                continue;
            }
        }

        if ((*supported = has_extension(extensions, count, extension_name, minimum_spec_version)))''')
    change("libs/vkd3d/state.c",
r'''    if (vr < 0)
    {
        ERR("Failed to create Vulkan compute pipeline, hr %#x.\n", (int)hr);''',
r'''    if (vr != VK_SUCCESS || state->compute.vk_pipeline == VK_NULL_HANDLE)
    {
        ERR("ALIEN diagnostics: compute pipeline result %d, flags %#"PRIx64", hr %#x.\n",
                (int)vr, (uint64_t)flags2.flags, (int)hr);''')
    change("libs/vkd3d/state.c",
r'''        return hresult_from_vk_result(vr);
    }

    if (feedback_info.pipelineStageCreationFeedbackCount)
        vkd3d_report_pipeline_creation_feedback_results(&feedback_info);

    return S_OK;
}

static HRESULT d3d12_pipeline_state_init_compute''',
r'''        return vr < 0 ? hresult_from_vk_result(vr) : E_FAIL;
    }

    if (feedback_info.pipelineStageCreationFeedbackCount)
        vkd3d_report_pipeline_creation_feedback_results(&feedback_info);

    return S_OK;
}

static HRESULT d3d12_pipeline_state_init_compute''')
    change("libs/vkd3d/state.c",
r'''    if (vr < 0)
    {
        ERR("Failed to create Vulkan graphics pipeline, vr %d.\n", vr);
        d3d12_pipeline_state_log_graphics_state(state);''',
r'''    if (vr != VK_SUCCESS || vk_pipeline == VK_NULL_HANDLE)
    {
        ERR("ALIEN diagnostics: graphics pipeline result %d, flags %#"PRIx64", stages %u.\n",
                (int)vr, (uint64_t)flags2.flags, pipeline_desc.stageCount);
        d3d12_pipeline_state_log_graphics_state(state);''')
else:
    raise SystemExit("unknown engine")
print("ALIEN source patches applied:", kind)
