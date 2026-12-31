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
    OD, L, Ri, e0 = [cfg[k]/1000.0 for k in ("OD_mm", "L_mm", "Rref_mm", "bow_mm")]; zc = L/2; tol = 0.2*Ri*math.radians(360.0/cfg["n_around"])
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]
    for o in [c for c in st.Children if hasattr(c, "Delete") and c.DataModelObjectCategory not in (DataModelObjectCategory.AnalysisSettings, DataModelObjectCategory.Solution)]: o.Delete()
    for o in [c for c in st.Solution.Children if hasattr(c, "Delete") and c.DataModelObjectCategory != DataModelObjectCategory.SolutionInformation]: o.Delete()
    for o in list(model.Mesh.Children): o.Delete()
    if model.NamedSelections:
        for o in list(model.NamedSelections.Children): o.Delete()
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); r["bodies"] = list(B.keys())
    tube = [B[k] for k in ("END_A", "MID", "END_B")]; I = B["INDENTER"]
    for b in tube: b.Thickness = mm(cfg["t_mm"]); b.ShellOffsetType = ShellOffsetType.Middle
    I.Thickness = mm(cfg["t_mm"]); I.StiffnessBehavior = StiffnessBehavior.Rigid
    fc = lambda b: [x.Id for x in b.GetGeoBody().Faces]; ed = lambda b: [x.Id for x in b.GetGeoBody().Edges]
    tf = [i for b in tube for i in fc(b)]; te = sorted(set([i for b in tube for i in ed(b)])); r["tube_edges"] = len(te)
    mesh = model.Mesh; mesh.ElementOrder = ElementOrder.Linear; mesh.ElementSize = mm(cfg["end_size_mm"])
    z = mesh.AddSizing(); z.Location = sel(te); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = cfg["n_around"]; z.Behavior = SizingBehavior.Hard
    z = mesh.AddSizing(); z.Location = sel(fc(B["MID"])); z.ElementSize = mm(cfg["mid_size_mm"]); z.Behavior = SizingBehavior.Hard
    z = mesh.AddSizing(); z.Location = sel(fc(I)); z.ElementSize = mm(cfg["indenter_size_mm"]); z.Behavior = SizingBehavior.Hard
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
    if n3 or inn or worst_z > cfg.get("align_tol", 0.02)*h or worst_a > 0.2: raise Exception("mesh does not meet the alignment rule; not solving")
    for c in list(model.Connections.Children): c.Delete()
    ct = model.Connections.AddContactRegion(); ct.SourceLocation = sel(fc(B["MID"])); ct.TargetLocation = sel(fc(I))
    ct.ContactType = ContactType.Frictional; ct.FrictionCoefficient = cfg["mu"]; ct.Behavior = ContactBehavior.Asymmetric
    ct.ContactShellFace = ShellFaceType.Top; ct.TargetShellFace = ShellFaceType.Top; r["contact_state"] = str(ct.ObjectState)
    bot = [n for n in X if abs(abs(ang[n]) - 180.0) < 0.5*da]; zmin = min(bot, key=lambda n: abs(X[n][2]-zc)); top = min([n for n in X if abs(ang[n]) < 0.5*da], key=lambda n: abs(X[n][2]-zc))
    r["n_bottom"] = len(bot)
    r["ns_log"] = []
    def pick(name, want, ylo, yhi, zlo=None, zhi=None):
        q = model.AddNamedSelection(); q.Name = name; q.ScopingMethod = GeometryDefineByType.Worksheet
        for k, (ax, lo, hi) in enumerate([("X", -tol, tol), ("Y", ylo, yhi)] + ([("Z", zlo, zhi)] if zlo is not None else [])):
            c = Ansys.ACT.Automation.Mechanical.NamedSelectionCriterion(); c.Active = True
            c.Action = SelectionActionType.Add if k == 0 else SelectionActionType.Filter
            c.EntityType = SelectionType.MeshNode; c.Criterion = getattr(SelectionCriterionType, "Location" + ax); c.Operator = SelectionOperatorType.RangeInclude
            c.LowerBound = Quantity(lo, "m"); c.UpperBound = Quantity(hi, "m"); q.GenerationCriteria.Add(c)
        q.Generate(); got = set(q.Location.Ids) if q.Location else set(); w = set(want)
        r["ns_log"].append([name, len(w), len(got), len(got - w), len(w - got)]); save()
        if got != w: raise Exception(name + ": wrong nodes selected")
        return q
    hs = (int(round(OD/h)) + 0.5)*h  # restraint starts just beyond 1.0 D, midway between mesh lines
    far = Ri + e0 + 0.02*OD; low = 0.02*OD; tl = [n for n in X if abs(ang[n]) < 0.5*da]
    N1 = pick("BOTTOM_LINE", bot, -far, -low); N2 = pick("Z_NODE", [zmin], -far, -low, zc-0.3*h, zc+0.3*h)
    T1 = pick("TOP_A", [n for n in tl if X[n][2] <= zc-hs], low, far, -0.5*h, zc-hs); T2 = pick("TOP_B", [n for n in tl if X[n][2] >= zc+hs], low, far, zc+hs, L+0.5*h)
    a = st.AnalysisSettings; a.NumberOfSteps = 2; a.LargeDeflection = True
    for k in (1, 2):
        a.SetAutomaticTimeStepping(k, AutomaticTimeStepping.On); a.SetDefineBy(k, TimeStepDefineByType.Substeps)
        a.SetInitialSubsteps(k, 25); a.SetMinimumSubsteps(k, 10); a.SetMaximumSubsteps(k, 1000)
    tt = [Quantity(x, "sec") for x in (0, 1, 2)]
    def table(fld, vals): fld.Inputs[0].DiscreteValues = tt; fld.Output.DiscreteValues = vals
    for N, comps in ((N1, "XY"), (N2, "Z"), (T1, "X"), (T2, "X")):
        q = st.AddNodalDisplacement(); q.Location = N
        for c in comps: table(getattr(q, c + "Component"), [mm(0)]*3)
    rd = st.AddRemoteDisplacement(); rd.Location = sel(fc(I))
    table(rd.XComponent, [mm(0)]*3); table(rd.ZComponent, [mm(0)]*3); lift = 0.03*cfg["OD_mm"]
    for f_ in (rd.RotationX, rd.RotationY, rd.RotationZ): table(f_, [Quantity(0, "deg")]*3)
    sol = st.Solution; defs = {}
    for t in (1, 2):
        for ax in "XYZ":
            u = sol.AddDirectionalDeformation(); u.Location = sel(tf); u.NormalOrientation = getattr(NormalOrientationType, ax + "Axis"); u.DisplayTime = Quantity(t, "sec"); defs[(t, ax)] = u
    ep = sol.AddEquivalentPlasticStrain(); ep.Location = sel(tf)
    fr = sol.AddForceReaction(); fr.LocationMethod = LocationDefinitionMethod.BoundaryCondition; fr.BoundaryConditionSelection = rd
    def states():
        L = []
        for o in list(st.Children) + list(sol.Children) + list(model.Connections.Children) + list(model.NamedSelections.Children) + list(B.values()):
            L.append([o.Name, str(getattr(o, "ObjectState", "none"))])
        return L
    r["states_after"] = states(); save()
    bad = [q for q in r["states_after"] if q[1] in ("UnderDefined", "Suppressed") and q[0] != "Solution"]
    if bad: raise Exception("not solving, undefined objects: " + str(bad))
    step("setup done")
    target = cfg["target_mm"]; travel = cfg.get("travel_mm", target + 0.035*cfg["OD_mm"]); r["tries"] = []; hit = False
    for go in range(5):
        table(rd.YComponent, [mm(0), mm(-travel), mm(lift)]); ExtAPI.Application.Messages.Clear(); t1 = time.time()
        sol.Solve(True); state = str(sol.ObjectState); r["state"] = state; r["messages"] = msgs()
        if state != "Solved": r["tries"].append([travel, state]); save(); raise Exception("solution state " + state)
        data = {}
        for (t, ax), u in defs.items():
            fn = D + "\\%s_u%s%d.txt" % (cfg["tag"], ax, t); u.ExportToTextFile(fn)
            for ln in open(fn).read().splitlines()[1:]: c = ln.split("\t"); data.setdefault(int(c[0]), {})[(t, ax)] = float(c[-1])
        dent = -1000*data[top][(2, "Y")]; r["tries"].append([travel, dent, time.time()-t1]); step("try %d travel %.3f dent %.3f" % (go+1, travel, dent))
        if abs(dent/target-1) <= 0.02: hit = True; break
        T = r["tries"]
        slope = (T[-1][0]-T[-2][0])/(T[-1][1]-T[-2][1]) if len(T) > 1 and abs(T[-1][1]-T[-2][1]) > 1e-6 else 1.1
        travel = max(0.5*target, travel + min(max(slope, 0.5), 2.5)*(target-dent))
    r["peak_plastic_strain"] = str(ep.Maximum)
    for t in (1, 2):
        fr.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); r["indenter_force_Y_t%d" % t] = str(fr.YAxis)
    f = open(D + "\\" + cfg["tag"] + "_nodes.csv", "w"); f.write("node,x,y,z,angle_deg,ux1,uy1,uz1,ux2,uy2,uz2\n")
    for n in sorted(X): f.write("%d,%.9g,%.9g,%.9g,%.6g,%s\n" % ((n,) + X[n] + (ang[n], ",".join(["%.9g" % data[n][(t, ax)] for t in (1, 2) for ax in "XYZ"]))))
    f.close(); r["permanent_dent_mm"] = dent; r["dent_over_target"] = dent/target; r["travel_mm"] = travel
    r["max_disp_mm"] = 1000*max([abs(data[n][(1, ax)]) for n in X for ax in "XYZ"])
    # mirror partner = nearest node on the opposite mesh line; its distance is checked, never skipped
    lines = {}
    for n in X: lines.setdefault(int(round(ang[n]/da)) % cfg["n_around"], []).append(n)
    asym = 0.0; gap = 0.0
    for k, ns_ in lines.items():
        other = sorted([(X[n][2], n) for n in lines[(-k) % cfg["n_around"]]]); mine = sorted([(X[n][2], n) for n in ns_])
        if len(other) != len(mine): raise Exception("mirror lines have different node counts")
        for p, q in zip(mine, other): gap = max(gap, abs(p[0]-q[0])); asym = max(asym, abs(data[p[1]][(2, "Y")]-data[q[1]][(2, "Y")]))
    r["mirror_gap_mm"] = 1000*gap; r["asymmetry_mm"] = 1000*asym
    if gap > 0.2*h: raise Exception("mirror nodes do not match")
    r["ok"] = hit and r["max_disp_mm"] <= 1.15*travel and r["asymmetry_mm"] <= 0.01*dent; step("exported")
except Exception:
    r["error"] = traceback.format_exc(); r["messages"] = msgs(); save()







