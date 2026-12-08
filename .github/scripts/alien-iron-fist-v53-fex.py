#!/usr/bin/env python3
"""IRON FIST V5.3: reclaim FEX block-link arenas at their existing lifetime boundaries."""
import json
import sys
from pathlib import Path
EDITS = json.loads("[[\"FEXCore/Source/Interface/Core/LookupCache.h\",\"  GuestToHostMap();\\n\",\"  GuestToHostMap();\\n  ~GuestToHostMap();\\n\"],[\"FEXCore/Source/Interface/Core/LookupCache.cpp\",\"LookupCache::LookupCache(FEXCore::Context::ContextImpl* CTX)\",\"GuestToHostMap::~GuestToHostMap() {\\n  // CodeBuffer owns the map; no readers survive its destruction.\\n  BlockLinks_pma->delete_object(BlockLinks);\\n  BlockLinks_mbr.release();\\n}\\n\\nLookupCache::LookupCache(FEXCore::Context::ContextImpl* CTX)\"],[\"FEXCore/Source/Interface/Core/LookupCache.cpp\",\"  // Allocate a new pointer from the BlockLinks pma again.\\n  BlockLinks = BlockLinks_pma->new_object<BlockLinksMapType>();\",\"  // The write lock excludes map readers. Destroy before releasing the arena.\\n  BlockLinks_pma->delete_object(BlockLinks);\\n  BlockLinks_mbr.release();\\n  BlockLinks = BlockLinks_pma->new_object<BlockLinksMapType>();\"],[\"FEXCore/Source/Interface/Core/LookupCache.cpp\",\"  FEXCore::Allocator::VirtualDontNeed(reinterpret_cast<void*>(PagePointer), TotalCacheSize, false);\\n\\n  // TODO: Rename this member to avoid confusion with code caching\",\"  FEXCore::Allocator::VirtualDontNeed(reinterpret_cast<void*>(PagePointer), TotalCacheSize, false);\\n  AllocateOffset = 0;\\n\\n  // TODO: Rename this member to avoid confusion with code caching\"],[\"FEXCore/include/FEXCore/fextl/memory_resource.h\",\"      Buffers.clear();\\n\\n      CurrentBufferRemaining = 0;\",\"      Buffers.clear();\\n\\n      CurrentBuffer = nullptr;\\n      CurrentBufferRemaining = 0;\"]]")
def apply(root):
    pending = {}
    for rel, old, new in EDITS:
        path = root / rel
        source = pending.get(path)
        if source is None:
            source = path.read_text(encoding="utf-8")
        if source.count(old) != 1:
            raise SystemExit("Unexpected source anchor: " + rel + ": " + old[:70])
        pending[path] = source.replace(old, new, 1)
    for path, source in pending.items():
        path.write_text(source, encoding="utf-8", newline="\n")
    print("V5.3 FEX: reclaim block-link arena and reset cleared lookup backing")
if __name__ == "__main__":
    apply(Path(sys.argv[1]))
