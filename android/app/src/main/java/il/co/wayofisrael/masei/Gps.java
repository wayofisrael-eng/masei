package il.co.wayofisrael.masei;

import android.Manifest;
import android.annotation.SuppressLint;
import android.content.Context;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Looper;
import java.util.function.Consumer;

/** The position, once a second, from the phone itself. It goes to the page and nowhere else. */
final class Gps {
    private final Context context; private final LocationManager manager; private LocationListener listener;
    Gps(Context c) { context = c.getApplicationContext(); manager = context.getSystemService(LocationManager.class); }

    static boolean allowed(Context c) { return c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED || c.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED; }

    @SuppressLint("MissingPermission")
    boolean start(Consumer<Location> to) {
        if (listener != null) return true;
        if (!allowed(context) || manager == null) return false;
        String by = Build.VERSION.SDK_INT >= 31 && manager.hasProvider(LocationManager.FUSED_PROVIDER) ? LocationManager.FUSED_PROVIDER : LocationManager.GPS_PROVIDER;
        LocationListener l = new LocationListener() {
            @Override public void onLocationChanged(Location at) { to.accept(at); }
            @Override public void onProviderEnabled(String p) { }
            @Override public void onProviderDisabled(String p) { }
            @Override @Deprecated public void onStatusChanged(String p, int s, android.os.Bundle b) { }
        };
        try { manager.requestLocationUpdates(by, 1000, 0, l, Looper.getMainLooper()); listener = l; Location last = manager.getLastKnownLocation(by); if (last != null && System.currentTimeMillis() - last.getTime() < 60000) to.accept(last); return true; }
        catch (RuntimeException e) { return false; }
    }

    void stop() { if (listener != null) manager.removeUpdates(listener); listener = null; }
}
