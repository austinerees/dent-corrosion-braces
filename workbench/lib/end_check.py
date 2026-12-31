# read-only: how far did the tube ends really move, against the prescribed shortening
import json
from Ansys.Mechanical.DataModel.Enums import *
OUT = r"@OUT@"; r = {}
def save(): f = open(OUT, "w"); f.write(json.dumps(r)); f.close()
try:
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution
    r["state"] = str(sol.ObjectState); T = [float(v) for v in st.GetResultsData().ListTimeFreq]; r["T"] = T
    U = [c for c in sol.Children if str(c.GetType()).endswith("DirectionalDeformation")][0]
    w = sol.AddDirectionalDeformation(); w.Location = U.Location; w.NormalOrientation = NormalOrientationType.ZAxis
    md = ExtAPI.DataModel.MeshDataByName("Global"); P = [t for t in T if t >= 2.0-1e-9]; k = max(1, len(P)//9)
    pick = P[:4] + P[4::k] + [P[-1]]; r["rows"] = []; E = None
    for t in pick:
        w.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); fn = OUT + ".txt"; w.ExportToTextFile(fn)
        u = dict([(int(l.split("\t")[0]), 1000*float(l.split("\t")[-1])) for l in open(fn).read().splitlines()[1:]])
        if E is None:
            z = dict([(n, md.NodeById(n).Z) for n in u]); a = min(z.values()); b = max(z.values()); s = 1e-5*(b-a); E = [[n for n in z if abs(z[n]-q) < s] for q in (a, b)]; r["n"] = [len(e) for e in E]
        r["rows"].append([t] + [sum([u[n] for n in e])/len(e) for e in E]); save()
    r["ok"] = True
except Exception:
    import traceback; r["error"] = traceback.format_exc()
save()
