package com.winlator.cmod.contents;

import android.content.Context;
import android.net.Uri;

import com.winlator.cmod.contentdialog.DriverRepo;
import com.winlator.cmod.contentdialog.RepositoryManagerDialog;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;

public final class RemoteDriverCatalog {
    private RemoteDriverCatalog() {}

    public static final class Entry {
        public final String repository;
        public final String name;
        public final String url;

        Entry(String repository, String name, String url) {
            this.repository = repository;
            this.name = name;
            this.url = url;
        }
    }

    public static String bundledReleaseSnapshot(Context context, String key) {
        try (InputStream input = context.getAssets().open("alien/driver-catalog-snapshot.json");
             java.io.ByteArrayOutputStream output = new java.io.ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int read;
            while ((read = input.read(buffer)) != -1) output.write(buffer, 0, read);
            JSONArray data = new JSONObject(output.toString("UTF-8")).optJSONArray(key);
            return data == null ? "" : data.toString();
        } catch (Exception error) {
            android.util.Log.w("RemoteDriverCatalog", "Bundled catalog snapshot unavailable", error);
            return "";
        }
    }

    private static List<Entry> parse(DriverRepo repo, String json) throws org.json.JSONException {
        ArrayList<Entry> result = new ArrayList<>();
        JSONArray releases = new JSONArray(json);
        int accepted = 0;
        for (int i = 0; i < releases.length() && accepted < 40; i++) {
            JSONObject release = releases.optJSONObject(i);
            if (release == null) continue;
            JSONArray assets = release.optJSONArray("assets");
            if (assets == null) continue;

            String releaseName = release.optString("name", release.optString("tag_name", "")).trim();
            ArrayList<JSONObject> zipAssets = new ArrayList<>();
            for (int j = 0; j < assets.length(); j++) {
                JSONObject asset = assets.optJSONObject(j);
                if (asset == null) continue;
                String url = asset.optString("browser_download_url", "");
                String assetName = asset.optString("name", "");
                if (!url.isEmpty() && assetName.toLowerCase(Locale.ENGLISH).endsWith(".zip")) {
                    zipAssets.add(asset);
                }
            }

            for (JSONObject asset : zipAssets) {
                if (accepted >= 40) break;
                String url = asset.optString("browser_download_url", "");
                String assetName = asset.optString("name", "");
                String assetLabel = assetName.replaceFirst("(?i)\\.zip$", "").trim();

                String name;
                if (zipAssets.size() > 1) {
                    name = assetLabel.isEmpty() ? releaseName : assetLabel;
                } else {
                    name = releaseName.isEmpty() ? assetLabel : releaseName;
                }
                if (name.isEmpty()) continue;

                result.add(new Entry(repo.name, name, url));
                accepted++;
            }
        }
        return result;
    }

    private static String cacheKey(DriverRepo repo) {
        return "release:" + repo.apiUrl;
    }

    private static List<Entry> fallback(Context context, DriverRepo repo) {
        android.content.SharedPreferences prefs = context.getSharedPreferences("driver_catalog_cache", Context.MODE_PRIVATE);
        String json = prefs.getString(cacheKey(repo), "");
        if (json.isEmpty()) json = bundledReleaseSnapshot(context, repo.apiUrl);
        if (!json.isEmpty()) {
            try { return parse(repo, json); }
            catch (Exception error) {
                android.util.Log.w("RemoteDriverCatalog", "Invalid cached catalog " + repo.name, error);
            }
        }
        return new ArrayList<>();
    }

    public static List<Entry> loadCached(Context context) {
        ArrayList<Entry> result = new ArrayList<>();
        for (DriverRepo repo : RepositoryManagerDialog.loadDriverRepos(context, 0))
            result.addAll(fallback(context, repo));
        return result;
    }

    public static List<Entry> load(Context context) {
        ArrayList<Entry> result = new ArrayList<>();
        OkHttpClient http = new OkHttpClient.Builder().callTimeout(15, java.util.concurrent.TimeUnit.SECONDS).build();
        android.content.SharedPreferences prefs = context.getSharedPreferences("driver_catalog_cache", Context.MODE_PRIVATE);
        for (DriverRepo repo : RepositoryManagerDialog.loadDriverRepos(context, 0)) {
            if (repo.apiUrl == null || repo.apiUrl.isEmpty()) continue;
            List<Entry> loaded = new ArrayList<>();
            try (Response response = http.newCall(new Request.Builder().url(repo.apiUrl).build()).execute()) {
                if (response.isSuccessful() && response.body() != null) {
                    String json = response.body().string();
                    loaded = parse(repo, json);
                    if (!loaded.isEmpty()) prefs.edit().putString(cacheKey(repo), json).apply();
                } else android.util.Log.w("RemoteDriverCatalog", repo.name + ": HTTP " + response.code());
            } catch (Exception error) {
                android.util.Log.w("RemoteDriverCatalog", "Unable to load " + repo.name, error);
            }
            result.addAll(loaded.isEmpty() ? fallback(context, repo) : loaded);
        }
        return result;
    }

    public static String install(Context context, String url) {
        File archive = new File(context.getCacheDir(), "winz-driver-" + System.nanoTime() + ".zip");
        try (Response response = new OkHttpClient().newCall(new Request.Builder().url(url).build()).execute()) {
            if (!response.isSuccessful() || response.body() == null) return "";
            try (InputStream input = response.body().byteStream(); FileOutputStream output = new FileOutputStream(archive)) {
                byte[] buffer = new byte[64 * 1024];
                int read;
                while ((read = input.read(buffer)) != -1) output.write(buffer, 0, read);
            }
            return new AdrenotoolsManager(context).installDriver(Uri.fromFile(archive));
        } catch (Exception ignored) {
            return "";
        } finally {
            archive.delete();
        }
    }
}
