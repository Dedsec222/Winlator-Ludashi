package com.winlator.cmod.core;

import android.content.Context;
import android.net.Uri;
import android.util.Log;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;

/** Bundled, opt-in components. The original container and game executable are not replaced. */
public final class AlienBundledComponents {
    public static final String FEX_VERSION = "2611-alien";
    private static final String[] FEX_FILES = {
        "libarm64ecfex.dll", "libwow64fex.dll", "FEXOfflineCompiler64.exe", "FEXOfflineCompiler32.exe"
    };
    private AlienBundledComponents() {}

    public static boolean hasAsset(Context context, String name) {
        try (InputStream in = context.getAssets().open(name)) { return true; }
        catch (IOException e) { return false; }
    }

    private static byte[] digest(InputStream input) throws Exception {
        MessageDigest md=MessageDigest.getInstance("SHA-256");
        byte[] buf=new byte[256*1024];
        int n;
        while ((n=input.read(buf))!=-1) if(n>0) md.update(buf,0,n);
        return md.digest();
    }

    public static synchronized boolean installFex(Context context, File system32) {
        if (!system32.isDirectory()) return false;
        try {
            // Validate all bundled inputs before replacing any prefix file.
            for (String name:FEX_FILES) if (!hasAsset(context,"alien/fex/"+name)) return false;
            for (String name:FEX_FILES) {
                String asset="alien/fex/"+name;
                File target=new File(system32,name);
                byte[] expected;
                try (InputStream in=context.getAssets().open(asset)) { expected=digest(in); }
                if (target.isFile()) {
                    try (InputStream in=new FileInputStream(target)) {
                        if (MessageDigest.isEqual(expected,digest(in))) continue;
                    }
                }
                File tmp=File.createTempFile(".alien-fex-",".tmp",system32);
                try {
                    try (InputStream in=context.getAssets().open(asset); FileOutputStream out=new FileOutputStream(tmp)) {
                        FileCopyEngine.copyStream(in,out);
                        out.getFD().sync();
                    }
                    try (InputStream in=new FileInputStream(tmp)) {
                        if (!MessageDigest.isEqual(expected,digest(in))) return false;
                    }
                    Files.move(tmp.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
                } finally { tmp.delete(); }
            }
            return true;
        } catch (Exception error) {
            Log.e("ALIEN","FEX prefix installation failed",error);
            return false;
        }
    }

    public static boolean exportDarner(Context context, Uri uri) {
        try (InputStream in=context.getAssets().open("alien/darner.exe");
             OutputStream out=context.getContentResolver().openOutputStream(uri,"wt")) {
            if (out==null) return false;
            return FileCopyEngine.copyStream(in,out)>0;
        } catch (Exception error) {
            Log.e("ALIEN","Darner export failed",error);
            return false;
        }
    }
}
