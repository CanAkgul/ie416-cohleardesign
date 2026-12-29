# IE416 – Customized cochlear implant shell (enlarged-hook SONNET 2 + shell v8)

An ergonomic, one-piece shell that sits between a behind-the-ear (BTE) cochlear implant processor
(SONNET 2 design) and the wearer's ear, made with 3D scanning, CAD and additive manufacturing.

**Final design:** a SONNET 2 model with an enlarged hook (hook tip moved 6 mm forward, width 43 mm) and
the **v8 shell** generated for it, with its thinnest necks locally thickened. The whole workflow is in one
Grasshopper definition: [`grasshopper/IE416_v8_kilif.gh`](grasshopper/IE416_v8_kilif.gh).

File and folder names are in Turkish: *kılıf* = shell, *cihaz* = processor, *kulak* = ear,
*sonuç* = results, *görseller* = images, *kod* = code, *baskı* = print.

![Rhino view](gorseller/rhino_gorunum.jpg)

## Results

| | Shell v8 (final) |
|---|---|
| Print file | [`sonuc/v8_kilif_baski.stl`](sonuc/v8_kilif_baski.stl): the shell that was printed and described in the report |
| Volume / mass | 1381 mm³, 1.71 g as solid PLA |
| Size (wearing direction) | 34.1 × 32.4 × 15.2 mm |
| Seat clearance | median 0.33 mm (target 0.2 ± 0.1 mm, slightly above) |
| Mesh | watertight, one body |

![Shell v8 on the ear scan](gorseller/v8_kalin_kulakta.png)

### Posture calculation

Shells v2 and v8 were generated for the enlarged-hook processor **in the same position** on the ear and
tested the same way. A quasi-static calculation estimates the shift of shell + processor on the ear scan
in 7 everyday postures (upright, tilted forward 45°, backward 45°, outward 45°, lying on the side,
lying on the back, upside down). μ is the friction coefficient; 0.15 is slippery skin (worst case).

| | v2 | v8 (final) |
|---|---|---|
| Volume / PLA mass | 1455 mm³ / 1.80 g | 1381 mm³ / 1.71 g |
| Everyday postures passed, μ = 0.30 | 6 of 7 | **7 of 7** |
| Everyday postures passed, μ = 0.15 | 2 to 4 of 7 (depending on the sampling) | **7 of 7** |
| Weakest posture | lying on the back (falls) | upside down (up to 1.9 mm) |

Without a shell, the processor stays on in only 1 of the 7 postures at μ = 0.15.

Shaking loads: v8 stays on under a 2g outward shake. Under a 3g **backward** shake it falls at μ = 0.15
and stays at μ = 0.30; a 3g upward shake moves it. The design should therefore not be presented as
suitable for sport.

The result depends on the position for which the shell is generated: for a second, slightly different
position, v8 passed 3 of 7 and v2 1 of 7 at μ = 0.15. Once generated, v8 tolerates small wearing errors
(shifted 1 mm and rotated 4° in 8 directions: all 7 postures still passed).

Files:
- [`sonuc/oturma_testi_v8.json`](sonuc/oturma_testi_v8.json): final v8, case by case
- [`sonuc/v2_ayni_konum/`](sonuc/v2_ayni_konum/): v2 shell in the same position and the test output of 4 samplings
- [`sonuc/oturma_testi_ikinci_konum.json`](sonuc/oturma_testi_ikinci_konum.json): v2 and v8 in the second position

### Printing

| | Used |
|---|---|
| Printer | Bambu Lab A2L, 0.4 mm nozzle (processor dummy on a Bambu Lab A1) |
| Material | Porima PLA Premium, 1.75 mm (dummy: Porima Tough PLA) |
| Profile | Bambu Studio "0.20mm Standard": 0.20 mm layers, 2 wall loops, 15% grid infill |
| Supports | tree (auto), 30° threshold, no raft or brim |
| Build orientation | head side up (close to CAD −Z): clip arms and front arms near the layer plane |
| Time / filament | 26 min / 2 g (printer display, including supports) |
| Post-processing | supports removed with pliers, not sanded |

### Caliper measurements (one reading each)

| Dimension | CAD (mm) | Measured (mm) | Deviation (mm) |
|---|---|---|---|
| Shell: length from clip to front arm tip | 34.1 | 34.80 | +0.70 |
| Shell: height from clip to rear plate | 32.4 | 32.33 | −0.07 |
| Shell: depth, outer side to head side | 15.2 | 15.28 | +0.08 |
| Dummy: width with hook | 43.0 | 42.66 | −0.34 |
| Dummy: height | 51.4 | 51.47 | +0.07 |
| Dummy: body thickness | 9.3 | 9.46 | +0.16 |

4 of the 6 dimensions are within the ±0.2 mm target.

### Wear trial (one person, one trial)

The trial used a printed enlarged-hook dummy (about 4 g), not a real processor. The wearer is the group
member whose ear was scanned and knew which part was worn. The results are one person's impressions.

- With the shell it stayed on the ear in all 7 postures (upright, tilted forward, backward and sideways,
  lying on the side, lying on the back, upside down). Shift and angle were not measured.
- It felt slightly loose and fell off under very hard shaking (same direction as the 3g backward case in the calculation).
- Less pressing was felt than with the dummy alone. No redness after about 15 minutes of wear.
- Comfort score 6 out of 7 (dummy without shell: 5).
- The dummy was inserted and removed 10 times without the fit becoming looser; no cracks in the shell.
- A dummy of the unmodified SONNET 2 did not seat on this ear at all; the enlarged-hook dummy did.

The shell is made for the enlarged-hook shape proposed by the group, not for a real SONNET 2.
The enlarged hook is not a MED-EL product.

## Repository contents

```
grasshopper/IE416_v8_kilif.gh       Final definition with the finished shell stored (opens without calculating)
grasshopper/IE416_v8_kilif_recalculate.gh  Same definition, calculates the shell again (about 3 min)
grasshopper/bilesenler/             Code of the 4 Python components in the definition (for reading)
grasshopper/README_grasshopper.md   How to run the definition
kod/                                The same code as in the definition, as separate .py files
cihaz/SONNET2_buyuk_kanca.STL/.STEP Enlarged-hook processor (STL as one body, printed as the dummy)
cihaz/SONNET2_orijinal_karsilastirma.stl  Unmodified SONNET 2, for size comparison only
sonuc/                              Printed v8 STL and posture calculation results
gorseller/                          Rhino, Grasshopper and on-ear images
```

## How to run (Rhino 8)

Two versions of the same definition are in `grasshopper/`:

- `IE416_v8_kilif.gh`: the finished shell is stored inside, so nothing is calculated when it opens.
- `IE416_v8_kilif_recalculate.gh`: the same definition, which calculates the shell again.

**To look at the result:** download the repository (or the file), then double-click `IE416_v8_kilif.gh`.
Rhino and Grasshopper start in about half a minute and nothing is calculated. Minimize the Grasshopper
window to see the ear, the processor and the green shell in Rhino.

**To calculate again:** open `IE416_v8_kilif_recalculate.gh` and set `calistir` (run) to True.
Rhino does not respond for about 3 minutes (shell generation 1–2 min, thickening about 1 min); wait and do
not close it. On the first run Rhino installs the required Python packages (numpy, scipy, trimesh,
scikit-image, networkx, manifold3d), which needs internet and can take a few more minutes.

**To save the STL:** set the path in the **"STL dosyasi"** (STL file) panel to a folder on your computer
(the stored path belongs to the computer the definition was built on) and set `kaydet` (save) to True.

The scan, the processor and the code are inside both files; no other files are needed. The Grasshopper
output (1375 mm³) differs from the Python output by 0.01 mm on average and by less than 0.1 mm over 99% of
the surface. The printed file is the Python output (`sonuc/v8_kilif_baski.stl`).

Details: [`grasshopper/README_grasshopper.md`](grasshopper/README_grasshopper.md).

### Without Rhino (Python)

```bash
pip install -r requirements.txt
cd kod
python3 kilif_eyer.py --scan ear.stl --device processor.stl --block ear_block.stl --out output/
python3 oturma_testi.py --scan ear.stl --ref processor.stl --out output/
```

`kilif_eyer.py` generates the v8 shell with its default settings, and `oturma_testi.py` runs the posture
calculation. Local thickening and print orientation are in `v8_akis.py` (`kalinlastir`, `baski`).
The ear block comes from SolidWorks, so it is not a separate file in the repository; it is embedded in the .gh file.

## Design history

- **First shell:** a block modelled in SolidWorks between the processor and the top of the ear. The processor
  and block entered the scanned skin, and there was no clearance for the processor.
- **v2:** a cradle that follows the inner curve of the processor, with two pairs of clips. It grips the processor
  well but has no front arms or tongue against tipping, and it falls when lying on the back.
- **v3 – v7:** intermediate trials that changed single features (not part of the final comparison).
- **v8:** starts from the outline of the SolidWorks block; one pair of clip arms, two front arms along the hook,
  and a rear plate with a tongue between the ear and the head. The version with thickened necks is the final design.
- **Processor:** SONNET 2 was redrawn in SolidWorks from a dimensioned drawing, then the hook was enlarged:
  its opening was about 16 mm, narrower than the 22 mm root of this ear, and is now about 22 mm.

![Enlarged-hook processor](gorseller/gorunumler_buyuk_kanca.png)
