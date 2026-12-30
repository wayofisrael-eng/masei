package il.co.wayofisrael.masei;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.Intent;
import android.content.MutableContextWrapper;
import android.graphics.Color;
import android.location.Location;
import android.net.Uri;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import androidx.webkit.JavaScriptReplyProxy;
import androidx.webkit.WebViewCompat;
import androidx.webkit.WebViewFeature;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.Set;
import java.util.function.Consumer;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Masei itself, in a web view: the same page for the phone and for the car. The page and the app speak in short messages, and only Masei's own address may send or get them.
 * Every other address opens outside, in the browser or in the app that it belongs to.
 */
public final class Page {
    public static final String SITE = BuildConfig.SITE;
    private static final Uri HOME = Uri.parse(SITE);
    static final String ORIGIN = HOME.getScheme() + "://" + HOME.getAuthority();

    public final WebView view; private final MutableContextWrapper wrap; private final Context app; private final Gps gps; private final Voice voice; private final Consumer<JSONObject> to; private JavaScriptReplyProxy port; private boolean want;

    public static boolean works() { return WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT) && WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER); }
    /** Masei's own pages, and nothing beside them on the same host. */
    static boolean own(Uri u) { String p = u == null ? null : u.getPath(); return u != null && ORIGIN.equals(u.getScheme() + "://" + u.getAuthority()) && p != null && p.startsWith(HOME.getPath()) && !p.contains(".."); }

    @SuppressLint("SetJavaScriptEnabled")
    public Page(Context c, boolean car, Consumer<JSONObject> to) {
        this.to = to; app = c.getApplicationContext(); wrap = new MutableContextWrapper(c); view = new WebView(wrap); gps = new Gps(app);
        voice = new Voice(app, ok -> tell("voice", "ok", ok)); voice.onDone(() -> tell("spoke", null, null));
        WebSettings s = view.getSettings(); s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW); s.setAllowFileAccess(false); s.setAllowContentAccess(false); s.setMediaPlaybackRequiresUserGesture(false); s.setTextZoom(100); s.setSupportMultipleWindows(false); s.setGeolocationEnabled(false);
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG); view.setBackgroundColor(Color.parseColor("#E9E2D0")); view.setOverScrollMode(WebView.OVER_SCROLL_NEVER);
        view.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { if (own(r.getUrl())) return false; if (!car && r.isForMainFrame()) outside(r.getUrl()); return true; }
            @Override public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) { port = null; try { to.accept(new JSONObject().put("t", "gone")); } catch (JSONException e) { /* cannot be */ } return true; }
        });
        Set<String> only = Collections.singleton(ORIGIN);
        WebViewCompat.addWebMessageListener(view, "MaseiPort", only, (v, m, from, main, reply) -> { if (!main) return; port = reply; try { got(new JSONObject(String.valueOf(m.getData()))); } catch (JSONException e) { /* not a message of ours */ } });
        WebViewCompat.addDocumentStartJavaScript(view, asset("host.js").replace("__CAR__", String.valueOf(car)).replace("__BT__", String.valueOf(!car && Near.has(app))).replace("__PERM__", Gps.allowed(app) ? "granted" : "prompt"), only);
    }

    private String asset(String name) { try (InputStream in = app.getAssets().open(name); java.util.Scanner s = new java.util.Scanner(in, StandardCharsets.UTF_8.name()).useDelimiter("\\A")) { return s.next(); } catch (java.io.IOException e) { throw new IllegalStateException(e); } }

    private void got(JSONObject m) {
        switch (m.optString("t")) {
            case "gps": want = m.optBoolean("on"); if (want) position(); else gps.stop(); break;
            case "voice?": tell("voice", "ok", voice.ready()); break;
            case "say": voice.say(m.optString("text")); break;
            case "hush": voice.hush(); break;
            default: to.accept(m);
        }
    }

    private void position() { if (!gps.start(this::fix)) { if (Gps.allowed(app)) tell("gpsErr", "code", 2); else try { to.accept(new JSONObject().put("t", "ask")); } catch (JSONException e) { /* cannot be */ } } }
    /** The answer to the request for the position came. */
    public void permission(boolean yes) { tell("perm", "v", yes ? "granted" : "denied"); if (!want) return; if (yes) position(); else { want = false; tell("gpsErr", "code", 1); } }
    public void pause() { gps.stop(); }
    public void resume() { if (want) position(); }

    private void fix(Location at) {
        try {
            JSONObject o = new JSONObject().put("k", "gps").put("lat", at.getLatitude()).put("lon", at.getLongitude()).put("acc", at.hasAccuracy() ? at.getAccuracy() : 50).put("time", at.getTime());
            if (at.hasAltitude()) o.put("alt", at.getAltitude()); if (at.hasSpeed()) o.put("spd", at.getSpeed()); if (at.hasBearing()) o.put("hdg", at.getBearing()); send(o);
        } catch (JSONException e) { /* a number that is not one */ }
    }

    private void tell(String k, String name, Object v) { try { JSONObject o = new JSONObject().put("k", k); if (name != null) o.put(name, v); send(o); } catch (JSONException e) { /* cannot be */ } }
    public void send(JSONObject o) { if (port != null) try { port.postMessage(o.toString()); } catch (RuntimeException e) { port = null; } }
    public void open(String url) { view.loadUrl(own(Uri.parse(url)) ? url : SITE); }
    public void in(Context c) { wrap.setBaseContext(c); }
    private void outside(Uri u) { String s = u.getScheme(); if (s == null || !(s.equals("https") || s.equals("http") || s.equals("tel") || s.equals("mailto") || s.equals("sms") || s.equals("geo") || s.equals("whatsapp") || s.equals("waze"))) return; try { app.startActivity(new Intent(s.equals("tel") ? Intent.ACTION_DIAL : s.equals("mailto") || s.equals("sms") ? Intent.ACTION_SENDTO : Intent.ACTION_VIEW, u).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); } catch (RuntimeException e) { android.widget.Toast.makeText(app, "אין בטלפון אפליקציה שפותחת את הקישור.", android.widget.Toast.LENGTH_LONG).show(); } }
    public void close() { gps.stop(); voice.close(); port = null; if (view.getParent() instanceof android.view.ViewGroup) ((android.view.ViewGroup) view.getParent()).removeView(view); view.destroy(); }
}
