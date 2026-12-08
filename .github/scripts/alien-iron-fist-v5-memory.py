#!/usr/bin/env python3
"""Turnip-only memory-pressure candidate, pinned to vkd3d-proton 3.2.
Fails closed if any upstream anchor changes. No active-resource eviction.
"""
import json
import subprocess
import sys
from pathlib import Path

PIN = "16ff748bd71a8662ac993fdf66f79370357608c4"
EDITS = json.loads("[[\"libs/vkd3d/device.c\",\"    device->scratch_pools[VKD3D_SCRATCH_POOL_KIND_INDIRECT_PREPROCESS].scratch_buffer_size =\\n            VKD3D_SCRATCH_BUFFER_COUNT_INDIRECT_PREPROCESS;\\n}\",\"    device->scratch_pools[VKD3D_SCRATCH_POOL_KIND_INDIRECT_PREPROCESS].scratch_buffer_size =\\n            VKD3D_SCRATCH_BUFFER_COUNT_INDIRECT_PREPROCESS;\\n\\n    /* ALIEN V5: limit only returned (idle) scratch buffers on Turnip.\\n     * Live command allocator resources retain their original lifetime. */\\n    if (device->device_info.vulkan_1_2_properties.driverID == VK_DRIVER_ID_MESA_TURNIP)\\n    {\\n        device->scratch_pools[VKD3D_SCRATCH_POOL_KIND_DEVICE_STORAGE].scratch_buffer_size = 16;\\n        device->scratch_pools[VKD3D_SCRATCH_POOL_KIND_INDIRECT_PREPROCESS].scratch_buffer_size = 32;\\n        device->scratch_pools[VKD3D_SCRATCH_POOL_KIND_UNIFORM_UPLOAD].scratch_buffer_size = 16;\\n    }\\n}\"],[\"libs/vkd3d/device.c\",\"        WARN(\\\"Too many scratch buffers in flight, cannot recycle kind %u.\\\\n\\\", kind);\",\"        if (device->device_info.vulkan_1_2_properties.driverID == VK_DRIVER_ID_MESA_TURNIP)\\n            TRACE(\\\"ALIEN V5: releasing uncached scratch buffer kind %u.\\\\n\\\", kind);\\n        else\\n            WARN(\\\"Too many scratch buffers in flight, cannot recycle kind %u.\\\\n\\\", kind);\"],[\"libs/vkd3d/memory.c\",\"    if (FAILED(hr = vkd3d_memory_chunk_create(device, allocator, &alloc_info, &object)))\\n        return hr;\\n\\n    allocator->chunks[allocator->chunks_count++] = *chunk = object;\",\"    hr = vkd3d_memory_chunk_create(device, allocator, &alloc_info, &object);\\n    /* ALIEN V5: retry a smaller, still VA-block-aligned chunk on Turnip OOM.\\n     * No live allocations are evicted, and non-OOM errors are propagated. */\\n    if (hr == E_OUTOFMEMORY &&\\n            device->device_info.vulkan_1_2_properties.driverID == VK_DRIVER_ID_MESA_TURNIP &&\\n            minimum_size <= alloc_info.memory_requirements.size / 2)\\n    {\\n        alloc_info.memory_requirements.size /= 2;\\n        INFO(\\\"ALIEN V5: retrying allocation with a smaller chunk (%\\\"PRIu64\\\" bytes).\\\\n\\\",\\n                alloc_info.memory_requirements.size);\\n        hr = vkd3d_memory_chunk_create(device, allocator, &alloc_info, &object);\\n    }\\n    if (FAILED(hr))\\n        return hr;\\n\\n    allocator->chunks[allocator->chunks_count++] = *chunk = object;\"]]")

def apply(root):
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise SystemExit("Wrong upstream source revision")
    pending = {}
    for rel, old, new in EDITS:
        path = root / rel
        source = pending.get(path, path.read_text(encoding="utf-8"))
        if source.count(old) != 1:
            raise SystemExit(f"Unexpected source context: {rel}")
        pending[path] = source.replace(old, new, 1)
    for path, source in pending.items():
        path.write_text(source, encoding="utf-8", newline="\n")
    print("IRON FIST V5: bounded idle scratch cache and smaller OOM retry")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
