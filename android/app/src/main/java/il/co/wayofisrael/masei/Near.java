package il.co.wayofisrael.masei;

import android.Manifest;
import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.bluetooth.le.AdvertiseData;
import android.bluetooth.le.AdvertisingSet;
import android.bluetooth.le.AdvertisingSetCallback;
import android.bluetooth.le.AdvertisingSetParameters;
import android.bluetooth.le.BluetoothLeAdvertiser;
import android.bluetooth.le.BluetoothLeScanner;
import android.bluetooth.le.ScanCallback;
import android.bluetooth.le.ScanRecord;
import android.bluetooth.le.ScanResult;
import android.bluetooth.le.ScanSettings;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/**
 * "Who drives near you", with no reception: a few bytes that this phone calls out over Bluetooth, and those of others that it hears. No connection, no pairing, no place, and nothing is kept.
 * Only while the page asked for it, and only while Masei is on the screen.
 */
@SuppressLint("MissingPermission")
final class Near {
    static final ParcelUuid WORD = ParcelUuid.fromString("6d617365-692d-4e65-6172-000000000001"), NAME = ParcelUuid.fromString("6d617365-692d-4e65-6172-000000000002");
    interface Heard { void on(String word, String name, int strength); }
    private final Context app; private final Heard heard; private final Consumer<String> state; private final Handler main = new Handler(Looper.getMainLooper());
    private BluetoothLeAdvertiser out; private BluetoothLeScanner in; private final List<AdvertisingSetCallback> sets = new ArrayList<>(); private byte[] word, name; private boolean on;

    Near(Context c, Heard h, Consumer<String> s) { app = c.getApplicationContext(); heard = h; state = s; }

    static boolean has(Context c) { return c.getPackageManager().hasSystemFeature(PackageManager.FEATURE_BLUETOOTH_LE); }
    static String[] needs() { return Build.VERSION.SDK_INT >= 31 ? new String[]{Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_ADVERTISE} : new String[]{Manifest.permission.ACCESS_FINE_LOCATION}; }
    static boolean allowed(Context c) { for (String p : needs()) if (c.checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false; return true; }

    /** Hex from the page to bytes; null when it is not ours. */
    static byte[] bytes(String hex, int most) {
        if (hex == null || hex.length() % 2 != 0 || hex.length() / 2 > most || !hex.matches("[0-9a-f]*")) return null; byte[] b = new byte[hex.length() / 2];
        for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(hex.substring(2 * i, 2 * i + 2), 16); return b;
    }
    static String hex(byte[] b) { StringBuilder s = new StringBuilder(); if (b != null) for (byte x : b) s.append(String.format("%02x", x & 255)); return s.toString(); }

    void say(String w, String n) { byte[] a = bytes(w, 8), z = bytes(n, 11); if (a == null || a.length != 8 || z == null) return; word = a; name = z; on = true; start(); }
    void stop() { on = false; word = null; quiet(); }
    void pause() { quiet(); }
    void resume() { if (on) start(); }

    private void start() {
        if (!allowed(app)) { state.accept("denied"); return; }
        BluetoothManager m = app.getSystemService(BluetoothManager.class); BluetoothAdapter a = m == null ? null : m.getAdapter();
        if (a == null) { state.accept("no"); return; }
        if (!a.isEnabled()) { state.accept("off"); return; }
        try { speak(a); if (in == null) listen(a); state.accept(out == null || in == null ? "no" : "on"); } catch (RuntimeException e) { quiet(); state.accept("no"); }
    }

    private void speak(BluetoothAdapter a) {
        hush(); out = a.getBluetoothLeAdvertiser(); if (out == null) return;
        AdvertiseData w = new AdvertiseData.Builder().addServiceData(WORD, word).build(), n = name.length == 0 ? null : new AdvertiseData.Builder().addServiceData(NAME, name).build();
        // what every phone hears
        set(new AdvertisingSetParameters.Builder().setLegacyMode(true).setConnectable(false).setScannable(true).setInterval(AdvertisingSetParameters.INTERVAL_MEDIUM).setTxPowerLevel(AdvertisingSetParameters.TX_POWER_HIGH).build(), w, n);
        // and the slower, farther way, on phones that have it
        if (a.isLeCodedPhySupported() && a.isLeExtendedAdvertisingSupported()) {
            AdvertiseData.Builder both = new AdvertiseData.Builder().addServiceData(WORD, word); if (name.length > 0) both.addServiceData(NAME, name);
            set(new AdvertisingSetParameters.Builder().setLegacyMode(false).setConnectable(false).setScannable(false).setPrimaryPhy(BluetoothDevice.PHY_LE_CODED).setSecondaryPhy(BluetoothDevice.PHY_LE_CODED).setInterval(AdvertisingSetParameters.INTERVAL_MEDIUM).setTxPowerLevel(AdvertisingSetParameters.TX_POWER_HIGH).build(), both.build(), null);
        }
    }
    private void set(AdvertisingSetParameters p, AdvertiseData d, AdvertiseData more) {
        boolean first = sets.isEmpty(); AdvertisingSetCallback cb = new AdvertisingSetCallback() { @Override public void onAdvertisingSetStarted(AdvertisingSet s, int power, int status) { if (first && status != ADVERTISE_SUCCESS) main.post(() -> { if (on) state.accept("no"); }); } };
        try { out.startAdvertisingSet(p, d, more, null, null, cb); sets.add(cb); } catch (RuntimeException e) { if (first) throw e; }
    }

    private final ScanCallback ear = new ScanCallback() {
        @Override public void onScanResult(int type, ScanResult r) {
            ScanRecord k = r.getScanRecord(); byte[] w = k == null ? null : k.getServiceData(WORD); if (w == null || w.length != 8) return;
            byte[] n = k.getServiceData(NAME); String a = hex(w), z = n == null || n.length > 11 ? "" : hex(n); int s = r.getRssi(); main.post(() -> { if (on) heard.on(a, z, s); });
        }
        @Override public void onScanFailed(int code) { main.post(() -> { if (on) state.accept("no"); }); }
    };
    private void listen(BluetoothAdapter a) {
        in = a.getBluetoothLeScanner(); if (in == null) return;
        ScanSettings.Builder s = new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_BALANCED); if (a.isLeCodedPhySupported()) s.setLegacy(false).setPhy(ScanSettings.PHY_LE_ALL_SUPPORTED); in.startScan(null, s.build(), ear);
    }
    private void hush() { if (out != null) for (AdvertisingSetCallback c : sets) try { out.stopAdvertisingSet(c); } catch (RuntimeException e) { /* Bluetooth went off */ } sets.clear(); }
    private void quiet() { hush(); if (in != null) try { in.stopScan(ear); } catch (RuntimeException e) { /* Bluetooth went off */ } in = null; }
}
