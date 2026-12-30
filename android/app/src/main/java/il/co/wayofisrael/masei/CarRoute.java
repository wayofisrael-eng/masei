package il.co.wayofisrael.masei;

import androidx.annotation.NonNull;
import androidx.car.app.CarContext;
import androidx.car.app.Screen;
import androidx.car.app.model.Action;
import androidx.car.app.model.CarColor;
import androidx.car.app.model.Pane;
import androidx.car.app.model.PaneTemplate;
import androidx.car.app.model.Row;
import androidx.car.app.model.Template;
import androidx.car.app.navigation.model.MapWithContentTemplate;
import java.util.Locale;

/** Before setting out: what is known about the way, and that it was not checked by us. */
final class CarRoute extends Screen {
    private final CarDrive drive; private final CarMap.Item x;
    CarRoute(CarContext c, CarDrive d, CarMap.Item i) { super(c); drive = d; x = i; if (!i.at) d.map.ask("c", "show", "id", i.id); }
    @NonNull @Override public Template onGetTemplate() {
        CarContext c = getCarContext(); Pane.Builder p = new Pane.Builder(); String n = CarHome.numbers(x);
        if (!n.isEmpty()) p.addRow(new Row.Builder().setTitle(n).addText(x.min > 0 ? "כ-" + (x.min < 60 ? x.min + " דקות" : String.format(Locale.US, "%d:%02d שעות", x.min / 60, x.min % 60)) + " בתנועה, הערכה" : x.sub.isEmpty() ? "לפי המפה" : x.sub).build());
        if (x.mil > 0) p.addRow(new Row.Builder().setTitle(String.format(Locale.US, "%.1f", x.mil) + " ק\"מ בשטח צבאי, לפי המפה").addText("נכנסים רק אם תיאמתם מראש.").build());
        p.addRow(new Row.Builder().setTitle("המסלול לא נבדק").addText("המפה אינה אישור שהדרך פתוחה או מותרת. השטח קובע.").build());
        p.addAction(new Action.Builder().setTitle("יוצאים לדרך").setBackgroundColor(CarColor.BLUE).setOnClickListener(() -> drive.go(x, false)).build());
        if (!x.at && !x.id.equals("draft") && !x.id.equals("last")) p.addAction(new Action.Builder().setTitle("הדגמה").setOnClickListener(() -> drive.go(x, true)).build());
        PaneTemplate t = new PaneTemplate.Builder(p.build()).setHeader(CarHome.head(x.name, true)).build();
        return c.getCarAppApiLevel() >= 7 ? new MapWithContentTemplate.Builder().setContentTemplate(t).build() : t;
    }
}
