package studio.lport.atelier;

import android.content.Context;
import android.util.Log;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.TimeZone;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * 独立包的启动器：首次运行把 assets/local/*.zip 解到 filesDir，再调用
 * Chaquopy 里的 atelier_android.start() 拉起 Flask。
 */
final class AtelierBoot {
    private static final String TAG = "AtelierBoot";
    private static final String ASSET_GEN = "full-1";
    private static final Object LOCK = new Object();
    private static volatile String state = "idle";
    private static volatile String error = "";
    private static volatile boolean started = false;

    private AtelierBoot() {}

    static String state() { return state; }
    static String error() { return error; }

    static void start(Context context) {
        synchronized (LOCK) {
            if (started) return;
            started = true;
            state = "starting";
            final Context app = context.getApplicationContext();
            try {
                // Python.start 放在主线程做初始化，避免子线程初始化 AndroidPlatform 的时序问题。
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(app));
                }
            } catch (Throwable e) {
                error = String.valueOf(e);
                state = "error";
                Log.e(TAG, "python start failed", e);
                return;
            }
            Thread t = new Thread(() -> {
                try {
                    boot(app);
                    state = "ready";
                } catch (Throwable e) {
                    error = String.valueOf(e);
                    state = "error";
                    Log.e(TAG, "boot failed", e);
                }
            }, "atelier-boot");
            t.start();
        }
    }

    private static void boot(Context ctx) throws Exception {
        File files = ctx.getFilesDir();
        extract(ctx, "local/engine.zip", new File(files, "engine"), new String[0]);
        extract(ctx, "local/backend.zip", new File(files, "backend"), new String[]{"data"});
        extract(ctx, "local/dsh-home.zip", new File(files, "dsh-home"), new String[]{
                "sessions", "storages", "memory", "skills-imported", "skills-enabled",
                "atelier-extensions.json", ".credentials.yaml", "dsh-skills.patch.yml"
        });
        Python py = Python.getInstance();
        String nativeDir = ctx.getApplicationInfo().nativeLibraryDir;
        String tz = TimeZone.getDefault().getID();
        py.getModule("atelier_android").callAttr(
                "start", files.getAbsolutePath(), nativeDir, tz);
    }

    private static void extract(Context ctx, String asset, File dest, String[] preserve) throws IOException {
        File marker = new File(dest, ".asset-gen");
        if (marker.isFile()) {
            String have = new String(Files.readAllBytes(marker.toPath()), StandardCharsets.UTF_8).trim();
            if (ASSET_GEN.equals(have)) return;
        }
        File keepDir = new File(ctx.getCacheDir(), "atelier-keep");
        deleteRecursive(keepDir);
        Set<String> keep = new HashSet<>(Arrays.asList(preserve));
        File[] children = dest.listFiles();
        if (children != null) {
            keepDir.mkdirs();
            for (File child : children) {
                if (keep.contains(child.getName())) {
                    File moved = new File(keepDir, child.getName());
                    if (!child.renameTo(moved)) deleteRecursive(child);
                }
            }
        }
        deleteRecursive(dest);
        dest.mkdirs();
        try (InputStream is = ctx.getAssets().open(asset);
             ZipInputStream zis = new ZipInputStream(new BufferedInputStream(is))) {
            ZipEntry entry;
            String root = dest.getCanonicalPath();
            byte[] buf = new byte[65536];
            while ((entry = zis.getNextEntry()) != null) {
                String name = entry.getName();
                File out = new File(dest, name);
                String canon = out.getCanonicalPath();
                if (!canon.equals(root) && !canon.startsWith(root + File.separator)) {
                    throw new IOException("bad zip path: " + name);
                }
                if (entry.isDirectory()) {
                    out.mkdirs();
                    continue;
                }
                File parent = out.getParentFile();
                if (parent != null) parent.mkdirs();
                try (OutputStream os = new FileOutputStream(out)) {
                    int n;
                    while ((n = zis.read(buf)) != -1) os.write(buf, 0, n);
                }
                zis.closeEntry();
            }
        }
        if (keepDir.isDirectory()) {
            File[] kept = keepDir.listFiles();
            if (kept != null) {
                for (File child : kept) {
                    File to = new File(dest, child.getName());
                    deleteRecursive(to);
                    if (!child.renameTo(to)) {
                        copyRecursive(child, to);
                    }
                }
            }
            deleteRecursive(keepDir);
        }
        Files.write(marker.toPath(), ASSET_GEN.getBytes(StandardCharsets.UTF_8));
        Log.i(TAG, "extracted " + asset + " -> " + dest);
    }

    private static void copyRecursive(File from, File to) throws IOException {
        if (from.isDirectory()) {
            to.mkdirs();
            File[] rows = from.listFiles();
            if (rows != null) {
                for (File row : rows) copyRecursive(row, new File(to, row.getName()));
            }
        } else {
            File parent = to.getParentFile();
            if (parent != null) parent.mkdirs();
            try (InputStream in = Files.newInputStream(from.toPath());
                 OutputStream out = Files.newOutputStream(to.toPath())) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) != -1) out.write(buf, 0, n);
            }
        }
    }

    private static void deleteRecursive(File file) {
        if (file == null || !file.exists()) return;
        File[] rows = file.listFiles();
        if (rows != null) {
            for (File row : rows) deleteRecursive(row);
        }
        file.delete();
    }
}
