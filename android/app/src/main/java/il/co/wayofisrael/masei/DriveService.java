package il.co.wayofisrael.masei;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.net.Uri;
import android.os.Build;
import android.os.IBinder;
import androidx.car.app.notification.CarAppExtender;
import androidx.car.app.notification.CarPendingIntent;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import androidx.core.app.ServiceCompat;
import androidx.core.content.ContextCompat;

/** While a drive goes on in the car: the line that says so on the phone, the next turn for whoever is in another app, and the right to go on hearing the position. */
public class DriveService extends Service {
    private static final String CH = "drive", HELP = "help"; private static final int ID = 7, HELP_ID = 8; private static String text = "", title = ""; private static boolean loud, on;

    private static void channels(Context c) { NotificationManager m = c.getSystemService(NotificationManager.class); NotificationChannel a = new NotificationChannel(CH, "הנחיות נסיעה", NotificationManager.IMPORTANCE_HIGH); a.setSound(null, null); a.enableVibration(false); m.createNotificationChannel(a); m.createNotificationChannel(new NotificationChannel(HELP, "חילוץ", NotificationManager.IMPORTANCE_HIGH)); }
    private static PendingIntent phone(Context c, String hash) { return PendingIntent.getActivity(c, hash.hashCode(), new Intent(c, MainActivity.class).setAction(Intent.ACTION_VIEW).setData(Uri.parse(Place.APP + hash)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT); }

    private static Notification make(Context c) {
        CarAppExtender.Builder car = new CarAppExtender.Builder().setContentTitle(text).setContentText(title).setImportance(loud ? NotificationManagerCompat.IMPORTANCE_HIGH : NotificationManagerCompat.IMPORTANCE_LOW);
        try { car.setContentIntent(CarPendingIntent.getCarApp(c, 1, new Intent(Intent.ACTION_VIEW).setComponent(new android.content.ComponentName(c, MaseiCarService.class)), 0)); } catch (RuntimeException e) { /* a tap does nothing, and the turn is still shown */ }
        return new NotificationCompat.Builder(c, CH).setSmallIcon(R.drawable.ic_note).setContentTitle(text.isEmpty() ? "בדרך" : text).setContentText(title).setOngoing(true).setOnlyAlertOnce(!loud).setCategory(NotificationCompat.CATEGORY_NAVIGATION).setContentIntent(phone(c, "")).extend(car.build()).build();
    }

    static void show(Context c, String words, String where, boolean turn) {
        text = words; title = where; loud = turn; channels(c);
        if (!on) { on = true; try { ContextCompat.startForegroundService(c, new Intent(c, DriveService.class)); return; } catch (RuntimeException e) { /* not allowed now: the turn is shown all the same */ } }
        put(c, ID, make(c));
    }
    static void off(Context c) { on = false; c.stopService(new Intent(c, DriveService.class)); NotificationManagerCompat.from(c).cancel(ID); }
    static void help(Context c) { channels(c); put(c, HELP_ID, new NotificationCompat.Builder(c, HELP).setSmallIcon(R.drawable.ic_note).setContentTitle("בקשת חילוץ").setContentText("נוגעים כאן, וממשיכים בטלפון.").setAutoCancel(true).setPriority(NotificationCompat.PRIORITY_HIGH).setContentIntent(phone(c, "#sos")).build()); }
    private static void put(Context c, int id, Notification n) { try { NotificationManagerCompat.from(c).notify(id, n); } catch (SecurityException e) { /* notifications were not allowed */ } }

    @Override public int onStartCommand(Intent i, int flags, int id) { channels(this); try { ServiceCompat.startForeground(this, ID, make(this), Build.VERSION.SDK_INT >= 29 ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0); } catch (RuntimeException e) { stopSelf(); } return START_NOT_STICKY; }
    @Override public IBinder onBind(Intent i) { return null; }
}
