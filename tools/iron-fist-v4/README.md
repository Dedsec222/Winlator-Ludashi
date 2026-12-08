# ALIEN IRON FIST V4 — Tekken 8 full game

This branch is an experimental component source overhaul, not a verified FPS improvement. Do not replace a working prefix without a backup. Wine 12.0 is ALIEN project branding; its source base is Proton 11.0.

## Build

All six V4 workflows are configured for manual dispatch or an explicit tag push (normal branch commits do not trigger them). GitHub may not list workflows that are absent from the default branch. In that case, a user-authorized explicit build tag can be pushed from a local clone:

```sh
git fetch origin alien-iron-fist-v4
git tag iron-fist-v4-build-01 FETCH_HEAD
git push origin refs/tags/iron-fist-v4-build-01
```

This starts all six V4 component workflows. Do not reuse an existing tag. No build is required to commit code.

## Component changes and test order

| Component | Source change | First test |
| --- | --- | --- |
| VKD3D | Immutable recent fallback PSO atomic fast path, bounded retention deduplication, reverse descriptor heap lookup | control, patched, optimized, then LTO; profile is diagnostic only |
| Turnip | A830 forced double-threadsize experiment; inherited cache hash optimization | safe, then thinlto; compare against known-good driver |
| DXVK | Stable recent monitor pointer under existing mutex; V3 HDR path retained | Hold VKD3D and driver constant |
| Wine | Binary search of sorted immutable Vulkan dispatch tables; original diagnostics retained | Separate ARM64EC prefix; test loading and combat |
| FEX | One boundary lookup for sorted executable-page invalidation; V3 lookup changes retained | ARM64EC 64-bit guest route |
| Box64 | Exact unsigned fallback hash unroll; O2 optional (Android defaults to O1 for a reason) | control, hash, o2 in a compatible Bionic x86-64 container |

Box64's ARM hardware CRC path is unchanged; the hash patch may have no effect on that path. FEX and Box64 are alternative CPU translation routes for the 64-bit game, not additive accelerators. Wine dispatch lookup affects device/instance initialization, not every Vulkan draw call. DXGI monitor lookup improvement is intentionally small. Turnip's profile change is experimental, not proof of subgroup correctness.

## Acceptance

Use the same full game, stage, fighters, resolution, render scale, device thermal state and component versions. Keep frame generation off. First pass story and practice loading, then measure cold/warm launch, median/p95/p99 frame time, 1% lows, FPS, peak memory and GPU utilization where available. Change only one component at a time. Compare three runs each, check visual correctness and regression-test other titles.

No claimed 60 FPS until sustained real combat measures it. No new APK required for compatible WCP/driver imports; APK bundling is outside these six component builds. Source context checks are not full compilation or device testing.
