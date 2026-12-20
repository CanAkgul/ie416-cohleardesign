"""
gh_kopru.py - Rhino/Grasshopper <-> kilif_uret (trimesh/numpy) koprusu.
Rhino 8 Python 3 (CPython) script bilesenlerinden cagrilir. kilif_uret.py ile ayni klasorde durmali.
"""
import json, hashlib
import numpy as np
import trimesh
import Rhino
import Rhino.Geometry as rg

def doc_to_mm():
    """Rhino belge biriminden mm'ye carpan (belge mm ise 1.0)."""
    doc = Rhino.RhinoDoc.ActiveDoc
    if doc is None:
        return 1.0
    return float(Rhino.RhinoMath.UnitScale(doc.ModelUnitSystem, Rhino.UnitSystem.Millimeters))

def _coerce(x, kind):
    """Tip ipucu olmayan girdiler Guid olarak gelebilir: geometriye cevir."""
    import System
    if isinstance(x, System.Guid):
        import rhinoscriptsyntax as rs
        f = {"mesh": rs.coercemesh, "vec": rs.coerce3dvector, "pt": rs.coerce3dpoint}[kind]
        y = f(x)
        if y is None and kind == "mesh":
            y = rs.coercegeometry(x)
        return y
    return x

def rh_to_tm(mesh, s=1.0):
    """Rhino Mesh -> trimesh (mm). Dortgen yuzler ucgenlenir."""
    if mesh is None:
        raise ValueError("Mesh girdisi bos")
    mesh = _coerce(mesh, "mesh")
    if hasattr(mesh, "Value") and not isinstance(mesh, (rg.Mesh, rg.Brep)):
        mesh = mesh.Value
    if isinstance(mesh, rg.Brep):                       # Brep gelirse meshle
        parts = rg.Mesh.CreateFromBrep(mesh, rg.MeshingParameters.QualityRenderMesh)
        mesh = rg.Mesh(); [mesh.Append(p) for p in parts]
    v = np.array(list(mesh.Vertices.ToFloatArray()), dtype=float).reshape(-1, 3) * s
    f = np.array(list(mesh.Faces.ToIntArray(True)), dtype=np.int64).reshape(-1, 3)
    m = trimesh.Trimesh(v, f, process=True)
    m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    return m

def tm_to_rh(tm, s=1.0):
    """trimesh (mm) -> Rhino Mesh (belge birimi). s = doc_to_mm()."""
    out = rg.Mesh()
    v = (np.asarray(tm.vertices) / s).tolist()
    for x, y, z in v:
        out.Vertices.Add(x, y, z)
    for a, b, c in np.asarray(tm.faces).tolist():
        out.Faces.AddFace(a, b, c)
    out.Normals.ComputeNormals()
    out.Compact()
    return out

def pts_to_np(pts, s=1.0):
    if not pts:
        return None
    pts = [_coerce(p, "pt") for p in pts]
    return np.array([[p.X, p.Y, p.Z] for p in pts], float) * s

def vec_to_np(v):
    if v is None:
        return None
    v = _coerce(v, "vec")
    a = np.array([v.X, v.Y, v.Z], float)
    return a if np.linalg.norm(a) > 1e-9 else None

def np_to_vec(a):
    return rg.Vector3d(float(a[0]), float(a[1]), float(a[2]))

def mesh_key(mesh):
    """Mesh icerigi icin kisa ozet (onbellek anahtari)."""
    if mesh is None:
        return "none"
    mesh = _coerce(mesh, "mesh")
    h = hashlib.md5()
    h.update(str(mesh.Vertices.Count).encode()); h.update(str(mesh.Faces.Count).encode())
    bb = mesh.GetBoundingBox(True)
    h.update(("%.4f %.4f %.4f %.4f %.4f %.4f" % (bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z)).encode())
    return h.hexdigest()

def cfg_key(*parts):
    return hashlib.md5(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()
