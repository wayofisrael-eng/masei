package il.co.wayofisrael.masei;

import android.Manifest;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.widget.FrameLayout;
import android.widget.Toast;
import androidx.activity.ComponentActivity;
import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;
import java.io.File;
import java.io.FileOutputStream;
import java.util.ArrayList;
import org.json.JSONArray;
import org.json.JSONObject;

/** Masei on the phone, full screen. What is saved here (maps, routes) is what the car's screen has too. */
public class MainActivity extends ComponentActivity {
    private Page page; private Near near; private JSONObject word; private ValueCallback<Uri[]> files; private PermissionRequest mic;
    private final ActivityResultLauncher<String[]> askPlace = registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(), r -> { if (page != null) page.permission(Gps.allowed(this)); });
    private final ActivityResultLauncher<String[]> askNear = registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(), r -> { JSONObject w = word; word = null; if (w != null) say(w); });
    private final ActivityResultLauncher<String[]> askMic = registerForActivityResult(new ActivityResultContracts.RequestMultiplePermissions(), r -> { PermissionRequest q = mic; mic = null; if (q == null) return; if (granted(q)) q.grant(q.getResources()); else q.deny(); });
    private final ActivityResultLauncher<Intent> pick = registerForActivityResult(new ActivityResultContracts.StartActivityForResult(), r -> {
        if (files == null) return; Uri[] got = null; Intent d = r.getData();
        if (r.getResultCode() == RESULT_OK && d != null) { ClipData c = d.getClipData(); if (c != null) { got = new Uri[c.getItemCount()]; for (int i = 0; i < got.length; i++) got[i] = c.getItemAt(i).getUri(); } else if (d.getData() != null) got = new Uri[]{d.getData()}; }
        files.onReceiveValue(got); files = null; });

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state); String to = address(getIntent());
        if (!Page.works()) { browser(to); return; }
        FrameLayout box = new FrameLayout(this); box.setBackgroundColor(getColor(R.color.navy)); setContentView(box);
        ViewCompat.setOnApplyWindowInsetsListener(box, (v, in) -> { Insets b = in.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout() | WindowInsetsCompat.Type.ime()); v.setPadding(b.left, b.top, b.right, b.bottom); return WindowInsetsCompat.CONSUMED; });
        page = new Page(this, false, this::got); box.addView(page.view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)); page.view.setWebChromeClient(chrome); page.open(to);
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) { @Override public void handleOnBackPressed() { if (page.view.canGoBack()) page.view.goBack(); else moveTaskToBack(true); } });
    }

    private final WebChromeClient chrome = new WebChromeClient() {
        @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
            if (files != null) files.onReceiveValue(null); files = cb;
            try { Intent i = p.createIntent(); if (p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true); if (i.getType() == null || i.getType().startsWith(".")) i.setType("*/*"); pick.launch(i); return true; } catch (RuntimeException e) { files = null; return false; }
        }
        @Override public void onPermissionRequest(PermissionRequest r) {
            boolean own = Page.ORIGIN.equals(String.valueOf(r.getOrigin()).replaceAll("/$", "")) && needs(r).length == r.getResources().length && r.getResources().length > 0; if (!own) { r.deny(); return; }
            if (granted(r)) r.grant(r.getResources()); else { if (mic != null) mic.deny(); mic = r; askMic.launch(needs(r)); }
        }
    };

    /** The microphone and the camera, and nothing else that a page may ask for. */
    private static String[] needs(PermissionRequest r) { ArrayList<String> a = new ArrayList<>(); for (String x : r.getResources()) if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(x)) a.add(Manifest.permission.RECORD_AUDIO); else if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(x)) a.add(Manifest.permission.CAMERA); return a.toArray(new String[0]); }
    private boolean granted(PermissionRequest r) { for (String p : needs(r)) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false; return true; }

    private void got(JSONObject m) {
        switch (m.optString("t")) {
            case "ask": askPlace.launch(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}); break;
            case "awake": if (m.optBoolean("on")) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); break;
            case "share": share(m); break;
            case "bt": bluetooth(m); break;
            case "gone": if (near != null) near.stop(); page = null; recreate(); break;
            default: break;
        }
    }

    /** "Who drives near you" with no reception. The permission is asked for only here, after the user turned it on. */
    private void bluetooth(JSONObject m) {
        if (!m.optBoolean("on")) { word = null; if (near != null) near.stop(); return; }
        if (Near.allowed(this)) say(m); else { boolean asked = word != null; word = m; if (!asked) askNear.launch(Near.needs()); }
    }
    private void say(JSONObject m) {
        if (near == null) near = new Near(this, (w, n, r) -> tell("d", w, "n", n, "r", r), s -> tell("s", s));
        near.say(m.optString("d"), m.optString("n"));
    }
    private void tell(Object... kv) { try { JSONObject o = new JSONObject().put("k", "bt"); for (int i = 0; i + 1 < kv.length; i += 2) o.put((String) kv[i], kv[i + 1]); if (page != null) page.send(o); } catch (org.json.JSONException e) { /* cannot be */ } }

    private void share(JSONObject m) {
        try {
            File dir = new File(getCacheDir(), "share"); File[] old = dir.listFiles(); if (old != null) for (File f : old) if (System.currentTimeMillis() - f.lastModified() > 3600000) f.delete(); dir.mkdirs();
            ArrayList<Uri> out = new ArrayList<>(); String type = "text/plain"; JSONArray a = m.optJSONArray("files");
            for (int i = 0; a != null && i < a.length() && i < 10; i++) { JSONObject o = a.getJSONObject(i); String name = o.optString("name").replaceAll("[^\\p{L}\\p{N}._ -]", "_"); while (name.startsWith(".")) name = name.substring(1); if (name.isEmpty()) name = "masei"; File f = new File(dir, name.length() > 80 ? name.substring(name.length() - 80) : name); try (FileOutputStream w = new FileOutputStream(f)) { w.write(Base64.decode(o.optString("b"), Base64.DEFAULT)); } out.add(FileProvider.getUriForFile(this, getPackageName() + ".files", f)); type = i == 0 ? o.optString("type", "*/*") : "*/*"; }
            Intent i = new Intent(out.size() > 1 ? Intent.ACTION_SEND_MULTIPLE : Intent.ACTION_SEND).setType(type.isEmpty() ? "*/*" : type).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); String text = m.optString("text"), title = m.optString("title");
            if (!text.isEmpty()) i.putExtra(Intent.EXTRA_TEXT, text); if (!title.isEmpty()) i.putExtra(Intent.EXTRA_SUBJECT, title);
            if (out.size() == 1) i.putExtra(Intent.EXTRA_STREAM, out.get(0)); else if (out.size() > 1) i.putParcelableArrayListExtra(Intent.EXTRA_STREAM, out);
            if (!out.isEmpty()) { ClipData c = ClipData.newRawUri("", out.get(0)); for (int k = 1; k < out.size(); k++) c.addItem(new ClipData.Item(out.get(k))); i.setClipData(c); }
            startActivity(Intent.createChooser(i, null));
        } catch (Exception e) { Toast.makeText(this, "השיתוף לא הצליח.", Toast.LENGTH_LONG).show(); }
    }

    private static String address(Intent in) {
        try {
            if (in == null) return Page.SITE;
            if (Intent.ACTION_SEND.equals(in.getAction())) { CharSequence t = in.getCharSequenceExtra(Intent.EXTRA_TEXT); if (t == null) return Page.SITE; String s = t.toString().trim(), got = Place.read(s); if (got == null && !s.isEmpty() && s.length() < 80 && !s.contains("://")) got = Place.search(s); return here(got); }
            return in.getData() == null ? Page.SITE : here(Place.read(in.getDataString()));
        } catch (RuntimeException e) { return Page.SITE; }
    }
    private static String here(String u) { return u == null ? Page.SITE : u.startsWith(Place.APP) ? Page.SITE + u.substring(Place.APP.length()) : Page.SITE; }

    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); setIntent(i); String to = address(i); if (page != null && !to.equals(Page.SITE)) page.open(to); }
    // Off the screen nothing asks for the position: a phone in the pocket is not followed.
    @Override protected void onStop() { super.onStop(); if (page != null) page.pause(); if (near != null) near.pause(); }
    @Override protected void onStart() { super.onStart(); if (page != null) page.resume(); if (near != null) near.resume(); }
    @Override protected void onDestroy() { super.onDestroy(); if (near != null) near.stop(); if (page != null) page.close(); page = null; }
    /** An old web view cannot hold Masei: a real browser opens it. Never this app again, which also answers to the address. */
    private void browser(String to) {
        Intent v = new Intent(Intent.ACTION_VIEW, Uri.parse(to)).addCategory(Intent.CATEGORY_BROWSABLE).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); ArrayList<String> by = new ArrayList<>(); by.add("com.android.chrome");
        for (android.content.pm.ResolveInfo r : getPackageManager().queryIntentActivities(v, 0)) if (!r.activityInfo.packageName.equals(getPackageName())) by.add(r.activityInfo.packageName);
        for (String p : by) try { startActivity(new Intent(v).setPackage(p)); finish(); return; } catch (RuntimeException e) { /* the next one */ }
        Toast.makeText(this, "צריך לעדכן בחנות את Android System WebView.", Toast.LENGTH_LONG).show(); finish();
    }
}
