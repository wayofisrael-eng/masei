package il.co.wayofisrael.masei;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.PixelFormat;
import android.media.Image;
import android.media.ImageReader;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import androidx.car.app.SurfaceContainer;
import java.io.File;
import java.io.FileOutputStream;

/** For the tests only: a stand-in for the car's screen. It gives the map a surface, as a car does, sets out on a simulated drive, and keeps pictures of what was drawn. */
public class CarProbe extends Activity {
    private CarMap map; private ImageReader r; private Image last; private final Handler h = new Handler(Looper.getMainLooper()); private int nav; private boolean went;
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); r = ImageReader.newInstance(1280, 720, PixelFormat.RGBA_8888, 4); r.setOnImageAvailableListener(x -> { Image i = x.acquireLatestImage(); if (i != null) { if (last != null) last.close(); last = i; } }, h);
        map = new CarMap(this); map.onChange(t -> { if (t.equals("nav")) { if (nav++ % 5 == 0 && map.nav != null) Log.i("MaseiProbe", "nav " + map.nav.d + " " + map.nav.text + " left " + map.nav.left + " min " + map.nav.min); } else Log.i("MaseiProbe", t + (map.list == null ? "" : " " + map.list.size()) + (map.fail == null ? "" : " " + map.fail) + " terms " + map.terms + " wide " + map.w);
            if (t.equals("list") && !went && map.list.size() > 0) { went = true; shot("list", 6000); h.postDelayed(() -> map.go(map.list.get(0), true), 7000); shot("drive", 30000); h.postDelayed(() -> map.dark(true), 31000); shot("dark", 42000); h.postDelayed(() -> map.onSurfaceDestroyed(new SurfaceContainer(r.getSurface(), 1280, 720, 160)), 44000); h.postDelayed(() -> map.onSurfaceAvailable(new SurfaceContainer(r.getSurface(), 1280, 720, 160)), 50000); shot("again", 64000); h.postDelayed(() -> map.ask("c", "stop"), 66000); } });
        map.onSurfaceAvailable(new SurfaceContainer(r.getSurface(), 1280, 720, 160)); map.onVisibleAreaChanged(new android.graphics.Rect(420, 90, 1260, 700));
    }
    private void shot(String name, long ms) {
        h.postDelayed(() -> {
            if (last == null) { Log.i("MaseiProbe", "no picture " + name); return; }
            try { Image.Plane p = last.getPlanes()[0]; Bitmap m = Bitmap.createBitmap(p.getRowStride() / p.getPixelStride(), last.getHeight(), Bitmap.Config.ARGB_8888); p.getBuffer().rewind(); m.copyPixelsFromBuffer(p.getBuffer()); File f = new File(getExternalFilesDir(null), "car_" + name + ".png"); try (FileOutputStream o = new FileOutputStream(f)) { m.compress(Bitmap.CompressFormat.PNG, 90, o); }
                java.util.HashSet<Integer> c = new java.util.HashSet<>(); for (int x = 430; x < 1250; x += 10) for (int y = 100; y < 690; y += 10) c.add(m.getPixel(x, y) & 0xFFF0F0F0); Log.i("MaseiProbe", "picture " + name + " colours " + c.size()); } catch (Exception e) { Log.i("MaseiProbe", "picture failed " + e); } }, ms);
    }
    @Override protected void onDestroy() { super.onDestroy(); map.stop(); }
}
