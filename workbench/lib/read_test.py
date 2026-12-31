import json, time, traceback
from Ansys.Mechanical.DataModel.Enums import *
OUT = r"@OUT@"; r = {}
def save(): f = open(OUT, "w"); f.write(json.dumps(r, default=str)); f.close()
try:
    st = ExtAPI.DataModel.Project.Model.Analyses[0]; sol = st.Solution
    F = [c for c in sol.Children if str(c.GetType()).endswith("ForceReaction")]; r["n"] = len(F); t0 = time.time()
    rd = st.GetResultsData(); T = [float(v) for v in rd.ListTimeFreq]; r["names"] = list(rd.ResultNames)[:80]; save()
    P = [t for t in T if t > 4.0+1e-9][2:60:12]; r["slow"] = []
    B = [q for q in F if "Remote Displacement" in str(q.BoundaryConditionSelection.Name)] if False else F[1:3]
    for t in P[:3]:
        t1 = time.time()
        for q in B: q.DisplayTime = Quantity(t, "sec")
        sol.EvaluateAllResults(); r["slow"].append([t, B[0].ZAxis.Value, B[1].ZAxis.Value, time.time()-t1]); save()
    Q = [t for t in T if t > 4.0+1e-9][::4]; r["many"] = []; t1 = time.time(); NEW = []
    for t in Q:
        w = sol.AddForceReaction(); w.LocationMethod = LocationDefinitionMethod.BoundaryCondition; w.BoundaryConditionSelection = B[0].BoundaryConditionSelection; w.DisplayTime = Quantity(t, "sec"); NEW.append(w)
    r["t_make"] = time.time()-t1; t1 = time.time(); sol.EvaluateAllResults(); r["t_eval"] = time.time()-t1; r["n_many"] = len(NEW)
    r["many"] = [[t, w.ZAxis.Value] for t, w in zip(Q, NEW)]; save()
    r["check"] = []
    for t in Q[1:12:5]: B[0].DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); r["check"].append([t, B[0].ZAxis.Value])
    r["ok"] = True
except Exception: r["error"] = traceback.format_exc()
save()
