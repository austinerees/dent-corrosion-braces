import json, math, traceback, time
D = r"@OUTDIR@"; cfg = json.loads(open(r"@CFG@").read())
r = {"ok": False, "steps": [], "cfg": cfg}; t00 = time.time()
def save():
    f = open(D + "\\" + cfg["tag"] + ".json", "w"); f.write(json.dumps(r, indent=1)); f.close()
def step(s): r["steps"].append("%s @%.0fs" % (s, time.time() - t00)); save()
def sel(ids, kind=SelectionTypeEnum.GeometryEntities):
    q = ExtAPI.SelectionManager.CreateSelectionInfo(kind); q.Ids = list(ids); return q
def msgs(): return [(str(m.Severity), str(m.DisplayString)[:350]) for m in ExtAPI.Application.Messages if str(m.Severity) != "Info"][-10:]
mm = lambda v: Quantity(v, "mm")
try:
    ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardMKS   # Mechanical remembers the last unit system used; everything below is read in metres and newtons
    r["units"] = str(ExtAPI.Application.ActiveUnitSystem)
    OD, L, Ri, e0 = [cfg[k]/1000.0 for k in ("OD_mm", "L_mm", "Rref_mm", "bow_mm")]; zc = L/2; tol = 0.2*Ri*math.radians(360.0/cfg["n_around"])
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]
    for o in [c for c in st.Children if hasattr(c, "Delete") and c.DataModelObjectCategory not in (DataModelObjectCategory.AnalysisSettings, DataModelObjectCategory.Solution)]: o.Delete()
    for o in [c for c in st.Solution.Children if hasattr(c, "Delete") and c.DataModelObjectCategory != DataModelObjectCategory.SolutionInformation]: o.Delete()
    for o in list(model.Mesh.Children): o.Delete()
    if model.RemotePoints:
        for o in list(model.RemotePoints.Children): o.Delete()
    for o in [c for c in model.Geometry.Children if c.DataModelObjectCategory == DataModelObjectCategory.Thickness]: o.Delete()
    if model.NamedSelections:
        for o in list(model.NamedSelections.Children): o.Delete()
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); r["bodies"] = list(B.keys())
    ms = int(cfg.get("mid_split", 1)); MID = [B["MID"]] if ms == 1 else [B["MID_%d" % (k+1)] for k in range(ms)]; tube = [B["END_A"]] + MID + [B["END_B"]]; B["INDENTER"].Suppressed = True
    for b in tube: b.Material = "Structural Steel"; b.Thickness = mm(cfg["t_mm"]); b.ShellOffsetType = ShellOffsetType.Middle
    fc = lambda b: [x.Id for x in b.GetGeoBody().Faces]; ed = lambda b: [x.Id for x in b.GetGeoBody().Edges]
    tf = [i for b in tube for i in fc(b)]; te = sorted(set([i for b in tube for i in ed(b)])); r["tube_edges"] = len(te)
    if ms > 1 and len(te) != ms + 3: raise Exception("pieces of the tube do not share their edges; not solving")
    mesh = model.Mesh; mesh.ElementOrder = ElementOrder.Linear; mesh.ElementSize = mm(cfg["end_size_mm"])
    z = mesh.AddSizing(); z.Location = sel(te); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = cfg["n_around"]; z.Behavior = SizingBehavior.Hard
    z = mesh.AddSizing(); z.Location = sel([i for b in MID for i in fc(b)]); z.ElementSize = mm(cfg["mid_size_mm"]); z.Behavior = SizingBehavior.Hard
    fm = mesh.AddFaceMeshing(); fm.Location = sel(tf); fm.MappedMesh = True
    mesh.GenerateMesh(); r["nodes"] = mesh.Nodes; r["elements"] = mesh.Elements; step("meshed")
    md = ExtAPI.DataModel.MeshDataByName(list(ExtAPI.DataModel.MeshDataNames)[0])
    X = {}
    for b in tube:
        for n in md.MeshRegionById(b.GetGeoBody().Id).NodeIds:
            q = md.NodeById(n); X[n] = (q.X, q.Y, q.Z)
    r["tube_nodes"] = len(X); h = cfg["mid_size_mm"]/1000.0; da = 360.0/cfg["n_around"]; worst_z = worst_a = 0.0; ang = {}
    for n, (x, y, zz) in X.items():
        a = math.degrees(math.atan2(x, y + e0*math.sin(math.pi*zz/L))); ang[n] = a
        worst_a = max(worst_a, abs(a/da - round(a/da))*da)
        if abs(zz - zc) < cfg["zone_D"]*OD + 1e-6: worst_z = max(worst_z, abs((zz-zc)/h - round((zz-zc)/h))*h)
    r["mesh_line_error"] = {"z_mm": worst_z*1000, "angle_deg": worst_a}; n4 = n3 = out = inn = 0
    for b in tube:
        for e in md.MeshRegionById(b.GetGeoBody().Id).ElementIds:
            nn = list(md.ElementById(e).NodeIds)[:4]
            if len(nn) == 3: n3 += 1; continue
            n4 += 1; P = [(X[k][0], X[k][1] + e0*math.sin(math.pi*X[k][2]/L), X[k][2]) for k in nn]; u = [P[2][k]-P[0][k] for k in range(3)]; v = [P[3][k]-P[1][k] for k in range(3)]
            dot = (u[1]*v[2]-u[2]*v[1])*sum([w[0] for w in P]) + (u[2]*v[0]-u[0]*v[2])*sum([w[1] for w in P])
            if dot > 0: out += 1
            else: inn += 1
    r["quads"] = n4; r["triangles"] = n3; r["normals_out_in"] = [out, inn]; step("mesh checked")
    if n3 or inn or worst_z > 0.02*h or worst_a > 0.2: raise Exception("mesh does not meet the alignment rule; not solving")
    for c in list(model.Connections.Children): c.Delete()
    tw = cfg["t_mm"]; sol = st.Solution; hz = h; PY = math.pi*(cfg["OD_mm"]-tw)*tw*cfg["fy_MPa"]; bodies = tube
    import materials
    em = [c for c in model.Materials.Children if c.Name == "Structural Steel"][0].GetEngineeringDataMaterial()
    r["elasticity"] = str(materials.GetMaterialPropertyByName(em, "Elasticity")); iso = [q for q in materials.GetListMaterialProperties(em) if "Hardening" in q]
    r["hardening"] = [[q, str(materials.GetMaterialPropertyByName(em, q))[:700]] for q in iso]; save()
    import re
    seen = [float(v) for v in re.findall(r"\d+\.?\d*(?:[eE][+-]?\d+)?", str(r["hardening"]))]
    if not iso or not any([abs(v/(cfg["check_MPa"]*1e6)-1) < 1e-6 or abs(v/cfg["check_MPa"]-1) < 1e-6 for v in seen]): raise Exception("steel curve not found in the compression model")
    zlo = min([v[2] for v in X.values()]); zhi = max([v[2] for v in X.values()])
    ends = [[n for n in X if X[n][2]-zlo < 0.4*hz], [n for n in X if zhi-X[n][2] < 0.4*hz]]; r["end_nodes"] = [len(e) for e in ends]; r["z_ends"] = [zlo, zhi]
    def box(name, lo, hi, want):
        q = model.AddNamedSelection(); q.Name = name; q.ScopingMethod = GeometryDefineByType.Worksheet
        c = Ansys.ACT.Automation.Mechanical.NamedSelectionCriterion(); c.Active = True; c.Action = SelectionActionType.Add
        c.EntityType = SelectionType.MeshNode; c.Criterion = SelectionCriterionType.LocationZ; c.Operator = SelectionOperatorType.RangeInclude
        c.LowerBound = Quantity(lo, "m"); c.UpperBound = Quantity(hi, "m"); q.GenerationCriteria.Add(c); q.Generate()
        if set(q.Location.Ids) != set(want): raise Exception(name + ": wrong nodes selected")
        return q
    N = [box("END0", zlo-0.4*hz, zlo+0.4*hz, ends[0]), box("END1", zhi-0.4*hz, zhi+0.4*hz, ends[1])]
    a = st.AnalysisSettings; a.NumberOfSteps = 2; a.LargeDeflection = True; H1, H2 = cfg["coarse_to_mm"], cfg["shorten_mm"]
    for k, (n0, n1) in ((1, (8, 6)), (2, (cfg["fine_steps"], cfg["fine_steps"]))):
        a.SetAutomaticTimeStepping(k, AutomaticTimeStepping.On); a.SetDefineBy(k, TimeStepDefineByType.Substeps)
        a.SetInitialSubsteps(k, n0); a.SetMinimumSubsteps(k, n1); a.SetMaximumSubsteps(k, 4000)
    tt = [Quantity(x, "sec") for x in (0, 1, 2)]
    def table(fld, vals): fld.Inputs[0].DiscreteValues = tt; fld.Output.DiscreteValues = vals
    RD = []
    for i in (0, 1):
        rp = model.AddRemotePoint(); rp.Name = "RP%d" % i; rp.Location = N[i]; rp.Behavior = LoadBehavior.Rigid
        rp.XCoordinate = mm(0); rp.YCoordinate = mm(0); rp.ZCoordinate = Quantity((zlo, zhi)[i], "m")
        d = st.AddRemoteDisplacement(); d.Location = rp; RD.append(d)
        table(d.XComponent, [mm(0)]*3); table(d.YComponent, [mm(0)]*3)
        table(d.ZComponent, [mm(0)]*3 if i == 0 else [mm(0), mm(-H1), mm(-H2)])
    table(RD[0].RotationZ, [Quantity(0, "deg")]*3)
    if cfg.get("ends", "pinned") == "fixed":
        for d in RD: table(d.RotationX, [Quantity(0, "deg")]*3); table(d.RotationY, [Quantity(0, "deg")]*3)
    r["ends"] = cfg.get("ends", "pinned")
    F = []
    for d in RD: q = sol.AddForceReaction(); q.LocationMethod = LocationDefinitionMethod.BoundaryCondition; q.BoundaryConditionSelection = d; F.append(q)
    chk = [[o.Name, str(getattr(o, "ObjectState", "none"))] for o in list(st.Children) + list(model.NamedSelections.Children) + list(model.RemotePoints.Children) + bodies]
    r["states"] = chk; bad = [q for q in chk if q[1] in ("UnderDefined", "Suppressed") and q[0] != "Solution"]; save()
    if bad: raise Exception("not solving, undefined objects: " + str(bad))
    step("setup done")
    O = dict([(n, (X[n][2], ang[n])) for n in X])
    EN = dict([(eid, list(md.ElementById(eid).NodeIds)[:4]) for b in tube for eid in md.MeshRegionById(b.GetGeoBody().Id).ElementIds])
    def patch_ids(sD, phi, LcD, width):
        got = []
        for eid, nn in EN.items():
            z = sum([O[n][0] for n in nn])/4.0; v = [math.radians(O[n][1]) for n in nn]
            ang = math.degrees(math.atan2(sum([math.sin(q) for q in v]), sum([math.cos(q) for q in v]))); da = (ang - phi + 180.0) % 360.0 - 180.0
            if abs(z - zc - sD*OD) < 0.5*LcD*OD and abs(da) < 0.5*width: got.append(eid)
        return got
    r["cases"] = []; TH = None
    for cs in cfg["cases"]:
        q = {"id": cs["id"], "case": cs}; r["cases"].append(q); t1 = time.time()
        try:
            if TH is not None: TH.Delete(); TH = None
            if cs.get("dc", 0) > 0:
                ids = patch_ids(cs["s"], cs["phi"], cs["Lc"], cs["width"]); q["patch_elements"] = len(ids)
                want = int(round(cs["Lc"]*OD/hz))*int(round(cs["width"]/da))
                if len(ids) != want: raise Exception("patch has %d elements, expected %d" % (len(ids), want))
                sl = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.MeshElements); sl.Ids = ids
                TH = model.Geometry.AddThickness(); TH.Location = sl; TH.ThicknessField.Output.DiscreteValues = [mm(tw*(1-cs["dc"]))]; om = cs.get("offset_mode", "external"); TH.OffsetType = ShellOffsetType.Bottom if om == "Bottom" else ShellOffsetType.UserDefined
                if om != "Bottom": TH.MembraneOffset = mm(cs["offset_mm"] if "offset_mm" in cs else cfg["offset_sign"]*0.5*cs["dc"]*tw); q["membrane_offset"] = str(TH.MembraneOffset)
                q["thickness_state"] = [str(TH.ObjectState), str(TH.OffsetType)]
                if str(TH.ObjectState) != "FullyDefined": raise Exception("thickness object not defined")
            ExtAPI.Application.Messages.Clear(); st.ClearGeneratedData(); sol.Solve(True)
            q["solve_s"] = time.time()-t1; q["state"] = str(sol.ObjectState); q["messages"] = msgs()
            if q["state"] != "Solved": raise Exception("not solved")
            T = [float(v) for v in st.GetResultsData().ListTimeFreq]; curve = []; tx = time.time()
            def shorten(t): return t*H1 if t <= 1 else H1 + (t-1)*(H2-H1)
            def slow(t):
                for g in F: g.DisplayTime = Quantity(t, "sec")
                sol.EvaluateAllResults(); return (F[0].ZAxis.Value, F[1].ZAxis.Value)
            # every 4th point first, then every point around the highest load, until the peak has both neighbours read
            got = {}; m = len(T)
            def rd(i):
                if 0 <= i < m and i not in got: got[i] = slow(T[i])
            for i in list(range(0, m, 2 if cfg.get("yield_only") else 4)) + [m-1]: rd(i)
            while True:
                k = max(got, key=lambda i: abs(got[i][0])); n0 = len(got)
                for i in range(k-4, k+5): rd(i)
                if len(got) == n0: break
            curve = [(T[i], shorten(T[i]), got[i][0], got[i][1]) for i in sorted(got)]; q["curve_method"] = "%d of %d points read" % (len(got), m)
            vv = [c[2] for c in curve]
            if any([vv[i] == vv[i+1] and abs(vv[i]) > 1.0 for i in range(len(vv)-1)]): raise Exception("frozen reaction values: results were not read, curve rejected")
            if "fr_attrs" not in r: r["fr_attrs"] = [x for x in dir(F[0]) if any([w in x.lower() for w in ("plot", "tabul", "export", "data", "value", "maximum")])]
            q["export_s"] = time.time()-tx
            f = open(D + "\\" + cs["id"] + "_curve.csv", "w"); f.write("time,shortening_mm,Rz_fixed_N,Rz_loaded_N\n")
            for c in curve: f.write("%.9g,%.9g,%.9g,%.9g\n" % c)
            f.close(); k = max(range(len(curve)), key=lambda i: abs(curve[i][2])); pk = abs(curve[k][2])
            q["peak_kN"] = pk/1000; q["peak_over_Py"] = pk/PY; q["peak_shortening_mm"] = curve[k][1]; q["final_over_peak"] = abs(curve[-1][2])/pk
            q["force_balance_pct"] = 100*max([abs(c[2]+c[3]) for c in curve])/pk; q["points"] = len(curve)
            # failure mode: where the tube bends and where its section flattens, at the peak and at the end
            try:
                U = sol.AddDirectionalDeformation(); U.NormalOrientation = NormalOrientationType.YAxis; q["shape"] = {}
                topl = dict([(round(O[n][0], 5), n) for n in O if abs(O[n][1]) < 1.0]); botl = sorted([(O[n][0], n) for n in O if abs(abs(O[n][1])-180.0) < 1.0])
                tops = sorted([(z, n) for z, n in topl.items()])
                for nm, tm in (("peak", curve[k][0]), ("end", curve[-1][0])):
                    U.DisplayTime = Quantity(tm, "sec"); U.EvaluateAllResults() if hasattr(U, "EvaluateAllResults") else sol.EvaluateAllResults()
                    fn = D + "\\" + cs["id"] + "_uy_" + nm + ".txt"; U.ExportToTextFile(fn); uy = {}
                    if "(m)" not in open(fn).readline(): raise Exception("text file is not in metres: " + fn)
                    for ln in open(fn).read().splitlines()[1:]: c_ = ln.split("\t"); uy[int(c_[0])] = 1000*float(c_[-1])
                    P = [(z1, uy[n1], uy[n2]) for (z1, n1), (z2, n2) in zip(tops, botl)] if len(tops) == len(botl) else []
                    fl = max(P, key=lambda v: abs(v[1]-v[2])); bd = max(P, key=lambda v: abs(v[2]))
                    q["shape"][nm] = {"diameter_change_mm": fl[1]-fl[2], "diameter_change_at_s_over_D": (fl[0]-zc)/OD, "bottom_line_move_mm": bd[2], "bottom_line_move_at_s_over_D": (bd[0]-zc)/OD}
                U.Delete()
            except Exception: q["shape_error"] = traceback.format_exc()[-600:]
            q["ok"] = (cfg.get("yield_only", False) or q["final_over_peak"] <= 0.9) and q["force_balance_pct"] <= 0.5
        except Exception: q["ok"] = False; q["error"] = traceback.format_exc()
        q["total_s"] = time.time()-t1; step("case " + cs["id"])
    r["ok"] = all([q["ok"] for q in r["cases"]]); save()
except Exception:
    r["error"] = traceback.format_exc(); r["messages"] = msgs(); save()
