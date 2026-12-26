"""Which headline fonts does this system see, and does the CSS name reach them?"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import alaca as u
from gi.repository import Pango, PangoCairo

bad = 0
for lang, want in (("en", "Bricolage"), ("ru", "Onest")):
    u.i18n.lang = lang
    fm = PangoCairo.FontMap.get_default()
    u.App.load_font(None)
    print(lang, [(f.get_name(), [x.get_face_name() for x in f.list_faces()]) for f in fm.list_families()
                 if "bricolage" in f.get_name().lower() or "onest" in f.get_name().lower()])
    names = u.re.search(r"\.day \{ font-family: ([^;]+);", u.css_for(u.LIGHT))[1].replace('"', "")
    d = Pango.FontDescription.new()
    d.set_family(names)
    d.set_weight(Pango.Weight.BOLD)
    d.set_absolute_size(41 * Pango.SCALE)
    got = fm.load_font(fm.create_context(), d).describe().to_string()
    print("   loads:", got)
    bad += want not in got
sys.exit(bad)
