import json, math, traceback, time, re
D = r"@OUTDIR@"; cfg = json.loads(open(r"@CFG@").read())
r = {"ok": False, "steps": [], "cfg": cfg, "cases": []}; t00 = time.time()
def save():
    f = open(D + "\\" + cfg["tag"] + ".json", "w"); f.write(json.dumps(r, indent=1)); f.close()
def step(s): r["steps"].append("%s @%.0fs" % (s, time.time()-t00)); save()
def sel(ids):
    q = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities); q.Ids = list(ids); return q
def msgs(): return [(str(m.Severity), str(m.DisplayString)[:350]) for m in ExtAPI.Application.Messages if str(m.Severity) != "Info"][-10:]
mm = lambda v: Quantity(v, "mm")
try:
    t, tr = cfg["t_mm"], cfg["t_rem_mm"]; model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); r["bodies"] = sorted(B.keys())
    if len(B) != 18: raise Exception("expected 18 bodies")
    for b in B.values(): b.Material = "Structural Steel"
    import materials
    em = [c for c in model.Materials.Children if c.Name == "Structural Steel"][0].GetEngineeringDataMaterial()
    r["elasticity"] = str(materials.GetMaterialPropertyByName(em, "Elasticity")); r["hardening"] = [str(materials.GetMaterialPropertyByName(em, q))[:700] for q in materials.GetListMaterialProperties(em) if "Hardening" in q]
    seen = [float(v) for v in re.findall(r"\d+\.?\d*(?:[eE][+-]?\d+)?", str(r["hardening"]))]
    if not any([abs(v/(cfg["check_MPa"]*1e6)-1) < 1e-6 or abs(v/cfg["check_MPa"]-1) < 1e-6 for v in seen]): raise Exception("steel curve not found")
    for c in list(model.Connections.Children): c.Delete()
    G = dict([(k, b.GetGeoBody()) for k, b in B.items()])
    vz = [v.Z for g in G.values() for v in g.Vertices]; zc = max(vz); sc = (cfg["L_mm"]/2.0)/zc; r["geometry_unit_to_mm"] = sc
    # edge divisions: axial, radial and circumferential edges told apart by their end points
    E = {}
    for k, g in G.items():
        zn, sn, ly = k.split("_")
        for e in g.Edges:
            a, b = list(e.Vertices)[:2]; dz = abs(a.Z-b.Z)*sc; ln = e.Length*sc; th = (tr, t-tr)[int(ly)]
            n = cfg["n_ax"][("END", "MID", "PATCH").index(zn)] if dz > 5 else (cfg["n_rad"] if abs(ln-th) < 0.05*th else cfg["n_arc"]["PQR".index(sn)])
            if E.get(e.Id, n) != n: raise Exception("edge %d wanted twice with different divisions" % e.Id)
            E[e.Id] = n
    mesh = model.Mesh; mesh.ElementOrder = ElementOrder.Quadratic
    F0 = {}
    for k, g in G.items():
        for f in g.Faces: F0[f.Id] = [v*sc for v in f.Centroid]+[k]
    zm = cfg["L_mm"]/2.0; fe = [i for i, c in F0.items() if abs(c[2]) < 1e-3]; fm = [i for i, c in F0.items() if abs(c[2]-zm) < 1e-3]; fs = [i for i, c in F0.items() if abs(c[0]) < 1e-3]
    r["bc_faces"] = [len(fe), len(fm), len(fs)]; r["shared_faces"] = 108-len(F0); step("geometry read")
    if r["bc_faces"] != [6, 6, 12] or r["shared_faces"] != 33: raise Exception("support faces not as expected")
    a = st.AnalysisSettings; a.NumberOfSteps = 2; a.LargeDeflection = True; a.SolverType = SolverType.Direct; H1, H2 = cfg["coarse_to_mm"], cfg["shorten_mm"]
    for k, (n0, n1) in ((1, (8, 6)), (2, (cfg["fine_steps"], cfg["fine_steps"]))):
        a.SetAutomaticTimeStepping(k, AutomaticTimeStepping.On); a.SetDefineBy(k, TimeStepDefineByType.Substeps); a.SetInitialSubsteps(k, n0); a.SetMinimumSubsteps(k, n1); a.SetMaximumSubsteps(k, 4000)
    def table(fld, v): fld.Inputs[0].DiscreteValues = [Quantity(x, "sec") for x in (0, 1, 2)]; fld.Output.DiscreteValues = [mm(x) for x in v]
    OUTER = B["PATCH_P_1"]; ofaces = set([f.Id for f in G["PATCH_P_1"].Faces]); inner = set([f.Id for k, g in G.items() if k != "PATCH_P_1" for f in g.Faces])
    for cs in cfg["cases"]:
        q = {"id": cs}; r["cases"].append(q); t1 = time.time()
        try:
            for o in [c for c in st.Children if hasattr(c, "Delete") and c.DataModelObjectCategory not in (DataModelObjectCategory.AnalysisSettings, DataModelObjectCategory.Solution)]: o.Delete()
            for o in [c for c in sol.Children if hasattr(c, "Delete") and c.DataModelObjectCategory != DataModelObjectCategory.SolutionInformation]: o.Delete()
            OUTER.Suppressed = cs == "patch"; use = lambda ids: [i for i in ids if cs != "patch" or i in inner]
            on = dict([(k, g) for k, g in G.items() if not (cs == "patch" and k == "PATCH_P_1")]); ee = set([e.Id for g in on.values() for e in g.Edges])
            na = cfg["n_arc"]; want = sum(na)*sum(cfg["n_ax"])*2*cfg["n_rad"] - (na[0]*cfg["n_ax"][2]*cfg["n_rad"] if cs == "patch" else 0); q["elements_expected"] = want
            q["edge_divisions"] = dict([(k, sorted([[E[e.Id], round(e.Length*sc, 3)] for e in g.Edges])) for k, g in on.items()]); q["mesh_tries"] = []; good = False
            for meth, mapped in (("MultiZone", False), ("MultiZone", True), ("Sweep", False), ("none", True), ("none", False)):
                for o in list(mesh.Children): o.Delete()
                ExtAPI.Application.Messages.Clear()
                for n in sorted(set(E.values())):
                    z = mesh.AddSizing(); z.Location = sel([i for i in E if E[i] == n and i in ee]); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = n; z.Behavior = SizingBehavior.Hard
                if mapped: fmh = mesh.AddFaceMeshing(); fmh.Location = sel(set([f.Id for g in on.values() for f in g.Faces])); fmh.MappedMesh = True
                if meth != "none": mt = mesh.AddAutomaticMethod(); mt.Location = sel([g.Id for g in on.values()]); mt.Method = getattr(MethodType, meth)
                mesh.GenerateMesh(); cnt = {}; per = {}
                try:
                    md = ExtAPI.DataModel.MeshDataByName(list(ExtAPI.DataModel.MeshDataNames)[0])
                    for k, g in on.items():
                        ids = md.MeshRegionById(g.Id).ElementIds; per[k] = len(ids)
                        for i in ids: v = str(len(list(md.ElementById(i).NodeIds))); cnt[v] = cnt.get(v, 0)+1
                except Exception: per["error"] = traceback.format_exc()[-200:]
                q["mesh_tries"].append({"method": meth, "mapped": mapped, "elements": mesh.Elements, "nodes_per_element": cnt, "per_body": per, "messages": msgs()}); save()
                if mesh.Elements == want and list(cnt.keys()) == ["20"]: good = True; break
            q["nodes"] = mesh.Nodes; q["elements"] = mesh.Elements
            if not good: raise Exception("no method gives the planned brick mesh")
            de = st.AddDisplacement(); de.Location = sel(use(fe)); table(de.XComponent, [0, 0, 0]); table(de.YComponent, [0, 0, 0]); table(de.ZComponent, [0, H1/2.0, H2/2.0])
            dm = st.AddDisplacement(); dm.Location = sel(use(fm)); table(dm.ZComponent, [0, 0, 0])
            ds = st.AddDisplacement(); ds.Location = sel(use(fs)); table(ds.XComponent, [0, 0, 0])
            FR = []
            for d in (de, dm): p = sol.AddForceReaction(); p.LocationMethod = LocationDefinitionMethod.BoundaryCondition; p.BoundaryConditionSelection = d; FR.append(p)
            q["states"] = [[o.Name, str(o.ObjectState)] for o in (de, dm, ds)]
            if any([s[1] == "UnderDefined" for s in q["states"]]): raise Exception("undefined support")
            step("solving " + cs); ExtAPI.Application.Messages.Clear(); sol.Solve(True); q["solve_s"] = time.time()-t1; q["state"] = str(sol.ObjectState); q["messages"] = msgs()
            if q["state"] != "Solved": raise Exception("not solved")
            T = [float(v) for v in st.GetResultsData().ListTimeFreq]; got = {}
            def rd(i):
                if 0 <= i < len(T) and i not in got:
                    for g in FR: g.DisplayTime = Quantity(T[i], "sec")
                    sol.EvaluateAllResults(); got[i] = [2*g.ZAxis.Value for g in FR]
            for i in list(range(0, len(T), 4))+[len(T)-1]: rd(i)
            while True:
                k = max(got, key=lambda i: abs(got[i][0])); n0 = len(got)
                for i in range(k-3, k+4): rd(i)
                if len(got) == n0: break
            sh = lambda x: x*H1 if x <= 1 else H1+(x-1)*(H2-H1); pk = abs(got[k][0]); e = max(got)
            f = open(D + "\\%s_%s_curve.csv" % (cfg["tag"], cs), "w"); f.write("time,shortening_mm,Rz_end_N,Rz_mid_N\n")
            for i in sorted(got): f.write("%.9g,%.9g,%.9g,%.9g\n" % (T[i], sh(T[i]), got[i][0], got[i][1]))
            f.close(); i1 = min([i for i in got if got[i][0]], key=lambda i: T[i]); q["first_stiffness_kN_mm"] = abs(got[i1][0])/1000/sh(T[i1])
            q["peak_kN"] = pk/1000; q["peak_shortening_mm"] = sh(T[k]); q["final_over_peak"] = abs(got[e][0])/pk; q["force_balance_pct"] = 100*max([abs(v[0]+v[1]) for v in got.values()])/pk; q["last_time"] = T[-1]
            q["ok"] = q["final_over_peak"] <= 0.9 and q["force_balance_pct"] <= 0.5
        except Exception: q["ok"] = False; q["error"] = traceback.format_exc(); q["messages"] = msgs()
        q["total_s"] = time.time()-t1; step("case " + cs)
    r["ok"] = all([q["ok"] for q in r["cases"]]); save()
except Exception:
    r["error"] = traceback.format_exc(); r["messages"] = msgs(); save()
