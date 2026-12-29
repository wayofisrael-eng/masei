package il.co.wayofisrael.masei;

import static org.junit.Assert.*;
import org.junit.Test;

public class PlaceTest {
    private static final String A = Place.APP;
    @Test public void places() {
        assertEquals(A + "#p=30.611970,34.801210", Place.read("geo:30.61197,34.80121"));
        assertEquals(A + "#p=30.611970,34.801210", Place.read("geo:30.61197,34.80121?z=15"));
        assertEquals(A + "#p=30.611970,34.801210&n=abc", Place.read("geo:0,0?q=30.61197,34.80121(abc)"));
        assertEquals(A + "#p=30.611970,34.801210&n=%D7%A8%D7%9E%D7%95%D7%9F", Place.read("geo:0,0?q=30.61197%2C34.80121(%D7%A8%D7%9E%D7%95%D7%9F)"));
        assertEquals(A + "#p=30.611970,34.801210", Place.read("google.navigation:q=30.61197,34.80121&mode=d"));
        assertEquals(A + "#p=31.500000,35.100000", Place.read("https://maps.google.com/?q=31.50000,35.10000"));
        assertEquals(A + "#p=31.500000,35.100000", Place.read("I am here https://waze.com/ul?ll=31.50000%2C35.10000&navigate=yes"));
    }
    @Test public void words() { assertEquals(A + "#q=%D7%97%D7%95%D7%9C%D7%95%D7%9F", Place.read("geo:0,0?q=%D7%97%D7%95%D7%9C%D7%95%D7%9F")); }
    @Test public void nothing() {
        assertNull(Place.read("geo:48.85,2.35")); assertNull(Place.read("hello")); assertNull(Place.read(null)); assertNull(Place.read("https://evil.example/?x=1")); assertNull(Place.read("javascript:alert(1)"));
        assertFalse(Place.read("geo:0,0?q=30.61197,34.80121(<script>)").contains("<"));
    }
    @Test public void own() { assertEquals(A + "#t=x", Place.read(A + "#t=x")); }
}
