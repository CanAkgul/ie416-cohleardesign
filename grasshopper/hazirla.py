"""kilif_uret.py'yi grasshopper/ klasorune kopyalar (GH bilesenleri ayni klasorde arar)."""
import shutil, os
here = os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(here, "..", "kilif_uret.py"), os.path.join(here, "kilif_uret.py"))
print("hazir: klasor girdisine bunu yazin ->", here.replace("\\", "/"))
