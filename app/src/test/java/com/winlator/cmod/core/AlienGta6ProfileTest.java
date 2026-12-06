package com.winlator.cmod.core;
import org.junit.Test;
import static org.junit.Assert.*;
public class AlienGta6ProfileTest {
    @Test public void selectsD3d12OnlyForOptedInDarnerShortcut() {
        assertTrue(AlienGta6Profile.useGraphicsProfile("1", "D:\\Games\\darner.exe"));
        assertTrue(AlienGta6Profile.useGraphicsProfile("1", "/games/ALIEN-DARNER.EXE"));
        assertFalse(AlienGta6Profile.useGraphicsProfile("0", "darner.exe"));
        assertFalse(AlienGta6Profile.useGraphicsProfile("1", "GTA5.exe"));
        assertEquals("2.14.1", AlienGta6Profile.selectVkd3d("None"));
        assertEquals("custom-vkd3d", AlienGta6Profile.selectVkd3d("custom-vkd3d"));
        assertEquals("2.3.1", AlienGta6Profile.selectDxvk("1.10.3"));
        assertEquals("2.3.1", AlienGta6Profile.selectDxvk("2.0"));
        assertEquals("2.1", AlienGta6Profile.selectDxvk("2.1"));
        assertEquals("2.7-custom", AlienGta6Profile.selectDxvk("2.7-custom"));
    }
    @Test public void capsWorkersByMemoryAndCpu() {
        assertEquals(1, AlienGta6Profile.workerCount("auto", 0, 8));
        assertEquals(2, AlienGta6Profile.workerCount("auto", 3000, 8));
        assertEquals(4, AlienGta6Profile.workerCount("64", 9000, 8));
        assertEquals(1, AlienGta6Profile.workerCount("0", 9000, 8));
        assertEquals(1, AlienGta6Profile.workerCount("auto", 9000, 2));
    }
    @Test public void leavesUpstreamDefaultsAndPreservesOverrides() {
        assertEquals(" play", AlienGta6Profile.darnerArguments(" play", 0, k -> ""));
        String a = AlienGta6Profile.darnerArguments(" --set \"DARNER_PRELOAD_JOBS=1\"", 3, k -> "");
        assertFalse(a.contains("DARNER_PRELOAD_JOBS=3"));
        assertTrue(a.contains("DARNER_PIPELINE_WORKERS=3"));
        assertFalse(a.contains("DARNER_PIPELINE_WAIT_ALL"));
        assertFalse(a.contains("DARNER_MEMORY_FLOOR_MB"));
        String b = AlienGta6Profile.darnerArguments(" --set=VICTORY_PIPELINE_WORKERS=2", 3,
                k -> k.equals("DARNER_PIPELINE_WAIT_ALL") ? "0" : "");
        assertFalse(b.contains("DARNER_PIPELINE_WORKERS=3"));
        assertTrue(b.contains("DARNER_PIPELINE_WAIT_ALL=0"));
        assertEquals("", AlienGta6Profile.darnerArguments("", 0, k -> "1 & bad"));
    }
    @Test public void preservesMemoryOrdering() {
        assertEquals("1", AlienGta6Profile.fexOptions().get("FEX_TSOENABLED"));
        assertEquals("1", AlienGta6Profile.fexOptions().get("FEX_VECTORTSOENABLED"));
        assertEquals("mtrack", AlienGta6Profile.fexOptions().get("FEX_SMCCHECKS"));
        assertFalse(AlienGta6Profile.fexOptions().containsKey("FEX_HOSTFEATURES"));
        assertFalse(AlienGta6Profile.fexOptions().containsKey("FEX_DISABLEL2CACHE"));
        assertFalse(AlienGta6Profile.fexOptions().containsKey("FEX_DYNAMICL1CACHE"));
    }
}
