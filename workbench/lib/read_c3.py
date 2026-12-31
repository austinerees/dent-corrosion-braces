# Reads stabilisation energy, strain energy and failure shape of SMI79_C3 from stored results. Nothing is solved or saved.
import json, math, traceback
D = r"<ROOT>\workbench\validation"; T = "SMI79_C3_rol"
r = {"ok": False, "try_log": []}; j = json.loads(open(D + "\\" + T + ".json").read()); cfg = j["cfg"]
def save(): f = open(D + "\\" + T + "_reread.json", "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution; r["state"] = str(sol.ObjectState)
    TT = [float(v) for v in st.GetResultsData().ListTimeFreq]; r["last_time"] = TT[-1]
    r["energy_methods"] = [x for x in dir(sol) if "nergy" in x]; save()
    C = [ln.split(",") for ln in open(D + "\\" + T + "_curve.csv").read().splitlines()[1:]]; k = max(range(len(C)), key=lambda i: abs(float(C[i][2])))
    near = lambda t: min(TT, key=lambda v: abs(v-t)); tm = [near(float(C[k][0])), TT[-1]]; r["times"] = tm
    # total energies over the whole model
    def total(name, make):
        try:
            w = make(); out = []
            for t in tm:
                w.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + T + "_energy.txt"; w.ExportToTextFile(fn); L = open(fn).read().splitlines()
                out.append([sum([float(ln.split("\t")[-1]) for ln in L[1:]]), len(L)-1, L[0]])
            r[name] = out; w.Delete()
        except Exception: r["try_log"].append([name, traceback.format_exc()[-300:]])
        save()
    def udr(x):
        def f(): w = sol.AddUserDefinedResult(); w.Expression = x; return w
        return f
    if hasattr(sol, "AddStabilizationEnergy"): total("stab_object", sol.AddStabilizationEnergy)
    total("SENE", udr("SENE")); total("STEN", udr("STEN"))
    try:
        P = sol.AddEnergyProbe(); r["probe_members"] = [x for x in dir(P) if "nergy" in x]; r["probe"] = []
        for t in tm: P.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); r["probe"].append([[x, str(getattr(P, x))] for x in r["probe_members"]])
        P.Delete()
    except Exception: r["try_log"].append(["probe", traceback.format_exc()[-300:]])
    save()
    # failure shape: movement since the end of unloading (time 2), as in the main script
    md = ExtAPI.DataModel.MeshDataByName(list(ExtAPI.DataModel.MeshDataNames)[0]); OD = cfg["OD_mm"]; L = cfg["L_mm"]; e0 = cfg["bow_mm"]; top = {}; bot = {}
    for b in [b for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True) if b.Name.split("\\")[-1] in ("END_A", "MID", "END_B")]:
        for n in md.MeshRegionById(b.GetGeoBody().Id).NodeIds:
            q = md.NodeById(n); z = 1000*q.Z; a = math.degrees(math.atan2(1000*q.X, 1000*q.Y + e0*math.sin(math.pi*z/L)))
            if abs(a) < 1: top[round(z, 2)] = n
            elif abs(abs(a)-180) < 1: bot[round(z, 2)] = n
    zs = sorted(set(top) & set(bot)); r["line_nodes"] = [len(top), len(bot), len(zs)]
    U = sol.AddDirectionalDeformation(); U.NormalOrientation = NormalOrientationType.YAxis; F = {}
    for nm, t in (("unloaded", 2.0), ("peak", tm[0]), ("end", tm[1])):
        U.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + T + "_uy_" + nm + ".txt"; U.ExportToTextFile(fn)
        F[nm] = dict([(int(ln.split("\t")[0]), 1000*float(ln.split("\t")[-1])) for ln in open(fn).read().splitlines()[1:]])
    U.Delete(); r["shape"] = {}
    for nm in ("peak", "end"):
        d = lambda n: F[nm][n] - F["unloaded"][n]; P_ = [(z, d(top[z]), d(bot[z])) for z in zs]; fl = max(P_, key=lambda v: abs(v[1]-v[2])); bd = max(P_, key=lambda v: abs(v[2]))
        r["shape"][nm] = {"diameter_change_mm": fl[1]-fl[2], "diameter_change_at_s_over_D": (fl[0]-L/2)/OD, "bottom_line_move_mm": bd[2], "bottom_line_move_at_s_over_D": (bd[0]-L/2)/OD}
    r["ok"] = True
except Exception: r["error"] = traceback.format_exc()
save()
