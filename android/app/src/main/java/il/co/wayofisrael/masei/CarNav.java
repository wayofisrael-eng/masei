package il.co.wayofisrael.masei;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import androidx.annotation.NonNull;
import androidx.car.app.CarContext;
import androidx.car.app.Screen;
import androidx.car.app.model.Action;
import androidx.car.app.model.ActionStrip;
import androidx.car.app.model.CarColor;
import androidx.car.app.model.CarIcon;
import androidx.car.app.model.DateTimeWithZone;
import androidx.car.app.model.Distance;
import androidx.car.app.model.Template;
import androidx.car.app.navigation.model.Maneuver;
import androidx.car.app.navigation.model.MessageInfo;
import androidx.car.app.navigation.model.NavigationTemplate;
import androidx.car.app.navigation.model.RoutingInfo;
import androidx.car.app.navigation.model.Step;
import androidx.car.app.navigation.model.TravelEstimate;
import androidx.core.graphics.drawable.IconCompat;
import java.util.TimeZone;

/** The drive: the next turn, how far, the hour of arrival, and the map behind them. */
final class CarNav extends Screen implements CarDrive.Told {
    private final CarDrive drive; private boolean began;
    CarNav(CarContext c, CarDrive d) { super(c); drive = d; getLifecycle().addObserver(new androidx.lifecycle.DefaultLifecycleObserver() { @Override public void onDestroy(@NonNull androidx.lifecycle.LifecycleOwner o) { drive.halt(); } }); }

    @Override public void told(String what) { if (what.equals("nav")) began = true; if (what.equals("fail") || began && (what.equals("end") || what.equals("arrived")) || what.equals("ready") && began && drive.map.nav == null) { finish(); return; } if (what.equals("nav") || what.equals("ready") || what.equals("busy")) invalidate(); }

    static int rounded(int m) { return m >= 1000 ? m : m >= 300 ? Math.round(m / 50f) * 50 : Math.max(0, Math.round(m / 10f) * 10); }
    static Distance far(int m) { return m >= 1000 ? Distance.create(Math.round(m / 100f) / 10.0, Distance.UNIT_KILOMETERS_P1) : Distance.create(rounded(m), Distance.UNIT_METERS); }
    static String words(int m) { return m >= 1000 ? String.format(java.util.Locale.US, "%.1f ק\"מ", m / 1000f) : rounded(m) + " מ'"; }
    static TravelEstimate estimate(int m, long sec) { return new TravelEstimate.Builder(far(m), DateTimeWithZone.create(System.currentTimeMillis() + sec * 1000, TimeZone.getTimeZone("Asia/Jerusalem"))).setRemainingTimeSeconds(sec).build(); }

    static int kind(CarMap.Nav n) {
        if (n.off || !n.arrow) return n.off ? Maneuver.TYPE_UNKNOWN : Maneuver.TYPE_STRAIGHT; int a = n.a, b = Math.abs(a); boolean r = a > 0;
        if (n.turn.equals("rb")) return Maneuver.TYPE_ROUNDABOUT_ENTER_AND_EXIT_CCW;                         // in Israel one goes around it against the clock
        if (n.turn.equals("ex")) return r ? Maneuver.TYPE_OFF_RAMP_NORMAL_RIGHT : Maneuver.TYPE_OFF_RAMP_NORMAL_LEFT;
        return b < 20 ? Maneuver.TYPE_STRAIGHT : b < 45 ? r ? Maneuver.TYPE_TURN_SLIGHT_RIGHT : Maneuver.TYPE_TURN_SLIGHT_LEFT : b < 120 ? r ? Maneuver.TYPE_TURN_NORMAL_RIGHT : Maneuver.TYPE_TURN_NORMAL_LEFT : r ? Maneuver.TYPE_TURN_SHARP_RIGHT : Maneuver.TYPE_TURN_SHARP_LEFT;
    }
    static CarIcon arrow(CarContext c, int deg) { Drawable d = c.getDrawable(R.drawable.ic_arrow); Bitmap b = Bitmap.createBitmap(128, 128, Bitmap.Config.ARGB_8888); Canvas v = new Canvas(b); v.rotate(deg, 64, 64); if (d != null) { d.setBounds(14, 14, 114, 114); d.draw(v); } return new CarIcon.Builder(IconCompat.createWithBitmap(b)).build(); }
    static Step step(CarContext c, CarMap.Nav n) { int k = kind(n); Maneuver.Builder m = new Maneuver.Builder(k).setIcon(arrow(c, n.arrow ? n.a : 0)); if (k == Maneuver.TYPE_ROUNDABOUT_ENTER_AND_EXIT_CCW) m.setRoundaboutExitNumber(1); return new Step.Builder(n.text.isEmpty() ? "ממשיכים במסלול" : n.text).setManeuver(m.build()).build(); }

    @NonNull @Override public Template onGetTemplate() {
        CarContext c = getCarContext(); CarMap m = drive.map; CarMap.Nav n = m.nav;
        NavigationTemplate.Builder t = new NavigationTemplate.Builder().setBackgroundColor(CarColor.createCustom(0xFF13204A, 0xFF0E1836));
        t.setActionStrip(new ActionStrip.Builder().addAction(new Action.Builder().setIcon(CarHome.icon(c, m.voice ? R.drawable.ic_voice : R.drawable.ic_mute)).setOnClickListener(() -> m.ask("c", "mute", "on", m.voice)).build()).addAction(new Action.Builder().setTitle("חילוץ").setOnClickListener(() -> getScreenManager().push(new CarHelp(c))).build()).addAction(new Action.Builder().setTitle("סיום").setOnClickListener(this::finish).build()).build());
        t.setMapActionStrip(new ActionStrip.Builder().addAction(Action.PAN).addAction(tool(R.drawable.ic_center, () -> m.ask("c", "center"))).addAction(tool(R.drawable.ic_plus, () -> m.ask("c", "zoom", "by", 1))).addAction(tool(R.drawable.ic_minus, () -> m.ask("c", "zoom", "by", -1))).build());
        if (n == null) return t.setNavigationInfo(new RoutingInfo.Builder().setLoading(true).build()).build();
        if (n.d >= 0) t.setNavigationInfo(new RoutingInfo.Builder().setCurrentStep(step(c, n), far(n.d)).build()); else t.setNavigationInfo(new MessageInfo.Builder(n.text.isEmpty() ? "ממשיכים במסלול" : n.text).build());
        if (n.left >= 0 && n.min >= 0) t.setDestinationTravelEstimate(estimate(n.left, n.min * 60L));
        return t.build();
    }
    private Action tool(int icon, Runnable r) { return new Action.Builder().setIcon(CarHome.icon(getCarContext(), icon)).setOnClickListener(r::run).build(); }
}
