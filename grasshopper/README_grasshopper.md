# Grasshopper definition: `IE416_v8_kilif.gh` / `IE416_v8_kilif_recalculate.gh`

Requires Rhino 8 (Python 3 script components). The ear scan, the enlarged-hook SONNET 2, the ear block
and all of the code are embedded in the file; opening it is enough.

- `IE416_v8_kilif.gh` stores the finished shell. Double-click it: Rhino and Grasshopper open in about half a
  minute and nothing is calculated. Minimize the Grasshopper window to see the ear, the processor and the
  green shell in Rhino.
- `IE416_v8_kilif_recalculate.gh` is the same definition without the stored result. Set `calistir` (run) to
  True to calculate the shell again. Rhino does not respond for about 3 minutes; wait and do not close it.

![Grasshopper definition](../gorseller/grasshopper_tanim.jpg)

## Components (left to right)

| Component | What it does | Time |
|---|---|---|
| **V8 0 KOD** (code) | Holds all shell code (kilif_uret, kilif_besik, kulak_yolu, kilif_eyer, gh_kopru, v8_akis); the other components load it from here | instant |
| **V8 1 YERLESTIR** (place) | Places the enlarged-hook processor in its position on the ear (`konum` = 4x4 matrix, mm) | instant |
| **V8 2 KILIF URET** (generate shell) | Generates the v8 shell. Settings: `pitch` 0.35, `duvar` (wall) 1.8, `bosluk` (clearance) 0.2, `cilt_payi` (skin offset) 0.3 mm | 1–2 min |
| **V8 3 KALINLASTIR** (thicken) | Finds thin necks and thickens them without touching the processor seat. If `nokta_1`, `nokta_2` are empty, it finds the locations itself | about 1 min |
| **V8 4 BASKI + STL** (print + STL) | Rotates the shell to the orientation needing the least support and, if `kaydet` (save) is True, writes it to the **"STL dosyasi"** path | instant |

Within a Rhino session results are cached, so the same inputs are not computed again; changing a setting recomputes.

## Notes

- The path in the **"STL dosyasi"** (STL file) panel belongs to the computer the definition was built on.
  Replace it with your own folder; if the folder does not exist, the component reports "Klasor yok" (folder not found).
- On first run Rhino installs the packages listed on the `# r:` line; this needs internet and can take a few minutes.
- For another ear or processor: connect the new mesh to the matching input (scan / processor / block) in Rhino
  and enter the `konum` matrix for the new placement.
- The .py files in `bilesenler/` are copies of the code inside the components, for reading.
