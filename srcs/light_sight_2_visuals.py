"""
SOLACE - Person A - COMPONENT 2: Visuals
Paste into a second Grasshopper Python 3 Script component.

INPUTS   pts       Point3d  List
         nu        int      Item
         nv        int      Item
         inside    bool     List
         exposure  float    List
         glare     float    List
         score     float    List   (from Person B; leave empty for a preview)
         warnings  bool     List   (from Person B; optional)
OUTPUTS  mesh, landscape, circles, info
(keep the default 'out' output too)
"""
import Rhino.Geometry as rg
import System.Drawing as sd

LANDSCAPE_H = 3.0   # metres of height at score = 1
CIRCLE_R = 0.3


def gradient(v):
    """blue (0) -> yellow (0.5) -> red (1)"""
    v = max(0.0, min(1.0, v))
    if v < 0.5:
        f = v / 0.5
        return sd.Color.FromArgb(int(255 * f), int(255 * f), int(255 * (1 - f)))
    f = (v - 0.5) / 0.5
    return sd.Color.FromArgb(255, int(255 * (1 - f)), 0)


mesh = None
landscape = None
circles = []
info = ""

if not pts or not nu or not nv:
    info = "Connect pts, nu, nv and inside from component 1."
else:
    n = len(pts)
    nu = int(nu)
    nv = int(nv)
    ok = (len(inside) == n and nu * nv == n)
    if not ok:
        info = "List lengths do not match the grid ({} pts, {} x {}).".format(n, nu, nv)
    else:
        # what colours the mesh
        if score and len(score) == n:
            sc = [float(x) for x in score]
            info = "Using Person B's score. "
        else:
            if score and len(score) != n:
                info = "Score has {} values but the grid has {}. ".format(len(score), n)
            sc = [(exposure[i] + glare[i]) / 2.0 if exposure and glare else 0.0 for i in range(n)]
            info += "Preview colours (average of exposure and glare). "

        # heatmap mesh
        mesh = rg.Mesh()
        for i, p in enumerate(pts):
            mesh.Vertices.Add(p)
            mesh.VertexColors.Add(gradient(sc[i]) if inside[i] else sd.Color.FromArgb(230, 230, 230))
        for v in range(nv - 1):
            for u in range(nu - 1):
                i = v * nu + u
                if inside[i] and inside[i + 1] and inside[i + nu + 1] and inside[i + nu]:
                    mesh.Faces.AddFace(i, i + 1, i + nu + 1, i + nu)
        mesh.Normals.ComputeNormals()
        mesh.Compact()

        # 3D landscape
        landscape = mesh.DuplicateMesh()
        for i in range(landscape.Vertices.Count):
            pt = landscape.Vertices[i]
            landscape.Vertices.SetVertex(i, pt.X, pt.Y, sc[i] * LANDSCAPE_H if inside[i] else 0.0)
        landscape.Normals.ComputeNormals()

        # warning circles
        if warnings and len(warnings) == n:
            for i, flag in enumerate(warnings):
                if flag:
                    pl = rg.Plane(rg.Point3d(pts[i].X, pts[i].Y, 0.05), rg.Vector3d.ZAxis)
                    circles.append(rg.Circle(pl, CIRCLE_R))

        info += "{} points, {} warnings.".format(n, len(circles))
