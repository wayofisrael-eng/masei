package org.chromium.webapk.stub;
public class Stub extends android.app.Activity { @Override protected void onCreate(android.os.Bundle b) { super.onCreate(b); android.util.Log.i("MASEISTUB", String.valueOf(getIntent().getDataString())); } }
