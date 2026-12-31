# Full-length brace, INNER-surface reference (R = 241.3 mm), half-sine bow L/1000 towards -Y, three axial zones sharing edges.
# Midspan is z = L/2. The indenter (rigid cylinder, axis X) sits on the +Y side, so the dent lies on the concave side.
import math, json, traceback, System
from System.Collections.Generic import List, ICollection
from SpaceClaim.Api.V261.Geometry import Circle, Frame, Point, Direction, CurveSegment, ITrimmedCurve, Cylinder, BoxUV, Interval
from SpaceClaim.Api.V261.Modeler import Body
from SpaceClaim.Api.V261 import Part, Component
OUT = r"@OUT@"; r = {"ok": False}
def save():
    f = open(OUT, "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    c0 = json.loads(open(r"@CFG@").read()); L, D, Ri, e0 = [c0[k]/1000.0 for k in ("L_mm", "OD_mm", "Rref_mm", "bow_mm")]
    root = GetRootPart(); part = Part.Create(root.Document, "TUBE"); Component.Create(root, part); zc = c0.get("dent_z_mm", 1000*L/2)/1000.0; h = c0["zone_D"]*D
    def ring(z):
        c = List[ITrimmedCurve]()
        c.Add(CurveSegment.Create(Circle.Create(Frame.Create(Point.Create(0, -e0*math.sin(math.pi*z/L), z), Direction.DirX, Direction.DirY), Ri)))
        return c
    ms = int(c0.get("mid_split", 1))   # optional: middle zone built from equal pieces, so that patch edges lie on geometry edges
    mid = [("MID", zc-h, zc+h, 13)] if ms == 1 else [("MID_%d" % (k+1), zc-h+2*h*k/ms, zc-h+2*h*(k+1)/ms, 5) for k in range(ms)]
    for name, a, b, n in [("END_A", 0.0, zc-h, 7)] + mid + [("END_B", zc+h, L, 7)]:
        P = List[ICollection[ITrimmedCurve]]()
        for i in range(n): P.Add(ring(a+(b-a)*i/(n-1.0)))
        DesignBody.Create(part, name, Body.LoftProfiles(P, False, False)); r[name] = "lofted"; save()
    if c0.get("skin_frac", 0) > 0:
        p2 = Part.Create(root.Document, "SKINPART"); Component.Create(root, p2); P = List[ICollection[ITrimmedCurve]]()
        for i in range(13): P.Add(ring(zc-h+2*h*i/12.0))
        DesignBody.Create(p2, "SKIN", Body.LoftProfiles(P, False, False)); r["SKIN"] = "lofted"; save()
    Rind = c0["indenter_R_mm"]/1000.0; y0 = -e0*math.sin(math.pi*zc/L) + Ri + Rind + 0.0004*D
    ind = Cylinder.Create(Frame.Create(Point.Create(-0.75*D, y0, zc), Direction.DirY, Direction.DirZ), Rind)
    DesignBody.Create(root, "INDENTER", Body.CreateSurfaceBody(ind, BoxUV.Create(Interval.Create(0, 2*math.pi), Interval.Create(0, 1.5*D))))
    r["share_options"] = [str(x) for x in System.Enum.GetNames(part.ShareTopology.GetType())]
    part.ShareTopology = System.Enum.Parse(part.ShareTopology.GetType(), "Share"); r["share"] = str(part.ShareTopology)
    r["bodies"] = [[b.Name, b.Faces.Count, b.Edges.Count, sum([x.Area for x in b.Faces])] for b in list(part.Bodies) + list(root.Bodies)]
    r["tube_area"] = sum([x[3] for x in r["bodies"] if x[0] not in ("INDENTER", "SKIN")]); r["expected_area"] = 2*math.pi*Ri*L
    r["ok"] = abs(r["tube_area"]/r["expected_area"]-1) < 1e-3
except Exception:
    r["error"] = traceback.format_exc()
save()

