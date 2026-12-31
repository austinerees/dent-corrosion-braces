# Quarter tube as solids: x >= 0, z from 0 (end) to L/2. Layers split at the remaining wall; axial zones END, MID, PATCH; sectors P (over the patch) and R.
import math, json, traceback, System
from System.Collections.Generic import List, ICollection
from SpaceClaim.Api.V261.Geometry import Circle, Frame, Plane, Point, Direction, CurveSegment, ITrimmedCurve, Interval
from SpaceClaim.Api.V261.Modeler import Body
from SpaceClaim.Api.V261 import Part, Component
OUT = r"@OUT@"; r = {"ok": False, "bodies": []}
def save():
    f = open(OUT, "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    c0 = json.loads(open(r"@CFG@").read()); L, D, Ri, e0, t, tr, Lp = [c0[k]/1000.0 for k in ("L_mm", "OD_mm", "Ri_mm", "bow_mm", "t_mm", "t_rem_mm", "patch_len_mm")]
    R = [Ri, Ri+tr, Ri+t]; w = math.radians(c0["patch_width_deg"])/2; zc = L/2; h = c0["zone_D"]*D
    root = GetRootPart(); part = Part.Create(root.Document, "TUBE"); Component.Create(root, part)
    def yb(z): return -e0*math.sin(math.pi*z/L)
    def pt(rad, a, z): return Point.Create(rad*math.sin(a), yb(z)+rad*math.cos(a), z)
    def sector(r0, r1, a0, a1, z):
        fr = Frame.Create(Point.Create(0, yb(z), z), Direction.DirX, Direction.DirY); c = List[ITrimmedCurve](); iv = Interval.Create(math.pi/2-a1, math.pi/2-a0)
        c.Add(CurveSegment.Create(Circle.Create(fr, r1), iv)); c.Add(CurveSegment.Create(pt(r1, a0, z), pt(r0, a0, z)))
        c.Add(CurveSegment.Create(Circle.Create(fr, r0), iv)); c.Add(CurveSegment.Create(pt(r0, a1, z), pt(r1, a1, z)))
        return c
    vol = 0.0
    for zn, a, b, n in (("END", 0.0, zc-h, 7), ("MID", zc-h, zc-Lp/2, 7), ("PATCH", zc-Lp/2, zc, 3)):
        for sn, a0, a1 in (("P", 0.0, w), ("Q", w, math.pi/2), ("R", math.pi/2, math.pi)):
            for ly in (0, 1):
                P = List[ICollection[ITrimmedCurve]]()
                for i in range(n): P.Add(sector(R[ly], R[ly+1], a0, a1, a+(b-a)*i/(n-1.0)))
                B = Body.LoftProfiles(P, False, False); caps = List[Body]()
                for z in (a, b): caps.Add(Body.CreatePlanarBody(Plane.Create(Frame.Create(Point.Create(0, yb(z), z), Direction.DirX, Direction.DirY)), sector(R[ly], R[ly+1], a0, a1, z)))
                B.Stitch(caps, 1e-6, None); nm = "%s_%s_%d" % (zn, sn, ly); want = (R[ly+1]**2-R[ly]**2)*(a1-a0)/2*(b-a)
                r["bodies"].append([nm, B.Volume/want, B.Faces.Count, B.Edges.Count, B.IsClosed]); vol += B.Volume; DesignBody.Create(part, nm, B); save()
    part.ShareTopology = System.Enum.Parse(part.ShareTopology.GetType(), "Share"); r["share"] = str(part.ShareTopology)
    r["volume_ratio"] = vol/(math.pi*(R[2]**2-R[0]**2)/2*zc)
    r["ok"] = abs(r["volume_ratio"]-1) < 1e-3 and all([q[4] and q[2] == 6 and abs(q[1]-1) < 2e-3 for q in r["bodies"]])
except Exception:
    r["error"] = traceback.format_exc()
save()
