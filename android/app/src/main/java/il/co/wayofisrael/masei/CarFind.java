package il.co.wayofisrael.masei;

import androidx.annotation.NonNull;
import androidx.car.app.CarContext;
import androidx.car.app.Screen;
import androidx.car.app.constraints.ConstraintManager;
import androidx.car.app.model.Action;
import androidx.car.app.model.ItemList;
import androidx.car.app.model.SearchTemplate;
import androidx.car.app.model.Template;

/** A search in words or by voice, answered from what is saved on the phone. */
final class CarFind extends Screen implements CarDrive.Told {
    private final CarDrive drive; private final String first; private String asked = "";
    CarFind(CarContext c, CarDrive d, String q) { super(c); drive = d; first = q; d.map.hits.clear(); d.map.found = false; if (!q.isEmpty()) ask(q); }
    private void ask(String q) { q = q.trim(); if (q.length() < 2 || q.equals(asked)) return; asked = q; drive.map.found = false; drive.map.ask("c", "find", "q", q); invalidate(); }
    @Override public void told(String what) { if (what.equals("found")) invalidate(); }
    @NonNull @Override public Template onGetTemplate() {
        CarContext c = getCarContext(); SearchTemplate.Builder b = new SearchTemplate.Builder(new SearchTemplate.SearchCallback() { @Override public void onSearchTextChanged(@NonNull String t) { ask(t); } @Override public void onSearchSubmitted(@NonNull String t) { ask(t); } }).setHeaderAction(Action.BACK).setSearchHint("מסלול, מעיין, יישוב או כתובת").setShowKeyboardByDefault(first.isEmpty());
        if (!first.isEmpty()) b.setInitialSearchText(first);
        if (!asked.isEmpty() && !drive.map.found) return b.setLoading(true).build();
        int max = c.getCarService(ConstraintManager.class).getContentLimit(ConstraintManager.CONTENT_LIMIT_TYPE_LIST); ItemList.Builder l = new ItemList.Builder().setNoItemsMessage(asked.isEmpty() ? "אומרים או כותבים לאן." : "לא נמצא. מנסים מילה אחרת.");
        for (int i = 0; i < drive.map.hits.size() && i < max; i++) { CarMap.Item x = drive.map.hits.get(i); l.addItem(CarHome.row(c, x, () -> getScreenManager().push(new CarRoute(c, drive, x)))); }
        return b.setItemList(l.build()).build();
    }
}
