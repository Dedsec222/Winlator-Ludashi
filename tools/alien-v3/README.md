# ALIEN V3 Reloaded

V2 device test rejected: 0.3 FPS, black screen, one draw/frame.
Baseline: V1 source commit 8e4bfdf08aec2bcf0ce31d7a70159b51f42b043b; retain existing installed Wine, Turnip V1, DXVK V1, VKD3D V1 and prior Darner. V1 did not render gameplay either.
No changes to the main APK or driver in this branch until the isolated probe identifies a failing stage.

Probe verifies real compute UAV output, graphics pixel readback, fence completion and optionally DXGI swapchain presentation. Windows CI tests WARP offscreen only; it cannot certify Android hardware. Run the x64 executable from a shared writable folder in the existing Winlator container without starting the game, first with --offscreen then without switches. It saves alien-v3-probe.log beside its executable. Native D3D12 and DXGI DLLs selected by the container must be loaded; verify through Wine DLL logging if needed. A successful Present call does not guarantee visible output. Shader model 5 probes do not validate DXIL/SM6, console shaders or game-specific translation. No fake fence success and no intentionally skipped compute dispatches.

Keep caches and rollback files. No new large APK needed for this probe.
