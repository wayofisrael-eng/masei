package il.co.wayofisrael.masei;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import com.google.androidbrowserhelper.trusted.LauncherActivity;

/** Opens Masei in the browser that is on the phone, with everything that was already saved in it. A place from another app opens on the map. */
public class MainActivity extends LauncherActivity {
    private Uri target = Uri.parse(Place.APP);

    @Override protected void onCreate(Bundle state) {
        Intent in = getIntent();
        String got = null;
        if (in != null && Intent.ACTION_SEND.equals(in.getAction())) {
            CharSequence t = in.getCharSequenceExtra(Intent.EXTRA_TEXT); if (t != null) { got = Place.read(t.toString()); if (got == null && t.length() < 80 && !t.toString().contains("://")) got = Place.search(t.toString().trim()); }
        } else if (in != null && in.getData() != null) got = Place.read(in.getDataString());
        if (got != null) target = Uri.parse(got);
        setIntent(new Intent(this, MainActivity.class).setAction(Intent.ACTION_MAIN));      // what another app sent goes no further than the place that was read from it
        super.onCreate(state);
    }

    @Override protected Uri getLaunchingUrl() { return target; }
}
