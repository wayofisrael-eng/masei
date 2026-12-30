package il.co.wayofisrael.masei;

import static org.junit.Assert.*;

import android.Manifest;
import android.content.Intent;
import android.net.Uri;
import androidx.car.app.CarContext;
import androidx.car.app.model.Template;
import androidx.car.app.navigation.model.*;
import androidx.car.app.testing.ScreenController;
import androidx.car.app.testing.TestCarContext;
import androidx.lifecycle.Lifecycle;
import androidx.test.core.app.ApplicationProvider;
import org.json.JSONObject;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.Shadows;
import org.robolectric.annotation.Config;

/** Every state of every screen builds: the car library itself refuses a screen that breaks its rules. */
@RunWith(RobolectricTestRunner.class) @Config(sdk = 34)
public class CarScreensTest {
    private TestCarContext car; private CarDrive drive;
    @Before public void up() { car = TestCarContext.createCarContext(ApplicationProvider.getApplicationContext()); Shadows.shadowOf((android.app.Application) ApplicationProvider.getApplicationContext()).grantPermissions(Manifest.permission.ACCESS_FINE_LOCATION); car.updateHandshakeInfo(new androidx.car.app.HandshakeInfo("host", 7)); drive = new CarDrive(); drive.map = new CarMap(car); }
    private void got(String json) throws Exception { drive.map.got(new JSONObject(json)); }
    private Template show(androidx.car.app.Screen s) { ScreenController c = new ScreenController(s); c.moveToState(Lifecycle.State.RESUMED); return s.onGetTemplate(); }

    @Test public void home() throws Exception {
        CarHome h = new CarHome(car, drive); assertNotNull(show(h)); got("{t:'ready',terms:false,map:true}"); assertNotNull(h.onGetTemplate()); got("{t:'ready',terms:true,map:true,rest:{title:'שבת שלום',text:'מסעי נחה.'}}"); assertNotNull(h.onGetTemplate());
        got("{t:'ready',terms:true,map:true}"); StringBuilder b = new StringBuilder("{t:'list',items:["); for (int i = 0; i < 30; i++) b.append(i > 0 ? "," : "").append("{id:'r").append(i).append("',name:'מסלול ").append(i).append("',km:42.5,away:").append(i * 3).append(",mil:2.5,min:90,p:[34.8,30.6]}"); got(b + "]}"); assertEquals(30, drive.map.list.size()); assertNotNull(h.onGetTemplate()); got("{t:'list',items:[]}"); assertNotNull(h.onGetTemplate());
    }
    @Test public void route() throws Exception {
        got("{t:'ready',terms:true,map:true}"); got("{t:'list',items:[{id:'a',name:'מסלול',km:42.5,away:0,mil:2.5,min:90,p:[34.8,30.6]},{id:'draft',name:'נסיעה',tag:'להמשיך'}]}"); for (CarMap.Item x : drive.map.list) assertNotNull(show(new CarRoute(car, drive, x)));
        got("{t:'found',items:[{id:'f0',name:'עין עקב',sub:'מעיין',p:[34.8,30.8],away:3.2}]}"); assertTrue(drive.map.hits.get(0).at); assertNotNull(show(new CarRoute(car, drive, drive.map.hits.get(0)))); assertNotNull(show(new CarFind(car, drive, "עין עקב"))); assertNotNull(show(new CarHelp(car)));
    }
    @Test public void drive() throws Exception {
        CarNav n = new CarNav(car, drive); assertNotNull(show(n)); String[] all = {"{t:'nav',d:350,text:'פנייה ימינה',a:85,left:42000,min:70,turn:'turn',name:'מסלול'}", "{t:'nav',d:4200,text:'בכיכר שמאלה',a:-90,left:42000,min:70,turn:'rb',name:'x'}", "{t:'nav',d:900,text:'יציאה ימינה',a:30,left:42000,min:70,turn:'ex',name:'x'}", "{t:'nav',d:120,text:'מחוץ למסלול. החץ מראה איפה הוא',a:-170,left:42000,min:null,off:true}", "{t:'nav',d:null,text:'אין קליטת GPS כרגע',a:null,left:null,min:null,off:true}", "{t:'nav',d:0,text:'',a:null,left:0,min:0}"};
        for (String s : all) { got(s); Template t = n.onGetTemplate(); assertTrue(t instanceof NavigationTemplate); assertNotNull(((NavigationTemplate) t).getNavigationInfo()); }
        got("{t:'nav',d:350,text:'פנייה ימינה',a:85,left:42000,min:70,turn:'turn'}"); assertEquals(Maneuver.TYPE_TURN_NORMAL_RIGHT, CarNav.kind(drive.map.nav)); got("{t:'nav',d:350,text:'x',a:-130,left:1,min:1,turn:'turn'}"); assertEquals(Maneuver.TYPE_TURN_SHARP_LEFT, CarNav.kind(drive.map.nav));
    }
    @Test public void numbers() { assertEquals("350 מ'", CarNav.words(349)); assertEquals("1.2 ק\"מ", CarNav.words(1234)); assertEquals("40 מ'", CarNav.words(41)); }
    @Test public void asked() { double[] p = Place.at(Place.read("geo:30.8437,34.7739?q=30.8437,34.7739(שדה בוקר)")); assertEquals(30.8437, p[0], 1e-6); assertEquals("שדה בוקר", Place.words(Place.read("geo:30.8437,34.7739?q=30.8437,34.7739(שדה בוקר)"), "n")); assertEquals("עין עקב", Place.words(Place.read("geo:0,0?q=עין+עקב"), "q")); assertNull(Place.at(Place.read("geo:48.85,2.35"))); }
    @Test public void only() { assertTrue(Page.own(Uri.parse(Page.SITE + "#p=1,2"))); for (String s : new String[]{"https://wayofisrael-eng.github.io/other/", "https://wayofisrael-eng.github.io.evil.com/masei/", "http://wayofisrael-eng.github.io/masei/", "https://evil.com/masei/", "https://wayofisrael-eng.github.io/masei/../x", "javascript:1"}) assertFalse(s, Page.own(Uri.parse(s))); }
}
