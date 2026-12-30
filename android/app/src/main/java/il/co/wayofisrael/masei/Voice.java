package il.co.wayofisrael.masei;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import java.util.Locale;
import java.util.function.Consumer;

/** The guidance, in the phone's own Hebrew voice. The music goes down while it speaks, and comes back up after it. */
final class Voice {
    private final AudioManager audio; private final AudioFocusRequest focus; private final Handler main = new Handler(Looper.getMainLooper()); private TextToSpeech tts; private boolean ready; private int n;
    private Runnable done = () -> { };

    Voice(Context c, Consumer<Boolean> hebrew) {
        AudioAttributes a = new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build();
        audio = c.getSystemService(AudioManager.class); focus = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(a).build();
        tts = new TextToSpeech(c.getApplicationContext(), status -> main.post(() -> {
            if (tts == null) return;
            try { ready = status == TextToSpeech.SUCCESS && tts.setLanguage(new Locale("he", "IL")) >= TextToSpeech.LANG_AVAILABLE; if (ready) tts.setAudioAttributes(a); } catch (RuntimeException e) { ready = false; }
            hebrew.accept(ready);
        }));
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) { }
            @Override public void onDone(String id) { main.post(() -> end(id)); }
            @Override @Deprecated public void onError(String id) { main.post(() -> end(id)); }
        });
    }

    boolean ready() { return ready; }
    void onDone(Runnable r) { done = r; }
    private void end(String id) { if (!id.equals("m" + n)) return; audio.abandonAudioFocusRequest(focus); done.run(); }
    void say(String text) { if (!ready || text.isEmpty()) { done.run(); return; } audio.requestAudioFocus(focus); if (tts.speak(text, TextToSpeech.QUEUE_FLUSH, new Bundle(), "m" + (++n)) != TextToSpeech.SUCCESS) end("m" + n); }
    void hush() { n++; if (tts != null && ready) tts.stop(); audio.abandonAudioFocusRequest(focus); }
    void close() { hush(); if (tts != null) tts.shutdown(); tts = null; ready = false; }
}
