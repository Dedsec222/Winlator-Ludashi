package com.winlator.cmod.contents;

import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.junit.Assume;
import java.io.File;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
public class AlienBundledDriverTest {
    @Test public void bundledAssetIsExtractedAndAvailableToBothSelectors() throws Exception {
        Context context = RuntimeEnvironment.getApplication();
        AdrenotoolsManager manager = new AdrenotoolsManager(context);
        String id = AdrenotoolsManager.ALIEN_DRIVER_ID;
        // Non-ALIEN builds do not stage this asset; the ALIEN CI build must.
        if ("alien-ludashi-integration".equals(System.getenv("GITHUB_REF_NAME")))
            assertTrue("ALIEN driver asset missing", manager.isFromResources(id));
        else Assume.assumeTrue(manager.isFromResources(id));
        assertTrue(manager.enumerateBundledDriverIds().contains(id));
        assertEquals("libvulkan_freedreno.so", manager.ensureDriverLibrary(id));
        assertTrue(manager.isBundledDriverInstalled(id));
        assertEquals("ALIEN Turnip Gen8 V1", manager.getDisplayName(id));
        assertTrue(manager.enumerateRendererDrivers().contains(id));
        assertTrue(manager.enumerateAvailableDrivers().contains(id));
        File library = new File(manager.getDriverPath(id), "libvulkan_freedreno.so");
        assertTrue(library.delete());
        assertTrue(manager.enumerateBundledDriverIds().contains(id));
        assertFalse(manager.isBundledDriverInstalled(id));
        assertEquals("libvulkan_freedreno.so", manager.ensureDriverLibrary(id));
        assertTrue(library.length() > 64);
    }
}
