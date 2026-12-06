# ALIEN V3 launch and Wine policy
- Baseline Wine: pinned AndreVto/proton-wine Proton 11.0 Android ARM64EC; 12.0 is ALIEN branding.
- Wine pipeline diagnostics use Wine TRACE instead of querying ALIEN_VK_PIPELINE_TRACE every call. Enable WINEDEBUG=+vulkan for diagnostics only. Keep V1 fail-fast on Unix call transport failure (not a recovery fix). No new GPU features or skip flags.
- Launcher no longer injects FEX_DYNAMICL1CACHE/FEX_DISABLEL2CACHE; upstream/preset values remain. Existing opt-in memory ordering and SMC policy is unchanged.
- Darner keeps its own defaults unless a user requests ALIEN_PIPELINE_WORKERS or supported numeric DARNER_* settings. Explicit --set values win over launcher generated values, including legacy VICTORY aliases. Darner ULTRA preset can override certain settings later.
- No FPS claims until builds pass and Android D3D12 probe plus game frames are verified.
- Existing APK will not contain Java changes until rebuilt; component WCPs are independently installable when built. Preserve existing cache and prefix backups; no automatic deletion.
