#!/usr/bin/env python3
"""IRON FIST V4: reduce fallback PSO lookup and retained-object overhead."""
import json
import sys
from pathlib import Path

EDITS = json.loads("[[\"libs/vkd3d/vkd3d_private.h\",\"    struct list compiled_fallback_pipelines;\\n\",\"    struct list compiled_fallback_pipelines;\\n    /* Published entries are immutable and live until PSO destruction. */\\n    struct vkd3d_compiled_pipeline *alien_recent_fallback;\\n\"],[\"libs/vkd3d/state.c\",\"    list_init(&graphics->compiled_fallback_pipelines);\\n\",\"    list_init(&graphics->compiled_fallback_pipelines);\\n    graphics->alien_recent_fallback = NULL;\\n\"],[\"libs/vkd3d/state.c\",\"    const struct d3d12_graphics_pipeline_state *graphics = &state->graphics;\\n    struct vkd3d_compiled_pipeline *current;\\n    VkPipeline vk_pipeline = VK_NULL_HANDLE;\\n\\n    rwlock_lock_read(&state->lock);\",\"    struct d3d12_graphics_pipeline_state *graphics = &state->graphics;\\n    struct vkd3d_compiled_pipeline *current;\\n    VkPipeline vk_pipeline = VK_NULL_HANDLE;\\n\\n    /* Acquire pairs with publication. The owning PSO keeps the entry alive. */\\n    current = __atomic_load_n(&graphics->alien_recent_fallback, __ATOMIC_ACQUIRE);\\n    if (current && !memcmp(&current->key, key, sizeof(*key)))\\n    {\\n        *dynamic_state_flags = current->dynamic_state_flags;\\n        return current->vk_pipeline;\\n    }\\n\\n    rwlock_lock_read(&state->lock);\"],[\"libs/vkd3d/state.c\",\"            vk_pipeline = current->vk_pipeline;\\n            *dynamic_state_flags = current->dynamic_state_flags;\\n            break;\",\"            vk_pipeline = current->vk_pipeline;\\n            *dynamic_state_flags = current->dynamic_state_flags;\\n            __atomic_store_n(&graphics->alien_recent_fallback, current, __ATOMIC_RELEASE);\\n            break;\"],[\"libs/vkd3d/state.c\",\"    if (compiled_pipeline)\\n        list_add_tail(&graphics->compiled_fallback_pipelines, &compiled_pipeline->entry);\",\"    if (compiled_pipeline)\\n    {\\n        list_add_tail(&graphics->compiled_fallback_pipelines, &compiled_pipeline->entry);\\n        __atomic_store_n(&graphics->alien_recent_fallback, compiled_pipeline, __ATOMIC_RELEASE);\\n    }\"],[\"libs/vkd3d/command.c\",\"    if (!vkd3d_array_reserve((void **)&allocator->pipelines, &allocator->pipelines_size,\\n            allocator->pipelines_count + 1, sizeof(*allocator->pipelines)))\",\"    /* The allocator retains all recorded PSOs until reset. Repeated references\\n     * to an already-retained PSO add no lifetime protection. Bound the search\\n     * to eight recent entries so unique-PSO workloads do not become quadratic. */\\n    size_t i, floor = allocator->pipelines_count > 8 ? allocator->pipelines_count - 8 : 0;\\n    for (i = allocator->pipelines_count; i > floor; --i)\\n        if (allocator->pipelines[i - 1] == state)\\n            return;\\n\\n    if (!vkd3d_array_reserve((void **)&allocator->pipelines, &allocator->pipelines_size,\\n            allocator->pipelines_count + 1, sizeof(*allocator->pipelines)))\"],[\"libs/vkd3d/command.c\",\"    for (i = 0; i < allocator->descriptor_heaps_count; i++)\\n        if (heap == allocator->descriptor_heaps[i])\\n            return;\",\"    /* Recently encountered heaps tend to be at the end of this array. */\\n    for (i = allocator->descriptor_heaps_count; i > 0; --i)\\n        if (heap == allocator->descriptor_heaps[i - 1])\\n            return;\"]]")

def apply(root):
    pending = {}
    for rel, old, new in EDITS:
        path = root / rel
        source = pending.get(path)
        if source is None:
            source = path.read_text(encoding="utf-8")
        if source.count(old) != 1:
            raise SystemExit(f"Unexpected source context: {rel}: {old[:80]}")
        pending[path] = source.replace(old, new, 1)
    for path, source in pending.items():
        path.write_text(source, encoding="utf-8", newline="\n")
    print("IRON FIST V4: recent PSO fast path and allocator retention optimization")

if __name__ == "__main__":
    apply(Path(sys.argv[1]))
