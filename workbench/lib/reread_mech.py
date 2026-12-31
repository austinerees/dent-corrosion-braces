# Reads the stored results of MAT_Bx again. Nothing is solved and the project is not saved.
import json, math, traceback, time
D = r"<ROOT>\workbench\validation"; ID = "MATX_D4H20-C90B"
cfg = json.loads(open(D + r"\MAT_Bx_cfg.json").read()); r = {"ok": False, "reads": 0, "id": ID}; t0 = time.time()
def save(): f = open(D + r"\MAT_Bx_reread.json", "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution; r["state"] = str(sol.ObjectState); save()
    F = [c for c in sol.Children if c.DataModelObjectCategory == DataModelObjectCategory.ForceReaction]
    if r["state"] not in ("Solved", "SolveFailed") or len(F) != 2: raise Exception("stored results not usable: %s, %d reactions" % (r["state"], len(F)))
    T = [float(v) for v in st.GetResultsData().ListTimeFreq]; r["times"] = len(T); r["last_time"] = T[-1]
    if abs(T[-1]-2.0) > 1e-6: raise Exception("results stop at time %g" % T[-1])
    H1, H2 = cfg["coarse_to_mm"], cfg["shorten_mm"]
    sh = lambda t: t*H1 if t <= 1 else H1 + (t-1)*(H2-H1)
    C = []; f = open(D + "\\" + ID + "_curve.csv", "w"); f.write("time,shortening_mm,Rz_fixed_N,Rz_loaded_N\n")
    idx = sorted(set(list(range(0, len(T), 5)) + [len(T)-1]))
    for i in idx:
        for g in F: g.DisplayTime = Quantity(T[i], "sec"); g.EvaluateAllResults() if hasattr(g, "EvaluateAllResults") else None
        if not hasattr(F[0], "EvaluateAllResults"): sol.EvaluateAllResults()
        c = (T[i], sh(T[i]), F[0].ZAxis.Value, F[1].ZAxis.Value)
        if C and c[2] == C[-1][2]:
            r["messages"] = [str(m.DisplayString)[:350] for m in ExtAPI.Application.Messages][-6:]; f.close(); raise Exception("frozen value at time %g" % T[i])
        C.append(c); f.write("%.9g,%.9g,%.9g,%.9g\n" % c); f.flush(); r["reads"] = len(C); save()
    f.close(); k = max(range(len(C)), key=lambda i: abs(C[i][2])); pk = abs(C[k][2])
    r["peak_kN"] = pk/1e3; r["peak_pct"] = 100*C[k][1]/cfg["L_mm"]; r["final_over_peak"] = abs(C[-1][2])/pk; r["force_balance_pct"] = 100*max([abs(c[2]+c[3]) for c in C])/pk; r["read_s"] = time.time()-t0; save()
    md = ExtAPI.DataModel.MeshDataByName(list(ExtAPI.DataModel.MeshDataNames)[0]); L = cfg["L_mm"]/1000.0; e0 = cfg["bow_mm"]/1000.0; top = []; bot = []
    for b in [b for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True) if b.Name.split("\\")[-1] in ("END_A", "MID", "END_B")]:
        for n in md.MeshRegionById(b.GetGeoBody().Id).NodeIds:
            q = md.NodeById(n); a = math.degrees(math.atan2(q.X, q.Y + e0*math.sin(math.pi*q.Z/L)))
            if abs(a) < 1: top.append((round(q.Z, 5), n))
            elif abs(abs(a)-180) < 1: bot.append((round(q.Z, 5), n))
    top = sorted(set(top)); bot = sorted(set(bot)); r["line_nodes"] = [len(top), len(bot)]
    U = sol.AddDirectionalDeformation(); U.NormalOrientation = NormalOrientationType.YAxis; r["shape"] = {}
    for nm, tm in (("pct2", T[min(range(len(T)), key=lambda i: abs(sh(T[i])-0.02*cfg["L_mm"]))]), ("peak", C[k][0]), ("end", C[-1][0])):
        U.DisplayTime = Quantity(tm, "sec"); U.EvaluateAllResults() if hasattr(U, "EvaluateAllResults") else sol.EvaluateAllResults()
        fn = D + "\\" + ID + "_uy_" + nm + ".txt"; U.ExportToTextFile(fn); uy = {}
        for ln in open(fn).read().splitlines()[1:]: c_ = ln.split("\t"); uy[int(c_[0])] = 1000*float(c_[-1])
        P = [(z1*1000, uy[n1]-uy[n2]) for (z1, n1), (z2, n2) in zip(top, bot)]; w = max(P, key=lambda v: abs(v[1]))
        r["shape"][nm] = {"time": tm, "shorten_pct": 100*sh(tm)/cfg["L_mm"], "z_mm": w[0], "diameter_change_mm": w[1], "profile": P[::4]}; save()
    r["ok"] = r["force_balance_pct"] <= 0.5
except Exception: r["error"] = traceback.format_exc()
save()
