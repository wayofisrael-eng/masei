package il.co.wayofisrael.masei;

import static org.junit.Assert.*;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

@RunWith(RobolectricTestRunner.class) @Config(sdk = 34)
public class NearTest {
    @Test public void wordsGoThereAndBack() { assertEquals("14a1b2c3d4e5f613", Near.hex(Near.bytes("14a1b2c3d4e5f613", 8))); assertEquals("", Near.hex(Near.bytes("", 11))); assertEquals("ff00", Near.hex(new byte[]{-1, 0})); }
    @Test public void whatIsNotOursIsRefused() { assertNull(Near.bytes("zz", 8)); assertNull(Near.bytes("abc", 8)); assertNull(Near.bytes("001122334455667788", 8)); assertNull(Near.bytes(null, 8)); assertNull(Near.bytes("AB", 8)); }
}
