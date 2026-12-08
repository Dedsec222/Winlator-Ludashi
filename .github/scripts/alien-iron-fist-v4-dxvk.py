#!/usr/bin/env python3
"""DXGI: reuse exact monitor lookup under existing lock."""
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
edits=json.loads("[[\"src/dxgi/dxgi_monitor.h\",\"    std::unordered_map<HMONITOR, DXGI_VK_MONITOR_DATA> m_monitorData;\",\"    std::unordered_map<HMONITOR, DXGI_VK_MONITOR_DATA> m_monitorData;\\n    // Protected by m_monitorMutex. Entries are never erased; rehash preserves references.\\n    HMONITOR m_recentMonitor = nullptr;\\n    DXGI_VK_MONITOR_DATA* m_recentMonitorData = nullptr;\"],[\"src/dxgi/dxgi_monitor.cpp\",\"    m_monitorMutex.lock();\\n\\n    auto entry = m_monitorData.find(hMonitor);\",\"    m_monitorMutex.lock();\\n\\n    if (m_recentMonitor == hMonitor && m_recentMonitorData) {\\n      *ppData = m_recentMonitorData;\\n      return S_OK;\\n    }\\n\\n    auto entry = m_monitorData.find(hMonitor);\"],[\"src/dxgi/dxgi_monitor.cpp\",\"    *ppData = &entry->second;\\n    return S_OK;\",\"    m_recentMonitor = hMonitor;\\n    m_recentMonitorData = &entry->second;\\n    *ppData = m_recentMonitorData;\\n    return S_OK;\"]]")
pending={}
for rel,old,new in edits:
    p=root/rel
    s=pending[p] if p in pending else p.read_text()
    assert s.count(old)==1, rel
    pending[p]=s.replace(old,new,1)
for p,s in pending.items():
    p.write_text(s)
print("IRON FIST DXGI monitor lookup optimization")
