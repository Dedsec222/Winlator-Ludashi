package com.winlator.cmod.core;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Files;

/** Bounded-memory copies that never treat partial transfers as success. */
final class FileCopyEngine {
    static final int BUFFER_SIZE = 256 * 1024;
    private static final long TRANSFER_CHUNK = 16L * 1024 * 1024;

    private FileCopyEngine() {}

    static long copyStream(InputStream in, OutputStream out) throws IOException {
        if (in == null) throw new IOException("Source stream unavailable");
        return copyStream(in, out, new byte[BUFFER_SIZE]);
    }

    static long copyStream(InputStream in, OutputStream out, byte[] buffer) throws IOException {
        if (in == null || buffer == null || buffer.length == 0)
            throw new IOException("Source or copy buffer unavailable");
        long total = 0;
        while (true) {
            int n = in.read(buffer);
            if (n < 0) break;
            if (n == 0) {
                int next = in.read();
                if (next < 0) break;
                out.write(next);
                total++;
            } else {
                out.write(buffer, 0, n);
                total += n;
            }
        }
        out.flush();
        return total;
    }

    static void copyFile(File source, File target) throws IOException {
        if (!source.isFile()) throw new IOException("Not a regular source file: " + source);
        if (target.exists() && Files.isSameFile(source.toPath(), target.toPath()))
            throw new IOException("Source and destination are the same file");
        try (FileChannel in = new FileInputStream(source).getChannel();
             FileChannel out = new FileOutputStream(target).getChannel()) {
            long expected = in.size();
            long offset = 0;
            ByteBuffer fallback = null;
            while (offset < expected) {
                long n = in.transferTo(offset, Math.min(expected - offset, TRANSFER_CHUNK), out);
                if (n > 0) {
                    offset += n;
                    continue;
                }
                if (fallback == null) fallback = ByteBuffer.allocate(BUFFER_SIZE);
                fallback.clear();
                fallback.limit((int)Math.min(expected - offset, fallback.capacity()));
                in.position(offset);
                int read = in.read(fallback);
                if (read <= 0) throw new IOException("Source stopped before expected end");
                fallback.flip();
                while (fallback.hasRemaining()) {
                    if (out.write(fallback) <= 0) throw new IOException("Destination made no progress");
                }
                offset += read;
            }
            if (in.size() != expected || out.size() != expected)
                throw new IOException("Source changed size or destination incomplete");
        }
    }
}
