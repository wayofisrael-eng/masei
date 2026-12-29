# תמונה לכל סיפור, לכל כלי ולכל דף חלום. צילומים שלנו מטיולי העמותה (ph.py). הסיפור הראשון: תמונה לכל קטע
import ph
im=lambda k,s='':f'<img class="pic" src="/ph1/{k}{s}.jpg" alt="" width="{300 if s else 960}" height="{169 if s else 540}" decoding="async"'+(' loading="lazy"' if s else '')+'>'
def of(id_): return [im(k) for k in ph.P if k==id_ or k.startswith(id_+'-') and k[len(id_)+1:].isdigit()]
th=lambda id_:im(id_,'.s')
