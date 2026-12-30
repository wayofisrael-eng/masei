package il.co.wayofisrael.masei;

import java.net.URLDecoder;
import java.net.URLEncoder;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Reads a place out of what other apps hand over (geo: links, map links, shared text), and writes the address that opens it in Masei. */
final class Place {
    static final String APP = "https://wayofisrael-eng.github.io/masei/";
    /** Latitude and longitude out of an address that {@link #read} wrote, or null. */
    static double[] at(String url) { Matcher m = url == null ? null : Pattern.compile("#p=(-?[\\d.]+),(-?[\\d.]+)").matcher(url); return m != null && m.find() ? new double[]{Double.parseDouble(m.group(1)), Double.parseDouble(m.group(2))} : null; }
    /** The words after a mark (#q= to search, &n= the name), or an empty text. */
    static String words(String url, String key) { Matcher m = url == null ? null : Pattern.compile("[#&]" + key + "=([^&]*)").matcher(url); return m != null && m.find() ? decode(m.group(1)) : ""; }
    private static final String NUM = "(-?\\d{1,2}(?:\\.\\d+)?)\\s*,\\s*(-?\\d{1,3}(?:\\.\\d+)?)";
    private static final Pattern PAIR = Pattern.compile(NUM), LONG = Pattern.compile("(?<![\\d.])(\\d{2}\\.\\d{3,})\\s*,\\s*(\\d{2}\\.\\d{3,})");
    private static final Pattern LABEL = Pattern.compile("\\(([^)]*)\\)");

    /** The address to open, or null when there is no place in it that the map covers. The point stays after the # sign: it is not sent to any server. */
    static String read(String raw) {
        if (raw == null || raw.length() > 4000) return null;
        String s = decode(raw), name = "", low = s.toLowerCase(Locale.ROOT);
        if (low.startsWith(APP)) return raw;
        if (low.startsWith("geo:") || low.startsWith("google.navigation:")) {
            int q = s.indexOf("q=");
            String after = q >= 0 ? s.substring(q + 2) : "", before = s.substring(s.indexOf(':') + 1).split("[?;]", 2)[0];
            Matcher l = LABEL.matcher(after); if (l.find()) name = l.group(1);
            String at = point(PAIR.matcher(after), name);
            if (at == null) at = point(PAIR.matcher(before), name);
            if (at != null) return at;
            String text = after.split("&", 2)[0].replaceAll("\\(.*\\)", "").trim();
            return text.isEmpty() ? null : search(text);
        }
        return point(LONG.matcher(s), "");
    }

    static String search(String text) { return APP + "#q=" + enc(text.length() > 120 ? text.substring(0, 120) : text); }

    private static String point(Matcher m, String name) {
        while (m.find()) {
            double lat = Double.parseDouble(m.group(1)), lon = Double.parseDouble(m.group(2));
            if (lat > 29 && lat < 33.6 && lon > 34 && lon < 36)
                return APP + "#p=" + String.format(Locale.US, "%.6f,%.6f", lat, lon) + (name.trim().isEmpty() ? "" : "&n=" + enc(name.trim()));
        }
        return null;
    }

    private static String decode(String s) { try { return URLDecoder.decode(s, "UTF-8"); } catch (Exception e) { return s; } }
    private static String enc(String s) { try { return URLEncoder.encode(s.replaceAll("[\\p{Cntrl}<>]", " "), "UTF-8").replace("+", "%20"); } catch (Exception e) { return ""; } }
}
