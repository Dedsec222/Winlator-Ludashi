package com.winlator.cmod.core;

import java.util.LinkedHashMap;
import java.util.Map;

/** Opt-in launch policy; does not advertise unsupported CPU or Vulkan features. */
public final class AlienGta6Profile {
    private AlienGta6Profile() {}

    public static Map<String, String> fexOptions() {
        Map<String, String> result = new LinkedHashMap<>();
        result.put("FEX_TSOENABLED", "1");
        result.put("FEX_VECTORTSOENABLED", "1");
        result.put("FEX_MEMCPYSETTSOENABLED", "1");
        result.put("FEX_HALFBARRIERTSOENABLED", "0");
        result.put("FEX_X87REDUCEDPRECISION", "0");
        result.put("FEX_SMCCHECKS", "mtrack");
        result.put("FEX_MULTIBLOCK", "1");
        result.put("FEX_DYNAMICL1CACHE", "1");
        result.put("FEX_DISABLEL2CACHE", "1");
        return result;
    }

    /** Only a direct Darner shortcut with the explicit profile enabled is adjusted. */
    public static boolean useGraphicsProfile(String enabled, String path) {
        if (!"1".equals(enabled) || path == null) return false;
        String normalized = path.replace('"', ' ').trim().replace('\\', '/');
        String file = normalized.substring(normalized.lastIndexOf('/') + 1);
        return "darner.exe".equalsIgnoreCase(file) || "alien-darner.exe".equalsIgnoreCase(file);
    }

    public static String selectVkd3d(String selected) {
        return selected == null || selected.trim().isEmpty() || "None".equalsIgnoreCase(selected.trim())
                ? "2.14.1" : selected;
    }

    /** DXVK 2.1+ supplies shared DXGI; keep explicit modern and custom selections. */
    public static String selectDxvk(String selected) {
        if (selected == null || selected.trim().isEmpty() || "None".equalsIgnoreCase(selected.trim())) return "2.3.1";
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("^(\\d+)\\.(\\d+)").matcher(selected);
        if (m.find()) {
            try {
                int major = Integer.parseInt(m.group(1)), minor = Integer.parseInt(m.group(2));
                if (major < 2 || (major == 2 && minor < 1)) return "2.3.1";
            } catch (NumberFormatException ignored) { }
        }
        return selected;
    }

    /** Conservative initial concurrency, not a live controller. Unknown RAM uses one worker. */
    public static int workerCount(String requested, long availableMiB, int logicalCpus) {
        int memoryLimit = availableMiB >= 6144 ? 4 : availableMiB >= 4096 ? 3
                : availableMiB >= 2560 ? 2 : 1;
        int limit = Math.min(memoryLimit, Math.max(1, logicalCpus / 2));
        int desired = limit;
        if (requested != null && !requested.isEmpty() && !"auto".equalsIgnoreCase(requested)) {
            try { desired = Integer.parseInt(requested); }
            catch (NumberFormatException ignored) { desired = limit; }
        }
        return Math.max(1, Math.min(limit, desired));
    }

    /** Explicit user --set values take precedence over generated defaults. */
    public static String darnerArguments(String existing, int workers) {
        String args = existing == null ? "" : existing;
        Map<String, String> defaults = new LinkedHashMap<>();
        defaults.put("DARNER_PRELOAD_JOBS", Integer.toString(Math.max(1, Math.min(4, workers))));
        defaults.put("DARNER_PIPELINE_WORKERS", Integer.toString(Math.max(1, Math.min(4, workers))));
        defaults.put("DARNER_PIPELINE_WAIT_ALL", "1");
        defaults.put("DARNER_PIPELINE_COMPUTE_WAIT", "1");
        defaults.put("DARNER_ROOT_CACHE", "1");
        defaults.put("DARNER_COMPILE_MEMORY", "1");
        defaults.put("DARNER_MEMORY_FLOOR_MB", "2048");
        StringBuilder result = new StringBuilder(args);
        defaults.forEach((key, value) -> {
            if (!args.contains(key + "=")) result.append(" --set ").append(key).append('=').append(value);
        });
        return result.toString();
    }
}
