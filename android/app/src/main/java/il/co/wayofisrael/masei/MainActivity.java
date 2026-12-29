package il.co.wayofisrael.masei;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Toast;
import java.util.ArrayList;
import java.util.List;

/**
 * Opens Masei, and nothing more: no wrapper and no screen of its own. First the Masei that was already saved from Chrome (full screen, with
 * everything that is kept in it), then Chrome, then any browser. One that refuses to open gives way to the next.
 */
public class MainActivity extends Activity {
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        String to = Place.APP;
        try { String got = read(getIntent()); if (got != null) to = got; } catch (RuntimeException e) { /* what came from another app could not be read: Masei opens as usual */ }
        if (!open(Uri.parse(to))) Toast.makeText(getApplicationContext(), "לא נמצא דפדפן שפותח את מסעי. מתקינים Chrome ומנסים שוב.", Toast.LENGTH_LONG).show();
        finish();
    }

    private static String read(Intent in) {
        if (in == null) return null;
        if (!Intent.ACTION_SEND.equals(in.getAction())) return in.getData() == null ? null : Place.read(in.getDataString());
        CharSequence t = in.getCharSequenceExtra(Intent.EXTRA_TEXT);
        if (t == null) return null;
        String s = t.toString().trim(), got = Place.read(s);
        return got != null || s.isEmpty() || s.length() >= 80 || s.contains("://") ? got : Place.search(s);
    }

    private boolean open(Uri to) {
        List<String> order = new ArrayList<>();
        for (ResolveInfo r : getPackageManager().queryIntentActivities(view(to), 0)) if (r.activityInfo.packageName.startsWith("org.chromium.webapk.")) order.add(r.activityInfo.packageName);
        order.add("com.android.chrome"); order.add(null);
        for (String p : order) try { startActivity(view(to).setPackage(p)); return true; } catch (RuntimeException e) { /* the next one */ }
        return false;
    }

    private static Intent view(Uri to) { return new Intent(Intent.ACTION_VIEW, to).addCategory(Intent.CATEGORY_BROWSABLE).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); }
}
