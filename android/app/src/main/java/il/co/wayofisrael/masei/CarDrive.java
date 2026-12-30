package il.co.wayofisrael.masei;

import android.content.Intent;
import android.content.res.Configuration;
import androidx.annotation.NonNull;
import androidx.car.app.AppManager;
import androidx.car.app.CarToast;
import androidx.car.app.Screen;
import androidx.car.app.ScreenManager;
import androidx.car.app.Session;
import androidx.car.app.navigation.NavigationManager;
import androidx.car.app.navigation.NavigationManagerCallback;
import androidx.car.app.navigation.model.Trip;
import androidx.lifecycle.DefaultLifecycleObserver;
import androidx.lifecycle.LifecycleOwner;

/** One connection to a car, from plugging in to unplugging. */
final class CarDrive extends Session implements DefaultLifecycleObserver {
    CarMap map; private boolean auto, driving, want; private CarMap.Item last; private NavigationManager nav; private String told = "";
    CarDrive() { getLifecycle().addObserver(this); }

    @NonNull @Override public Screen onCreateScreen(@NonNull Intent intent) {
        map = new CarMap(getCarContext()); map.onChange(this::changed); map.dark(getCarContext().isDarkMode());
        getCarContext().getCarService(AppManager.class).setSurfaceCallback(map);
        nav = getCarContext().getCarService(NavigationManager.class);
        nav.setNavigationManagerCallback(new NavigationManagerCallback() {
            @Override public void onStopNavigation() { halt(); }                                                        // another navigation app took over: no words, no turns, no voice
            @Override public void onAutoDriveEnabled() { auto = true; if (last != null) go(last, true); else if (map.list != null && !map.list.isEmpty()) go(map.list.get(0), true); else want = true; }
        });
        map.start(); CarHome home = new CarHome(getCarContext(), this); Screen first = asked(intent); if (first == null) return home;
        getCarContext().getCarService(ScreenManager.class).push(home); return first;
    }
    @Override public void onNewIntent(@NonNull Intent intent) { Screen s = asked(intent); if (s != null) { ScreenManager m = getCarContext().getCarService(ScreenManager.class); m.popToRoot(); m.push(s); } }
    @Override public void onCarConfigurationChanged(@NonNull Configuration c) { if (map != null) map.dark(getCarContext().isDarkMode()); }
    @Override public void onDestroy(@NonNull LifecycleOwner o) { finishTrip(); if (map != null) map.stop(); }

    /** "Navigate to", from the assistant or from another app. */
    private Screen asked(Intent in) {
        String u = in == null || in.getData() == null ? null : Place.read(in.getDataString()); double[] p = Place.at(u);
        if (p != null) { CarMap.Item x = new CarMap.Item(); x.id = "f"; x.name = Place.words(u, "n"); if (x.name.isEmpty()) x.name = "היעד"; x.sub = x.tag = ""; x.lat = p[0]; x.lon = p[1]; x.at = true; return new CarRoute(getCarContext(), this, x); }
        String q = Place.words(u, "q"); return q.isEmpty() ? null : new CarFind(getCarContext(), this, q);
    }

    void go(CarMap.Item x, boolean sim) { last = x; map.go(x, sim || auto); ScreenManager m = getCarContext().getCarService(ScreenManager.class); m.popToRoot(); m.push(new CarNav(getCarContext(), this)); }
    void halt() { map.ask("c", "stop"); finishTrip(); }
    void say(String text) { CarToast.makeText(getCarContext(), text, CarToast.LENGTH_LONG).show(); }

    private void finishTrip() { told = ""; if (!driving) return; driving = false; try { nav.navigationEnded(); } catch (RuntimeException e) { /* the car is gone */ } DriveService.off(getCarContext()); }
    private void trip() {
        CarMap.Nav n = map.nav; if (n == null) return;
        if (!driving) { driving = true; try { nav.navigationStarted(); } catch (RuntimeException e) { driving = false; return; } }
        try { Trip.Builder t = new Trip.Builder(); if (n.d >= 0) t.addStep(CarNav.step(getCarContext(), n), CarNav.estimate(n.d, n.min < 0 || n.left <= 0 ? 0 : Math.round(n.min * 60f * n.d / n.left))); else t.setLoading(true); if (n.d >= 0 && n.left >= 0) t.addDestination(new androidx.car.app.navigation.model.Destination.Builder().setName(n.name.isEmpty() ? "היעד" : n.name).build(), CarNav.estimate(n.left, Math.max(0, n.min) * 60L)); nav.updateTrip(t.build()); } catch (RuntimeException e) { /* the car asked to stop in the meantime */ }
        String words = n.text + "|" + (n.d < 0 ? "" : CarNav.words(n.d)); if (!words.equals(told)) { boolean turn = !told.startsWith(n.text + "|"); told = words; DriveService.show(getCarContext(), n.d < 0 ? n.text : CarNav.words(n.d) + ": " + n.text, n.name, turn); }
    }

    private void changed(String t) {
        switch (t) {
            case "nav": trip(); break;
            case "end": finishTrip(); break;
            case "arrived": finishTrip(); say("הגעתם."); break;
            case "fail": say(map.fail); break;
            case "list": if (want && map.list != null && !map.list.isEmpty()) { want = false; go(map.list.get(0), true); return; } break;
            default: break;
        }
        ScreenManager m = getCarContext().getCarService(ScreenManager.class); if (m.getStackSize() > 0 && m.getTop() instanceof Told) ((Told) m.getTop()).told(t);
    }
    /** A screen that hears what the page said. */
    interface Told { void told(String what); }
}
