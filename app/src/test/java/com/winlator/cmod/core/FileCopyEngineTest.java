package com.winlator.cmod.core;

import org.junit.Test;
import org.junit.Rule;
import org.junit.rules.TemporaryFolder;

import java.io.*;
import java.nio.file.Files;
import java.util.Random;

import static org.junit.Assert.*;

public class FileCopyEngineTest {
    @Rule public TemporaryFolder tmp = new TemporaryFolder();

    @Test public void copiesAcrossTransferChunks() throws Exception {
        byte[] bytes = new byte[17 * 1024 * 1024 + 11];
        new Random(42).nextBytes(bytes);
        File source = tmp.newFile("source"), target = tmp.newFile("target");
        Files.write(source.toPath(), bytes);
        FileCopyEngine.copyFile(source, target);
        assertArrayEquals(bytes, Files.readAllBytes(target.toPath()));
    }

    @Test public void emptySourceTruncatesExistingTarget() throws Exception {
        File source = tmp.newFile("empty"), target = tmp.newFile("target");
        Files.write(target.toPath(), new byte[] {1,2,3});
        FileCopyEngine.copyFile(source, target);
        assertEquals(0L, target.length());
    }

    @Test public void selfCopyDoesNotDestroySource() throws Exception {
        File source = tmp.newFile("source");
        byte[] bytes = {1,2,3};
        Files.write(source.toPath(), bytes);
        try { FileCopyEngine.copyFile(source, source); fail("Expected IOException"); }
        catch (IOException expected) {}
        assertArrayEquals(bytes, Files.readAllBytes(source.toPath()));
    }

    @Test public void streamHandlesZeroLengthRead() throws Exception {
        InputStream in = new ByteArrayInputStream(new byte[] {1,2,3}) {
            private boolean first = true;
            @Override public synchronized int read(byte[] b, int off, int len) {
                if (first) { first = false; return 0; }
                return super.read(b, off, len);
            }
        };
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        assertEquals(3L, FileCopyEngine.copyStream(in, out));
        assertArrayEquals(new byte[] {1,2,3}, out.toByteArray());
    }

    @Test(expected = IOException.class) public void streamFailurePropagates() throws Exception {
        FileCopyEngine.copyStream(new ByteArrayInputStream(new byte[] {1}), new OutputStream() {
            @Override public void write(int b) throws IOException { throw new IOException("disk full"); }
        });
    }
}
