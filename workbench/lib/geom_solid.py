# Route V: bowed tube as solids. Two thickness layers (split at half thickness), three axial zones, four quadrants, all sharing faces.
import math, json, traceback, System
from System.Collections.Generic import List, ICollection
from SpaceClaim.Api.V261.Geometry import Circle, Frame, Point, Direction, CurveSegment, ITrimmedCurve, Cylinder, BoxUV, Interval
from SpaceClaim.Api.V261.Modeler import Body
from SpaceClaim.Api.V261 import Part, Component
OUT = r"@OUT@"; r = {"ok": False}
def save():
    f = open(OUT, "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    c0 = json.loads(open(r"@CFG@").read()); L, D, Ri, e0, t = [c0[k]/1000.0 for k in ("L_mm", "OD_mm", "Ri_mm", "bow_mm", "t_mm")]
    split = c0.get("split_from_inner", 0.5); R = [Ri, Ri + split*t, Ri + t]
    root = GetRootPart(); part = Part.Create(root.Document, "TUBE"); Component.Create(root, part); zc = L/2; h = c0["zone_D"]*D
    def yb(z): return -e0*math.sin(math.pi*z/L)
    def pt(rad, a, z): return Point.Create(rad*math.sin(a), yb(z) + rad*math.cos(a), z)
    def sector(r0, r1, a0, a1, z):
        # closed profile: two arcs and two radial lines, angle measured from +Y (the dented side)
        cen = Point.Create(0, yb(z), z); fr = Frame.Create(cen, Direction.DirX, Direction.DirY); c = List[ITrimmedCurve]()
        # circle parameter runs from +X towards +Y, so angle a from +Y is parameter pi/2 - a
        c.Add(CurveSegment.Create(Circle.Create(fr, r1), Interval.Create(math.pi/2-a1, math.pi/2-a0)))
        c.Add(CurveSegment.Create(pt(r1, a0, z), pt(r0, a0, z)))
        c.Add(CurveSegment.Create(Circle.Create(fr, r0), Interval.Create(math.pi/2-a1, math.pi/2-a0)))
        c.Add(CurveSegment.Create(pt(r0, a1, z), pt(r1, a1, z)))
        return c
    vol = 0.0; n_bodies = 0
    for zn, a, b, n in (("END_A", 0.0, zc-h, 7), ("MID", zc-h, zc+h, 13), ("END_B", zc+h, L, 7)):
        for ly in (0, 1):
            for q in range(4):
                P = List[ICollection[ITrimmedCurve]]()
                for i in range(n): P.Add(sector(R[ly], R[ly+1], q*math.pi/2, (q+1)*math.pi/2, a+(b-a)*i/(n-1.0)))
                B = Body.LoftProfiles(P, False, False); nm = "%s_L%d_Q%d" % (zn, ly, q)
                r.setdefault("bodies", []).append([nm, B.Volume, B.Faces.Count, B.Edges.Count, B.IsClosed]); vol += B.Volume; n_bodies += 1
                DesignBody.Create(part, nm, B); save()
    Rind = c0["indenter_R_mm"]/1000.0; y0 = -e0 + Ri + t + Rind + 0.0004*D
    ind = Cylinder.Create(Frame.Create(Point.Create(-0.75*D, y0, zc), Direction.DirY, Direction.DirZ), Rind)
    DesignBody.Create(root, "INDENTER", Body.CreateSurfaceBody(ind, BoxUV.Create(Interval.Create(0, 2*math.pi), Interval.Create(0, 1.5*D))))
    part.ShareTopology = System.Enum.Parse(part.ShareTopology.GetType(), "Share"); r["share"] = str(part.ShareTopology)
    r["volume"] = vol; r["expected_volume"] = math.pi*(R[2]**2-R[0]**2)*L; r["n_bodies"] = n_bodies
    r["ok"] = abs(vol/r["expected_volume"]-1) < 1e-3 and all([q[4] and q[2] == 6 for q in r["bodies"]])
except Exception:
    r["error"] = traceback.format_exc()
save()
