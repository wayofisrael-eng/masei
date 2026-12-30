package il.co.wayofisrael.masei;

import android.content.Intent;
import android.net.Uri;
import androidx.annotation.NonNull;
import androidx.car.app.CarContext;
import androidx.car.app.CarToast;
import androidx.car.app.Screen;
import androidx.car.app.model.Action;
import androidx.car.app.model.ParkedOnlyOnClickListener;
import androidx.car.app.model.Template;

/** Help. In danger, a call; stuck, the request goes out from the phone, when the car stands. */
final class CarHelp extends Screen {
    CarHelp(CarContext c) { super(c); }
    @NonNull @Override public Template onGetTemplate() {
        CarContext c = getCarContext();
        return CarHome.message("חילוץ", "נתקעתם? עוצרים במקום בטוח, ורק כשהרכב עומד ממשיכים בטלפון: שם שולחים בקשת חילוץ למתנדבים. סכנת חיים: 101 או 100.", true,
            new Action.Builder().setTitle("להמשיך בטלפון").setOnClickListener(ParkedOnlyOnClickListener.create(() -> { DriveService.help(c); CarToast.makeText(c, "בטלפון מחכה הודעה. נוגעים בה.", CarToast.LENGTH_LONG).show(); })).build(),
            new Action.Builder().setTitle("חיוג 100").setOnClickListener(() -> { try { c.startCarApp(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:100"))); } catch (RuntimeException e) { CarToast.makeText(c, "מחייגים 100 מהטלפון.", CarToast.LENGTH_LONG).show(); } }).build());
    }
}
