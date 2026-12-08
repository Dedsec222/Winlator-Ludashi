#!/usr/bin/env python3
"""V5.4: bounded duplicate retention and first-allocation-failure diagnostics.
Apply after original V5 memory patch, not V5.2.
"""
import json
import subprocess
import sys
from pathlib import Path
PIN = "16ff748bd71a8662ac993fdf66f79370357608c4"
EDITS = json.loads("[[\"libs/vkd3d/command.c\",\"    if (!vkd3d_array_reserve((void **)&allocator->pipelines, &allocator->pipelines_size,\\n            allocator->pipelines_count + 1, sizeof(*allocator->pipelines)))\",\"    /* ALIEN V5.4: avoid duplicate references to recently retained PSOs.\\n     * Each retained PSO stays alive until allocator reset. */\\n    size_t i, floor = allocator->pipelines_count > 8 ? allocator->pipelines_count - 8 : 0;\\n    for (i = allocator->pipelines_count; i > floor; --i)\\n        if (allocator->pipelines[i - 1] == state)\\n            return;\\n\\n    if (!vkd3d_array_reserve((void **)&allocator->pipelines, &allocator->pipelines_size,\\n            allocator->pipelines_count + 1, sizeof(*allocator->pipelines)))\"],[\"libs/vkd3d/command.c\",\"    for (i = 0; i < allocator->descriptor_heaps_count; i++)\\n        if (heap == allocator->descriptor_heaps[i])\\n            return;\",\"    for (i = allocator->descriptor_heaps_count; i > 0; i--)\\n        if (heap == allocator->descriptor_heaps[i - 1])\\n            return;\"],[\"libs/vkd3d/command.c\",\"    vkd3d_array_reserve((void **)&pool->recycled.command_buffers, &pool->recycled.command_buffers_size,\\n            pool->recycled.command_buffer_count + pool->pending.command_buffer_count,\\n            sizeof(*pool->recycled.command_buffers));\",\"    if (!vkd3d_array_reserve((void **)&pool->recycled.command_buffers, &pool->recycled.command_buffers_size,\\n            pool->recycled.command_buffer_count + pool->pending.command_buffer_count,\\n            sizeof(*pool->recycled.command_buffers)))\\n    {\\n        ERR(\\\"ALIEN V5.4: command buffer recycle allocation failed.\\\\n\\\");\\n        return E_OUTOFMEMORY;\\n    }\"],[\"libs/vkd3d/memory.c\",\"    if (FAILED(hr))\\n        return hr;\\n\\n    if (!vkd3d_is_imported_allocation(info))\",\"    if (FAILED(hr))\\n    {\\n        if (hr == E_OUTOFMEMORY)\\n        {\\n            static uint32_t alien_reported_oom;\\n            if (!vkd3d_atomic_uint32_exchange_explicit(&alien_reported_oom, 1, vkd3d_memory_order_relaxed))\\n            {\\n                WARN(\\\"ALIEN V5.4: allocation failed (%\\\"PRIu64\\\" bytes, suballocate %u).\\\\n\\\",\\n                        info->memory_requirements.size, (unsigned int)suballocate);\\n                vkd3d_report_memory_budget(device);\\n            }\\n        }\\n        return hr;\\n    }\\n\\n    if (!vkd3d_is_imported_allocation(info))\"]]")
def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Unexpected upstream revision")
    pending = {}
    for rel, old, new in EDITS:
        p = root / rel
        s = pending.get(p)
        if s is None:
            s = p.read_text(encoding="utf-8")
        if s.count(old) != 1:
            raise SystemExit("Unexpected source anchor: " + rel)
        pending[p] = s.replace(old, new, 1)
    for p, s in pending.items():
        p.write_text(s, encoding="utf-8", newline="\n")
    print("V5.4: PSO retention and OOM guard; original pool recycling preserved")
if __name__ == "__main__":
    apply(Path(sys.argv[1]))
