#! python3
# IE416 kilif Grasshopper tanimini otomatik kurar ve kaydeder.
import os, traceback, System
import Rhino
import Rhino.Geometry as rg
# Bu dosya repo'daki grasshopper/ klasorunde durur. BASE: tarama+cihaz 3dm'sinin ve ciktilarin oldugu klasor.
GHDIR = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(GHDIR)
LOGP = os.path.join(GHDIR, "kur_log.txt")
log = []
def L(*a):
    log.append(" ".join(str(x) for x in a))
    open(LOGP, "w", encoding="utf-8").write("\n".join(log))
try:
    gh = Rhino.RhinoApp.GetPlugInObject("Grasshopper")
    gh.LoadEditor(); gh.ShowEditor()
    import Grasshopper as G
    from Grasshopper.Kernel import GH_Document, GH_ParameterSide, GH_ParamAccess
    import Grasshopper.Kernel.Parameters as P
    import Grasshopper.Kernel.Special as S
    doc = GH_Document()
    G.Instances.DocumentServer.AddDocument(doc)
    G.Instances.ActiveCanvas.Document = doc
    srv = G.Instances.ComponentServer
    PY3 = System.Guid("719467e6-7cf5-4848-99b0-c5dd57e5442c")

    def place(obj, x, y):
        obj.CreateAttributes()
        obj.Attributes.Pivot = System.Drawing.PointF(float(x), float(y))
        doc.AddObject(obj, False)
        return obj

    def py3(name, path, ins, outs, x, y):
        c = srv.EmitObject(PY3)
        c.NickName = name; c.Name = name
        src = open(path, encoding="utf-8").read()
        c.SetSource(src)
        # varsayilan parametreleri sil
        while c.Params.Input.Count: c.Params.UnregisterInputParameter(c.Params.Input[0])
        while c.Params.Output.Count: c.Params.UnregisterOutputParameter(c.Params.Output[0])
        for i, (nm, acc) in enumerate(ins):
            p = c.CreateParameter(GH_ParameterSide.Input, i)
            p.NickName = nm; p.Name = nm; p.Description = nm
            p.Access = GH_ParamAccess.list if acc == "list" else GH_ParamAccess.item
            p.Optional = True
            c.Params.RegisterInputParam(p)
        for i, nm in enumerate(outs):
            p = c.CreateParameter(GH_ParameterSide.Output, i)
            p.NickName = nm; p.Name = nm; p.Description = nm
            c.Params.RegisterOutputParam(p)
        c.VariableParameterMaintenance()
        c.Params.OnParametersChanged()
        place(c, x, y)
        L("bilesen", name, [q.NickName for q in c.Params.Input], [q.NickName for q in c.Params.Output])
        return c

    def inp(c, nm):
        for q in c.Params.Input:
            if q.NickName == nm: return q
        raise KeyError(nm)
    def outp(c, nm):
        for q in c.Params.Output:
            if q.NickName == nm: return q
        raise KeyError(nm)

    def panel(text, x, y, w=260, h=40):
        pn = S.GH_Panel(); pn.CreateAttributes()
        pn.UserText = text; pn.NickName = "klasor" if text.startswith("C:") else "panel"
        pn.Attributes.Pivot = System.Drawing.PointF(float(x), float(y))
        pn.Attributes.Bounds = System.Drawing.RectangleF(float(x), float(y), float(w), float(h))
        doc.AddObject(pn, False); return pn

    def toggle(name, val, x, y):
        t = S.GH_BooleanToggle(); t.CreateAttributes(); t.NickName = name; t.Value = val
        t.Attributes.Pivot = System.Drawing.PointF(float(x), float(y)); doc.AddObject(t, False); return t

    def number(name, val, x, y):
        pn = P.Param_Number(); pn.NickName = name
        pn.SetPersistentData(float(val)); return place(pn, x, y)

    # --- meshler: sonuc 3dm'den (internalize)
    # Girdi: 'Kulak tarama' ve 'Cihaz SONNET2' adli iki mesh iceren 3dm (yolu degistirin)
    f = Rhino.FileIO.File3dm.Read(os.path.join(BASE, "IE416_kilif_sonuc.3dm"))
    meshes = {o.Attributes.Name: o.Geometry for o in f.Objects}
    L("3dm nesneleri", list(meshes.keys()))
    m_scan = P.Param_Mesh(); m_scan.NickName = "Kulak tarama"; m_scan.SetPersistentData(meshes["Kulak tarama"]); place(m_scan, 40, 120)
    m_dev = P.Param_Mesh(); m_dev.NickName = "Cihaz SONNET2"; m_dev.SetPersistentData(meshes["Cihaz SONNET2"]); place(m_dev, 40, 200)
    v_dir = P.Param_Vector(); v_dir.NickName = "temas yonu"; v_dir.SetPersistentData(rg.Vector3d(0.685, -0.654, -0.322)); place(v_dir, 40, 280)
    pk = panel(GHDIR, -260, 20, 300, 30)

    c1 = py3("KILIF 1 HIZALA", os.path.join(GHDIR, "gh_1_hizala.py"),
             [("klasor", "item"), ("tarama", "item"), ("cihaz", "item"), ("yon", "item"), ("cihaz_nokta", "list"),
              ("tarama_nokta", "list"), ("bosluk", "item"), ("duvar", "item"), ("oturt", "item")],
             ["hizali_cihaz", "yon_n", "bilgi"], 300, 200)
    t_ot = toggle("oturt", False, 40, 360)
    inp(c1, "klasor").AddSource(pk); inp(c1, "tarama").AddSource(m_scan); inp(c1, "cihaz").AddSource(m_dev)
    inp(c1, "yon").AddSource(v_dir); inp(c1, "oturt").AddSource(t_ot)

    c2 = py3("KILIF 2 URET", os.path.join(GHDIR, "gh_2_kilif.py"),
             [("klasor", "item"), ("tarama", "item"), ("hizali_cihaz", "item"), ("yon_n", "item"), ("calistir", "item"),
              ("pitch", "item"), ("bosluk", "item"), ("duvar", "item"), ("sarma", "item"), ("kopru_max", "item"),
              ("cilt_payi", "item"), ("delik", "item"), ("delik_cap", "item"), ("delik_aralik", "item"),
              ("mod", "item"), ("sarma_aci", "item"), ("doldur_mm", "item")],
             ["kilif", "rapor", "uyarilar", "hacim_mm3", "kutle_g"], 620, 220)
    t_run = toggle("calistir", True, 380, 460)
    n_pitch = number("pitch", 0.3, 400, 520); n_bos = number("bosluk", 0.2, 400, 560); n_duv = number("duvar", 1.6, 400, 600)
    n_aci = number("sarma_aci", 100, 400, 640); n_dol = number("doldur_mm", 6, 400, 680)
    pmod = panel("offset", 380, 720, 80, 24)
    inp(c2, "klasor").AddSource(pk); inp(c2, "tarama").AddSource(m_scan)
    inp(c2, "hizali_cihaz").AddSource(outp(c1, "hizali_cihaz")); inp(c2, "yon_n").AddSource(outp(c1, "yon_n"))
    inp(c2, "calistir").AddSource(t_run); inp(c2, "pitch").AddSource(n_pitch); inp(c2, "bosluk").AddSource(n_bos)
    inp(c2, "duvar").AddSource(n_duv); inp(c2, "sarma_aci").AddSource(n_aci); inp(c2, "doldur_mm").AddSource(n_dol)
    inp(c2, "mod").AddSource(pmod)

    c3 = py3("KILIF 3 BASKI + STL", os.path.join(GHDIR, "gh_3_disa_aktar.py"),
             [("klasor", "item"), ("kilif", "item"), ("sarkma_aci", "item"), ("dosya", "item"), ("kaydet", "item")],
             ["yonlu_kilif", "yon_tablosu", "durum"], 960, 220)
    pdos = panel(os.path.join(BASE, "sonuc", "kilif_grasshopper.stl"), 700, 520, 320, 30)
    t_kay = toggle("kaydet", True, 760, 580)
    inp(c3, "klasor").AddSource(pk); inp(c3, "kilif").AddSource(outp(c2, "kilif"))
    inp(c3, "dosya").AddSource(pdos); inp(c3, "kaydet").AddSource(t_kay)

    # cikti panelleri
    pr1 = panel("", 300, 420, 240, 160); pr1.Properties.Multiline = True; pr1.AddSource(outp(c1, "bilgi"))
    pr2 = panel("", 900, 420, 320, 220); pr2.Properties.Multiline = True; pr2.AddSource(outp(c2, "rapor"))
    pr3 = panel("", 1260, 220, 260, 120); pr3.AddSource(outp(c3, "durum"))
    pr4 = panel("", 1260, 360, 260, 60); pr4.AddSource(outp(c2, "uyarilar"))
    G.Instances.ActiveCanvas.Refresh()
    L("yerlesim tamam, cozum basliyor")
    doc.NewSolution(True)
    for c in (c1, c2, c3):
        msgs = [str(m) for lvl in (G.Kernel.GH_RuntimeMessageLevel.Error, G.Kernel.GH_RuntimeMessageLevel.Warning) for m in c.RuntimeMessages(lvl)]
        L("mesaj", c.NickName, msgs)
    out_mesh = outp(c2, "kilif").VolatileData
    L("kilif veri sayisi", out_mesh.DataCount)
    io = G.Kernel.GH_DocumentIO(doc)
    ok = io.SaveQuiet(os.path.join(GHDIR, "IE416_kilif_tanimi.gh"))
    L("kaydedildi", ok)
except Exception:
    L(traceback.format_exc())
print("kur bitti")
