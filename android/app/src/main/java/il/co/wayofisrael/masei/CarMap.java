package il.co.wayofisrael.masei;

import android.app.Presentation;
import android.content.Context;
import android.content.res.Configuration;
import android.graphics.Rect;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.view.Display;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import androidx.annotation.NonNull;
import androidx.car.app.SurfaceCallback;
import androidx.car.app.SurfaceContainer;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Masei's map on the car's screen. The page draws it, on a display of its own that lies on the surface the car gives; what the page says about the drive is kept here for the screens. */
final class CarMap implements SurfaceCallback {
    /** One line of a list: a route, or a place that was found. */
    static final class Item { String id, name, tag, sub; double km = -1, away = -1, mil, lat, lon; int min = -1; boolean at, mine; }
    /** The guidance as it is now. */
    static final class Nav { int d = -1, a, left = -1, min = -1; boolean arrow, off, sim; String text = "", turn = "", name = "", then = ""; }

    private final Context context; private Page page; private Consumer<String> changed = x -> { }; private final List<JSONObject> before = new ArrayList<>();
    private VirtualDisplay display; private Presentation shown; private Rect box; private Boolean dark;
    boolean ready, terms, map, voice = true, busy, asked, found; String restTitle, restText, fail; int w; Nav nav; List<Item> list, hits = new ArrayList<>();

    CarMap(Context c) { context = c; }
    void onChange(Consumer<String> f) { changed = f; }
    /** The page is made on the car's own display, so that it counts its pixels and its letters as the car does. */
    private void start(Context on) { if (page != null || !Page.works()) return; page = new Page(on, true, this::got); page.view.setFocusable(false); page.open(Page.SITE); }
    void again() { SurfaceKeep k = keep; stop(); if (k != null) attach(k); }
    void stop() { drop(); if (page != null) page.close(); page = null; ready = false; nav = null; list = null; }
    void permission(boolean yes) { if (page != null) page.permission(yes); }

    void ask(Object... kv) { try { JSONObject o = new JSONObject(); for (int i = 0; i < kv.length; i += 2) o.put((String) kv[i], kv[i + 1]); if (ready && page != null) page.send(o); else before.add(o); } catch (JSONException e) { /* cannot be */ } }
    void go(Item x, boolean sim) { fail = null; if (x.at) ask("c", "go", "id", x.id, "name", x.name, "sim", sim, "p", point(x)); else ask("c", "go", "id", x.id, "sim", sim); }
    private static JSONArray point(Item x) { try { return new JSONArray().put(x.lon).put(x.lat); } catch (JSONException e) { return new JSONArray(); } }
    void dark(boolean on) { if (dark != null && dark == on) return; dark = on; ask("c", "dark", "on", on); }

    void got(JSONObject m) {
        String t = m.optString("t");
        switch (t) {
            case "ready": {
                ready = true; terms = m.optBoolean("terms"); map = m.optBoolean("map"); voice = m.optBoolean("voice", true); w = m.optInt("w"); JSONObject r = m.optJSONObject("rest"); restTitle = r == null ? null : r.optString("title"); restText = r == null ? null : r.optString("text"); if (!m.optBoolean("driving")) nav = null;
                List<JSONObject> b = new ArrayList<>(before); before.clear(); if (dark != null) ask("c", "dark", "on", dark); size(); for (JSONObject o : b) if (page != null) page.send(o); if (terms && r == null) ask("c", "list"); break; }
            case "list": list = items(m); break;
            case "found": hits = items(m); found = true; break;
            case "busy": busy = m.optBoolean("on"); break;
            case "fail": fail = m.optString("text"); busy = false; break;
            case "ask": asked = true; break;
            case "nav": { Nav n = new Nav(); n.d = m.isNull("d") ? -1 : m.optInt("d", -1); n.arrow = !m.isNull("a"); n.a = m.optInt("a"); n.left = m.isNull("left") ? -1 : m.optInt("left", -1); n.min = m.isNull("min") ? -1 : m.optInt("min", -1); n.off = m.optBoolean("off"); n.sim = m.optBoolean("sim"); n.text = m.optString("text"); n.turn = m.optString("turn"); n.name = m.optString("name"); n.then = m.optString("then"); nav = n; busy = false; break; }
            case "end": nav = null; t = m.optBoolean("done") ? "arrived" : "end"; break;
            case "gone": { Page p = page; page = null; ready = false; SurfaceKeep k = keep; drop(); if (p != null) p.close(); if (k != null) attach(k); break; }
            default: break;
        }
        changed.accept(t);
    }

    private static List<Item> items(JSONObject m) {
        List<Item> out = new ArrayList<>(); JSONArray a = m.optJSONArray("items");
        for (int i = 0; a != null && i < a.length(); i++) { JSONObject o = a.optJSONObject(i); if (o == null || o.optString("name").isEmpty()) continue; Item x = new Item(); x.id = o.optString("id"); x.name = o.optString("name"); x.tag = o.optString("tag"); x.sub = o.optString("sub"); x.km = o.isNull("km") ? -1 : o.optDouble("km", -1); x.away = o.isNull("away") ? -1 : o.optDouble("away", -1); x.mil = o.optDouble("mil", 0); x.min = o.isNull("min") ? -1 : o.optInt("min", -1); x.mine = o.optBoolean("mine");
            JSONArray p = o.optJSONArray("p"); if (p != null && p.length() == 2) { x.lon = p.optDouble(0); x.lat = p.optDouble(1); x.at = x.id.matches("f\\d+"); } out.add(x); }
        return out;
    }

    // ---- the surface
    private static final class SurfaceKeep { android.view.Surface s; int w, h, dpi; }
    private SurfaceKeep keep;
    @Override public void onSurfaceAvailable(@NonNull SurfaceContainer c) { if (c.getSurface() == null || c.getWidth() <= 0 || c.getHeight() <= 0) return; SurfaceKeep k = new SurfaceKeep(); k.s = c.getSurface(); k.w = c.getWidth(); k.h = c.getHeight(); k.dpi = Math.max(120, c.getDpi()); attach(k); }
    private void attach(SurfaceKeep k) {
        if (display != null && shown != null && page != null) { boolean same = keep != null && keep.w == k.w && keep.h == k.h && keep.dpi == k.dpi; keep = k; if (!same) display.resize(k.w, k.h, k.dpi); display.setSurface(k.s); size(); if (ready) ask("c", "again"); return; }      // the same display, on the new surface: nothing is taken apart
        drop(); keep = k;
        display = context.getSystemService(DisplayManager.class).createVirtualDisplay("Masei", k.w, k.h, k.dpi, k.s, DisplayManager.VIRTUAL_DISPLAY_FLAG_OWN_CONTENT_ONLY | DisplayManager.VIRTUAL_DISPLAY_FLAG_PRESENTATION); if (display == null) return;
        Display d = display.getDisplay(); shown = new Presentation(context, d); FrameLayout f = new FrameLayout(shown.getContext()); start(shown.getContext()); if (page == null) return; page.in(shown.getContext()); f.addView(page.view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)); shown.setContentView(f);
        try { shown.show(); } catch (RuntimeException e) { drop(); return; } size();
    }
    /** Another app is in front: the page lives on without a surface, and the voice of the drive goes on. */
    @Override public void onSurfaceDestroyed(@NonNull SurfaceContainer c) { if (display != null) display.setSurface(null); }
    private void drop() {
        keep = null; if (page != null && page.view.getParent() instanceof ViewGroup) ((ViewGroup) page.view.getParent()).removeView(page.view); if (page != null) page.in(context);
        if (shown != null) try { shown.dismiss(); } catch (RuntimeException e) { /* gone already */ } shown = null; if (display != null) display.release(); display = null;
    }
    @Override public void onStableAreaChanged(@NonNull Rect r) { if (box == null) { box = r; size(); } }
    @Override public void onVisibleAreaChanged(@NonNull Rect r) { box = r; size(); }
    private void size() { if (box == null || keep == null || !ready || box.width() <= 0) return; ask("c", "box", "l", part(box.left, keep.w), "t", part(box.top, keep.h), "r", part(keep.w - box.right, keep.w), "b", part(keep.h - box.bottom, keep.h)); }
    private static double part(float v, int of) { return Math.max(0, Math.min(1, v / of)); }
    @Override public void onScroll(float x, float y) { ask("c", "pan", "x", keep == null ? 0.0 : (double) x / keep.w, "y", keep == null ? 0.0 : (double) y / keep.h); }
    @Override public void onFling(float x, float y) { }
    @Override public void onScale(float x, float y, float f) { if (f > 0) ask("c", "scale", "by", (double) f); }
    static boolean isDark(Configuration c) { return (c.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES; }
}
