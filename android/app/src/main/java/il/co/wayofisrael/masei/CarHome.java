package il.co.wayofisrael.masei;

import android.Manifest;
import androidx.annotation.NonNull;
import androidx.car.app.CarContext;
import androidx.car.app.Screen;
import androidx.car.app.constraints.ConstraintManager;
import androidx.car.app.model.Action;
import androidx.car.app.model.ActionStrip;
import androidx.car.app.model.CarIcon;
import androidx.car.app.model.Header;
import androidx.car.app.model.ItemList;
import androidx.car.app.model.ListTemplate;
import androidx.car.app.model.MessageTemplate;
import androidx.car.app.model.ParkedOnlyOnClickListener;
import androidx.car.app.model.Row;
import androidx.car.app.model.Template;
import androidx.car.app.navigation.model.MapController;
import androidx.car.app.navigation.model.MapWithContentTemplate;
import androidx.core.graphics.drawable.IconCompat;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/** The first screen: the routes, nearest first, beside the map. */
class CarHome extends Screen implements CarDrive.Told {
    final CarDrive drive; private boolean late;
    CarHome(CarContext c, CarDrive d) { super(c); drive = d; new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> { late = true; if (!drive.map.ready) invalidate(); }, 25000); }

    @Override public void told(String what) { if (!what.equals("toast") && !what.equals("found") && !what.equals("busy")) invalidate(); }

    static CarIcon icon(CarContext c, int id) { return new CarIcon.Builder(IconCompat.createWithResource(c, id)).build(); }
    static Header head(String t, boolean back) { return new Header.Builder().setTitle(t).setStartHeaderAction(back ? Action.BACK : Action.APP_ICON).build(); }
    static Template message(String title, String text, boolean back, Action... a) { MessageTemplate.Builder b = new MessageTemplate.Builder(text).setHeader(head(title, back)); for (Action x : a) b.addAction(x); return b.build(); }

    @NonNull @Override public Template onGetTemplate() {
        CarContext c = getCarContext(); CarMap m = drive.map;
        if (!Page.works()) return message("ידיעת דרך", "כשהרכב עומד, מעדכנים בטלפון, בחנות, את Android System WebView.", false);
        if (!Gps.allowed(c)) return message("ידיעת דרך", "כדי להנחות אתכם, מסעי צריכה את המיקום. עוצרים במקום בטוח ומאשרים בטלפון.", false, new Action.Builder().setTitle("לאשר בטלפון").setOnClickListener(ParkedOnlyOnClickListener.create(() -> c.requestPermissions(Arrays.asList(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION), (yes, no) -> { m.permission(!yes.isEmpty()); invalidate(); }))).build());
        if (!m.ready) return late ? message("ידיעת דרך", "המפה עוד לא נפתחה. בפעם הראשונה צריך קליטה.", false, new Action.Builder().setTitle("מנסים שוב").setOnClickListener(() -> { late = false; m.stop(); m.start(); invalidate(); }).build()) : list(null, true);
        if (!m.terms) return message("לפני שמתחילים", "כשהרכב עומד, פותחים את \"ידיעת דרך\" בטלפון ומאשרים את התנאים. פעם אחת.", false, new Action.Builder().setTitle("אישרתי").setOnClickListener(() -> m.ask("c", "hello")).build());
        if (m.restTitle != null) return message(m.restTitle, m.restText + " בסכנת חיים מחייגים 101 או 100.", false, new Action.Builder().setTitle("חירום").setOnClickListener(() -> getScreenManager().push(new CarHelp(c))).build());
        return list(m.list, m.list == null);
    }

    static String numbers(CarMap.Item x) { StringBuilder s = new StringBuilder(); if (x.km > 0) s.append(String.format(Locale.US, "%.0f", x.km)).append(" ק\"מ"); if (x.away >= 0) s.append(s.length() > 0 ? " · " : "").append(x.away < 0.4 ? "אתם כאן" : "במרחק " + String.format(Locale.US, x.away < 10 ? "%.1f" : "%.0f", x.away) + " ק\"מ"); return s.toString(); }
    static Row row(CarContext c, CarMap.Item x, Runnable on) { Row.Builder r = new Row.Builder().setTitle(x.name).setImage(icon(c, x.at ? R.drawable.ic_place : R.drawable.ic_route)).setBrowsable(true).setOnClickListener(on::run); String a = !x.tag.isEmpty() ? x.tag : x.sub, b = numbers(x); if (!a.isEmpty()) r.addText(a); if (!b.isEmpty()) r.addText(b); return r.build(); }

    private Template list(List<CarMap.Item> items, boolean wait) {
        CarContext c = getCarContext(); ListTemplate.Builder l = new ListTemplate.Builder().setHeader(head("לאן נוסעים?", false)); if (wait) l.setLoading(true);
        else { int max = c.getCarService(ConstraintManager.class).getContentLimit(ConstraintManager.CONTENT_LIMIT_TYPE_LIST); ItemList.Builder b = new ItemList.Builder().setNoItemsMessage("אין כאן עדיין מסלולים."); for (int i = 0; i < items.size() && i < max; i++) { CarMap.Item x = items.get(i); b.addItem(row(c, x, () -> getScreenManager().push(new CarRoute(c, drive, x)))); } l.setSingleList(b.build()); }
        ActionStrip strip = new ActionStrip.Builder().addAction(new Action.Builder(Action.PAN).build()).build(), top = new ActionStrip.Builder().addAction(new Action.Builder().setTitle("חיפוש").setOnClickListener(() -> getScreenManager().push(new CarFind(c, drive, ""))).build()).addAction(new Action.Builder().setTitle("חילוץ").setOnClickListener(() -> getScreenManager().push(new CarHelp(c))).build()).build();
        return c.getCarAppApiLevel() >= 7 ? new MapWithContentTemplate.Builder().setContentTemplate(l.build()).setActionStrip(top).setMapController(new MapController.Builder().setMapActionStrip(strip).build()).build() : l.setActionStrip(top).build();
    }
}
