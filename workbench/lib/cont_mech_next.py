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
    OD, L, Ri, e0 = [cfg[k]/1000.0 for k in ("OD_mm", "L_mm", "Rref_mm", "bow_mm")]; zc = cfg.get("dent_z_mm", 1000*L/2)/1000.0; FIX = cfg.get("ends") == "fixed"; tol = 0.2*Ri*math.radians(360.0/cfg["n_around"])
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]
    for o in [c for c in st.Children if hasattr(c, "Delete") and c.DataModelObjectCategory not in (DataModelObjectCategory.AnalysisSettings, DataModelObjectCategory.Solution)]: o.Delete()
    for o in [c for c in st.Solution.Children if hasattr(c, "Delete") and c.DataModelObjectCategory != DataModelObjectCategory.SolutionInformation]: o.Delete()
    for o in list(model.Mesh.Children): o.Delete()
    if model.RemotePoints:
        for o in list(model.RemotePoints.Children): o.Delete()
    try: st.AnalysisSettings.RestartType = RestartType.ProgramControlled
    except Exception: pass
    try: st.ClearGeneratedData()
    except Exception: pass
    if model.NamedSelections:
        for o in list(model.NamedSelections.Children): o.Delete()
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); r["bodies"] = list(B.keys())
    tube = [B[k] for k in ("END_A", "MID", "END_B")]; I = B["INDENTER"]
    for b in tube: b.Thickness = mm(cfg["t_mm"]); b.ShellOffsetType = ShellOffsetType.Middle
    skin = B.get("SKIN"); sf = cfg.get("skin_frac", 0)
    if bool(skin) != (sf > 0): raise Exception("outer layer missing or unexpected")
    if skin:
        # outer layer = the wall that corrosion will remove; both layers refer to the same mid-wall surface and share its nodes
        for b, th, off in ((B["MID"], (1-sf)*cfg["t_mm"], 0.5*sf*cfg["t_mm"]), (skin, sf*cfg["t_mm"], -0.5*(1-sf)*cfg["t_mm"])):
            b.Thickness = mm(th); TH = model.Geometry.AddThickness(); TH.Location = sel([x.Id for x in b.GetGeoBody().Faces]); TH.ThicknessField.Output.DiscreteValues = [mm(th)]
            TH.OffsetType = ShellOffsetType.UserDefined; TH.MembraneOffset = mm(cfg["offset_sign"]*off); r.setdefault("layers", []).append([b.Name, str(TH.MembraneOffset), str(TH.ObjectState)])
    I.Thickness = mm(cfg["t_mm"]); I.StiffnessBehavior = StiffnessBehavior.Rigid
    fc = lambda b: [x.Id for x in b.GetGeoBody().Faces]; ed = lambda b: [x.Id for x in b.GetGeoBody().Edges]
    tf = [i for b in tube for i in fc(b)]; te = sorted(set([i for b in tube for i in ed(b)])); r["tube_edges"] = len(te)
    mesh = model.Mesh; mesh.ElementOrder = ElementOrder.Linear; mesh.ElementSize = mm(cfg["end_size_mm"])
    z = mesh.AddSizing(); z.Location = sel(te); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = cfg["n_around"]; z.Behavior = SizingBehavior.Hard
    z = mesh.AddSizing(); z.Location = sel(fc(B["MID"])); z.ElementSize = mm(cfg["mid_size_mm"]); z.Behavior = SizingBehavior.Hard
    z = mesh.AddSizing(); z.Location = sel(fc(I)); z.ElementSize = mm(cfg["indenter_size_mm"]); z.Behavior = SizingBehavior.Hard
    fm = mesh.AddFaceMeshing(); fm.Location = sel(tf); fm.MappedMesh = True
    if skin:
        z = mesh.AddSizing(); z.Location = sel(ed(skin)); z.Type = SizingType.NumberOfDivisions; z.NumberOfDivisions = cfg["n_around"]; z.Behavior = SizingBehavior.Hard
        z = mesh.AddSizing(); z.Location = sel(fc(skin)); z.ElementSize = mm(cfg["mid_size_mm"]); z.Behavior = SizingBehavior.Hard
        fm = mesh.AddFaceMeshing(); fm.Location = sel(fc(skin)); fm.MappedMesh = True
    mesh.GenerateMesh(); r["nodes_before_merge"] = mesh.Nodes
    if skin:
        for o in list(model.Children):
            if "MeshEdit" in str(o.DataModelObjectCategory): o.Delete()
        nm = model.AddMeshEdit().AddNodeMerge(); r["merge_attrs"] = [x for x in dir(nm) if not x.startswith("_")]; save()
        for at in ("PrimaryLocation", "MasterLocation", "SourceLocation", "Location"):
            if hasattr(nm, at): setattr(nm, at, sel(fc(B["MID"]))); r["merge_primary"] = at; break
        for at in ("SecondaryLocation", "SlaveLocation", "TargetLocation"):
            if hasattr(nm, at): setattr(nm, at, sel(fc(skin))); r["merge_secondary"] = at; break
        nm.ToleranceValue = mm(0.05*cfg["mid_size_mm"]); nm.Generate(); r["merge_state"] = str(nm.ObjectState)
    r["nodes"] = mesh.Nodes; r["elements"] = mesh.Elements; step("meshed")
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
    he = 0.5*cfg["end_size_mm"]/1000.0; bot = [n for n in bot if he < X[n][2] < L-he]; tl = [n for n in tl if he < X[n][2] < L-he]; N1 = pick("BOTTOM_LINE", bot, -far, -low, he, L-he); N2 = pick("Z_NODE", [zmin], -far, -low, zc-0.3*h, zc+0.3*h)
    T1 = pick("TOP_A", [n for n in tl if X[n][2] <= zc-hs], low, far, he, zc-hs); T2 = pick("TOP_B", [n for n in tl if X[n][2] >= zc+hs], low, far, zc+hs, L-he)
    a = st.AnalysisSettings; a.NumberOfSteps = 5; a.LargeDeflection = True
    for k in (1, 2):
        a.SetAutomaticTimeStepping(k, AutomaticTimeStepping.On); a.SetDefineBy(k, TimeStepDefineByType.Substeps)
        a.SetInitialSubsteps(k, 25); a.SetMinimumSubsteps(k, 10); a.SetMaximumSubsteps(k, 1000)
    # step 3: ends attached in ONE substep (with more, the solver carries the first correction on as a drift); step 4: denting supports released; step 5: compression
    a.SetAutomaticTimeStepping(3, AutomaticTimeStepping.Off); a.SetDefineBy(3, TimeStepDefineByType.Substeps); a.SetNumberOfSubSteps(3, 1)
    for k in (4, 5): a.SetAutomaticTimeStepping(k, AutomaticTimeStepping.On); a.SetDefineBy(k, TimeStepDefineByType.Substeps)
    a.SetInitialSubsteps(4, 10); a.SetMinimumSubsteps(4, 5); a.SetMaximumSubsteps(4, 4000)   # release only
    a.SetInitialSubsteps(5, cfg["fine_steps"]); a.SetMinimumSubsteps(5, cfg["fine_steps"]); a.SetMaximumSubsteps(5, 4000)
    tt = [Quantity(x, "sec") for x in (0, 1, 2, 3, 4, 5)]
    def table(fld, vals): fld.Inputs[0].DiscreteValues = tt; fld.Output.DiscreteValues = vals
    SUP = []; EPS = 0.001; ROLL = cfg.get("support") == "rollers"; Z0 = [cfg.get("z_free_mm", 0.0)]
    for N, comps in (() if ROLL else ((N1, "XY"), (N2, "Z"), (T1, "X"), (T2, "X"))):
        q = st.AddNodalDisplacement(); q.Location = N
        SUP.append(q)
        for c in comps: table(getattr(q, c + "Component"), [mm(0)]*6)
    rd = st.AddRemoteDisplacement(); rd.Location = sel(fc(I))
    table(rd.XComponent, [mm(0)]*6); table(rd.ZComponent, [mm(0)]*6); lift = 0.03*cfg["OD_mm"]
    for f_ in (rd.RotationX, rd.RotationY, rd.RotationZ): table(f_, [Quantity(0, "deg")]*6)
    zlo = min([v[2] for v in X.values()]); zhi = max([v[2] for v in X.values()]); hz = cfg["end_size_mm"]/1000.0; RD = []; zload = zhi
    if ROLL: zload = max([v[2] for v in X.values() if v[2] < zhi-0.5*hz])   # axial push on the next row of nodes, sideways support on the end row (two remote displacements cannot share one point)
    zrot = min([v[2] for v in X.values() if v[2] > zlo+0.5*hz]); ROT = None; TH = list(cfg.get("rot_free_deg", [0.0, 0.0]))   # fixed ends: rotation held on the row next to each end, from step 3 on
    if FIX and not ROLL: raise Exception("fixed ends need roller denting")
    r["axial_ring_from_end_mm"] = 1000*(zhi-zload)
    for i, ze in enumerate((zlo, zhi) + ((zload,) if ROLL else ()) + ((zrot,) if FIX else ())):
        want = set([n for n in X if abs(X[n][2]-ze) < 0.3*hz]); q = model.AddNamedSelection(); q.Name = "END%d" % i; q.ScopingMethod = GeometryDefineByType.Worksheet
        c = Ansys.ACT.Automation.Mechanical.NamedSelectionCriterion(); c.Active = True; c.Action = SelectionActionType.Add
        c.EntityType = SelectionType.MeshNode; c.Criterion = SelectionCriterionType.LocationZ; c.Operator = SelectionOperatorType.RangeInclude
        c.LowerBound = Quantity(ze-0.3*hz, "m"); c.UpperBound = Quantity(ze+0.3*hz, "m"); q.GenerationCriteria.Add(c); q.Generate()
        if set(q.Location.Ids) != want or (ROLL and len(want) != cfg["n_around"]): raise Exception("end nodes wrong")
        rp = model.AddRemotePoint(); rp.Name = "RP%d" % i; rp.Location = q; rp.Behavior = LoadBehavior.Rigid; rp.XCoordinate = mm(0); rp.YCoordinate = mm(0); rp.ZCoordinate = Quantity(ze, "m")
        d = st.AddRemoteDisplacement(); d.Location = rp
        if i < 2: table(d.XComponent, [mm(0)]*6); table(d.YComponent, [mm(0)]*6)
        if ROLL and i == 1: LAT = d; continue   # roller end: held sideways in every step
        if i == 3: ROT = d; continue
        RD.append(d); table(d.ZComponent, [mm(0)]*6)
    def hold_rot():
        if not FIX: return
        for d_, th in ((ROT, TH[0]), (RD[1], TH[1])): table(d_.RotationX, [Quantity(0, "deg")] + [Quantity(th, "deg")]*5); table(d_.RotationY, [Quantity(0, "deg")]*6)
    hold_rot()
    table(RD[0].RotationZ, [Quantity(0, "deg")]*6)
    r["support_methods"] = [x for x in dir(RD[1]) if "ctiv" in x]; save()
    # the indenter is gone before compression: its contact is switched off in step 3
    if cfg.get("contact_off", True):
        cc = st.AddContactStepControl(); cc.ContactSelection = ct; [cc.SetActivateAtLoadStep(k, False) for k in (3, 4, 5)]
        r["contact_active"] = [str(cc.GetActivateAtLoadStep(k)) for k in (1, 2, 3, 4, 5)] + [str(cc.ObjectState), str(cc.ContactSelection.Name)]; save()
        if r["contact_active"][:5] != ["True", "True", "False", "False", "False"]: raise Exception("contact not switched as intended")
    # denting supports act in steps 1 and 2 only, end supports in step 3 only
    for q in SUP: q.SetActivateAtLoadStep(4, False); q.SetActivateAtLoadStep(5, False)
    for q in ((RD[1:] if ROLL else RD) + ([ROT] if FIX else [])): q.SetActivateAtLoadStep(1, False); q.SetActivateAtLoadStep(2, False)
    r["active"] = [[q.Name] + [bool(q.GetActivateAtLoadStep(k)) for k in (1, 2, 3, 4, 5)] for q in SUP + RD]; save()
    if [v[1:] for v in r["active"]] != [[True, True, True, False, False]]*len(SUP) + [[ROLL, ROLL, True, True, True], [False, False, True, True, True]]: raise Exception("supports not switched as intended")
    if FIX:
        r["rot_active"] = [bool(ROT.GetActivateAtLoadStep(k)) for k in (1, 2, 3, 4, 5)]
        if r["rot_active"] != [False, False, True, True, True]: raise Exception("rotation supports not switched as intended")
    def ring_rot(uz, ze):   # rotation about X (degrees) of a rigid row of nodes: slope of axial movement against height
        N_ = [n for n in X if abs(X[n][2]-ze) < 0.3*hz]; ym = sum([X[n][1] for n in N_])/len(N_); um = sum([uz[n] for n in N_])/len(N_)
        return math.degrees(sum([(X[n][1]-ym)*(uz[n]-um) for n in N_])/sum([(X[n][1]-ym)**2 for n in N_]))
    pc = cfg.get("patch")
    if pc:
        # corrosion after denting: outer-layer elements over the patch are removed at the start of step 3
        if not skin: raise Exception("a patch needs the outer layer")
        pid = []; reg = md.MeshRegionById(skin.GetGeoBody().Id)
        for eid in reg.ElementIds:
            nn = list(md.ElementById(eid).NodeIds)[:4]
            if [n for n in nn if n not in X]: raise Exception("outer layer does not share the tube nodes")
            zz = sum([X[n][2] for n in nn])/4.0; v = [math.radians(ang[n]) for n in nn]
            aa = math.degrees(math.atan2(sum([math.sin(q) for q in v]), sum([math.cos(q) for q in v]))); d_ = (aa - pc["phi"] + 180.0) % 360.0 - 180.0
            if abs(zz - zc - pc["s"]*OD) < 0.5*pc["Lc"]*OD and abs(d_) < 0.5*pc["width"]: pid.append(eid)
        want = int(round(pc["Lc"]*OD/h))*int(round(pc["width"]/da)); r["patch_elements"] = [len(pid), want]
        if len(pid) != want: raise Exception("patch has %d elements, expected %d" % (len(pid), want))
        # the object accepts only bodies or a rule-based named selection; the selection must equal the element list found above
        q0 = model.AddNamedSelection(); q0.Name = "SKIN_BODY"; q0.Location = sel([skin.GetGeoBody().Id]); ns_ = model.AddNamedSelection(); ns_.Name = "PATCH"; ns_.ScopingMethod = GeometryDefineByType.Worksheet
        def crit(action, **kw):
            c_ = Ansys.ACT.Automation.Mechanical.NamedSelectionCriterion(); c_.Active = True; c_.Action = action
            for n_, v_ in kw.items(): setattr(c_, n_, v_)
            ns_.GenerationCriteria.Add(c_)
        ME = SelectionType.MeshElement; zp = zc + pc["s"]*OD; yb = -e0*math.sin(math.pi*zp/L); hs = Ri*math.cos(math.radians(0.5*pc["width"]))
        if pc["phi"] not in (0, 180): raise Exception("patch selection is written for phi 0 and 180 only")
        crit(SelectionActionType.Add, EntityType=SelectionType.GeoBody, Criterion=SelectionCriterionType.NamedSelection, Operator=SelectionOperatorType.Equal, Value=q0)
        crit(SelectionActionType.Convert, EntityType=ME)
        crit(SelectionActionType.Filter, EntityType=ME, Criterion=SelectionCriterionType.LocationZ, Operator=SelectionOperatorType.RangeInclude, LowerBound=Quantity(zp-0.5*pc["Lc"]*OD, "m"), UpperBound=Quantity(zp+0.5*pc["Lc"]*OD, "m"))
        crit(SelectionActionType.Filter, EntityType=ME, Criterion=SelectionCriterionType.LocationY, Operator=SelectionOperatorType.GreaterThan if pc["phi"] == 0 else SelectionOperatorType.LessThan, Value=Quantity(yb+hs if pc["phi"] == 0 else yb-hs, "m"))
        ns_.Generate(); got = list(ns_.Location.Ids); r["patch_selection"] = [str(ns_.ObjectState), len(got), set(got) == set(pid)]; save()
        if set(got) != set(pid): raise Exception("patch selection does not match the element list")
        eb = st.AddElementBirthAndDeath(); eb.Location = ns_
        r["eb_attrs"] = [x for x in dir(eb) if not x.startswith("_")]; r["eb_default"] = [str(eb.GetActivateAtLoadStep(k_)) for k_ in (1, 2, 3)]; save()
        for k_, alive in ((1, True), (2, True), (3, True), (4, False), (5, False)): eb.SetActivateAtLoadStep(k_, alive)
        r["eb_set"] = [str(eb.GetActivateAtLoadStep(k_)) for k_ in (1, 2, 3)] + [str(eb.ObjectState)]
    sol = st.Solution; defs = {}
    for t in (1, 2):
        for ax in "XYZ":
            u = sol.AddDirectionalDeformation(); u.Location = sel(tf); u.NormalOrientation = getattr(NormalOrientationType, ax + "Axis"); u.DisplayTime = Quantity(t, "sec"); defs[(t, ax)] = u
    ep = sol.AddEquivalentPlasticStrain(); ep.Location = sel(tf)
    fr = sol.AddForceReaction(); fr.LocationMethod = LocationDefinitionMethod.BoundaryCondition; fr.BoundaryConditionSelection = rd
    EF = []
    for q in RD: e_ = sol.AddForceReaction(); e_.LocationMethod = LocationDefinitionMethod.BoundaryCondition; e_.BoundaryConditionSelection = q; EF.append(e_)
    def states():
        L = []
        for o in list(st.Children) + list(sol.Children) + list(model.Connections.Children) + list(model.NamedSelections.Children) + list(B.values()):
            L.append([o.Name, str(getattr(o, "ObjectState", "none"))])
        return L
    r["states_after"] = states(); save()
    bad = [q for q in r["states_after"] if q[1] in ("UnderDefined", "Suppressed") and q[0] != "Solution"]
    if bad: raise Exception("not solving, undefined objects: " + str(bad))
    step("setup done")
    def push(H, n):
        table(RD[1].ZComponent, [mm(0)] + [mm(Z0[0])]*3 + [mm(Z0[0]-EPS*H), mm(Z0[0]-H)]); a.SetInitialSubsteps(5, n); a.SetMinimumSubsteps(5, n); a.SetMaximumSubsteps(5, 4000)
    push(cfg["shorten_mm"], cfg["fine_steps"])
    target = cfg["target_mm"]; travel = cfg.get("travel_mm", target + 0.035*cfg["OD_mm"]); r["tries"] = []; hit = False
    r["failed_solves"] = []; nfine = cfg["fine_steps"]
    for go in range(7):
        table(rd.YComponent, [mm(0), mm(-travel), mm(lift), mm(lift), mm(lift), mm(lift)]); ExtAPI.Application.Messages.Clear(); t1 = time.time()
        sol.Solve(True); state = str(sol.ObjectState); r["state"] = state; r["messages"] = msgs()
        if state != "Solved":
            # remedies in the order fixed in the plan: 1 smaller steps, 2 built-in stabilisation (its energy is checked below)
            r["failed_solves"].append([travel, nfine, state, r["messages"]]); nf = len(r["failed_solves"]); save()
            if cfg.get("release_only") and SUP:
                # diagnosis: after release the ends are the only supports, so their side forces must sum to zero
                T_ = [float(v) for v in st.GetResultsData().ListTimeFreq]; r["times"] = T_; r["diag"] = []; r["hold"] = []
                nm_ = [("bottom", SUP[0], "Y"), ("z_node", SUP[1], "Z"), ("indenter", rd, "Y")]
                for nm, bc, ax in nm_:
                    fq = sol.AddForceReaction(); fq.LocationMethod = LocationDefinitionMethod.BoundaryCondition; fq.BoundaryConditionSelection = bc
                    for tm in (1, 2):
                        try: fq.DisplayTime = Quantity(tm, "sec"); sol.EvaluateAllResults(); r["hold"].append([nm, tm, getattr(fq, ax + "Axis").Value])
                        except Exception: r["hold"].append([nm, tm, "failed"])
                ud = sol.AddDirectionalDeformation(); ud.Location = sel(tf); ud.NormalOrientation = NormalOrientationType.YAxis
                bl = sorted([(X[n][2], n) for n in X if abs(abs(ang[n])-180.0) < 1.0]); ix = [int(round(f_*(len(bl)-1))) for f_ in (0, .1, .25, .4, .5, .6, .75, .9, 1)]
                for tm in [v for v in T_ if v >= 2.0 - 1e-9]:
                    ud.DisplayTime = Quantity(tm, "sec")
                    for e_ in EF: e_.DisplayTime = Quantity(tm, "sec")
                    sol.EvaluateAllResults(); fn = D + "\\" + cfg["tag"] + "_diag.txt"; ud.ExportToTextFile(fn)
                    yy = dict([(int(ln.split("\t")[0]), 1000*float(ln.split("\t")[-1])) for ln in open(fn).read().splitlines()[1:]])
                    F_ = [e_.YAxis.Value if tm > 2.0 + 1e-9 else None for e_ in EF] + [e_.ZAxis.Value if tm > 2.0 + 1e-9 else None for e_ in EF]
                    r["diag"].append([tm] + F_ + [round(yy[bl[k][1]], 3) for k in ix] + [round(yy[top], 3)])
                # full movement of every tube node at a few times, to check the end ties
                f_ = open(D + "\\" + cfg["tag"] + "_field.csv", "w"); f_.write("time,node,x,y,z,ux,uy,uz\n"); pickT = [v for v in T_ if v >= 2.0 - 1e-9 and v < 3.6][:]
                keep = [pickT[0], pickT[1]] + [v for v in pickT if abs(v-3.0) < 1e-6] + [v for v in pickT if v > 3.0 + 1e-6][:3]; UA = {}
                for ax in "XYZ": w = sol.AddDirectionalDeformation(); w.Location = sel(tf); w.NormalOrientation = getattr(NormalOrientationType, ax + "Axis"); UA[ax] = w
                for tm in keep:
                    dd_ = {}
                    for ax in "XYZ":
                        UA[ax].DisplayTime = Quantity(tm, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + cfg["tag"] + "_diag.txt"; UA[ax].ExportToTextFile(fn)
                        for ln in open(fn).read().splitlines()[1:]: dd_.setdefault(int(ln.split("\t")[0]), {})[ax] = float(ln.split("\t")[-1])
                    for n in X: f_.write("%.6g,%d,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g\n" % ((tm, n) + tuple(X[n]) + (dd_[n]["X"], dd_[n]["Y"], dd_[n]["Z"])))
                f_.close()
                save()
            if nf > cfg.get("max_retries", 2): raise Exception("solution state " + state)
            if nf == 1: nfine = int(2.5*nfine); push(cfg["shorten_mm"], nfine); note = "%d steps" % nfine
            else:
                a.SetStabilization(5, StabilizationType.Constant); a.SetStabilizationMethod(5, StabilizationMethod.Energy); a.SetStabilizationEnergyDissipationRatio(5, 1e-5)
                r["stabilised"] = [str(a.GetStabilization(5)), a.GetStabilizationEnergyDissipationRatio(5)]; note = "stabilisation"
            st.ClearGeneratedData(); step("failed, repeated with " + note); continue
        data = {}
        for (t, ax), u in defs.items():
            fn = D + "\\%s_u%s%d.txt" % (cfg["tag"], ax, t); u.ExportToTextFile(fn)
            if "(m)" not in open(fn).readline(): raise Exception("text file is not in metres: " + fn)
            for ln in open(fn).read().splitlines()[1:]: c = ln.split("\t"); data.setdefault(int(c[0]), {})[(t, ax)] = float(c[-1])
        # dent = loss of diameter at midspan; free position of the loaded end after unloading
        bmid = min([n for n in X if abs(abs(ang[n])-180.0) < 0.5*da], key=lambda n: abs(X[n][2]-zc)); eN = [n for n in X if abs(X[n][2]-zload) < 0.3*hz]
        zf = 1000*sum([data[n][(2, "Z")] for n in eN])/len(eN); r.setdefault("z_free_mm", []).append([Z0[0], zf]); r.setdefault("bow_added_mm", []).append(-1000*data[bmid][(2, "Y")])
        dent = 1000*(data[bmid][(2, "Y")]-data[top][(2, "Y")]); r["tries"].append([travel, dent, time.time()-t1]); step("try %d travel %.3f dent %.3f" % (go+1, travel, dent))
        z_ok = not ROLL or abs(zf-Z0[0]) <= cfg.get("z_tol_mm", 0.15)
        if FIX:
            tn = [ring_rot(dict([(n, data[n][(2, "Z")]) for n in X]), v) for v in (zrot, zload)]; r.setdefault("rot_free_deg", []).append([list(TH), tn])
            z_ok = z_ok and max([abs(math.radians(p_-q_)) for p_, q_ in zip(tn, TH)])*Ri*1000 <= cfg.get("rot_tol_mm", 0.05)   # edge movement at the tube wall
            if not z_ok or abs(dent/target-1) > cfg.get("dent_tol", 0.02): TH = tn; hold_rot()
        if abs(dent/target-1) <= cfg.get("dent_tol", 0.02) and (z_ok or cfg.get("release_only")): hit = True; break
        if ROLL: Z0[0] = zf; push(cfg["shorten_mm"], nfine)
        if abs(dent/target-1) <= cfg.get("dent_tol", 0.02): continue
        T = r["tries"]
        slope = (T[-1][0]-T[-2][0])/(T[-1][1]-T[-2][1]) if len(T) > 1 and abs(T[-1][1]-T[-2][1]) > 1e-6 else (2.3 if ROLL else 1.1)
        travel = max(0.5*target, travel + min(max(slope, 0.5), 8.0 if ROLL else 2.5)*(target-dent))
    if not hit: raise Exception("dent target not reached in 5 tries")
    dent_disp = dict([(n, dict([(k_, v_) for k_, v_ in data[n].items()])) for n in X])
    u3 = sol.AddDirectionalDeformation(); u3.Location = sel(tf); u3.NormalOrientation = NormalOrientationType.YAxis; u3.DisplayTime = Quantity(4, "sec"); r["support_reaction_Y_N"] = {}
    if SUP: hold = sol.AddForceReaction(); hold.LocationMethod = LocationDefinitionMethod.BoundaryCondition; hold.BoundaryConditionSelection = SUP[0]
    for t in ((1, 2) if SUP else ()): hold.DisplayTime = Quantity(t, "sec"); sol.EvaluateAllResults(); r["support_reaction_Y_N"][str(t)] = str(hold.YAxis)
    sol.EvaluateAllResults()
    fn = D + "\\" + cfg["tag"] + "_uY3.txt"; u3.ExportToTextFile(fn); y3 = dict([(int(ln.split("\t")[0]), float(ln.split("\t")[-1])) for ln in open(fn).read().splitlines()[1:]])
    bm = min([n for n in X if abs(abs(ang[n])-180.0) < 0.5*da], key=lambda n: abs(X[n][2]-zc)); r["release"] = {"bottom_mid_move_mm": 1000*(y3[bm]-data[bm][(2, "Y")]), "dent_after_release_mm": 1000*(y3[bm]-y3[top])}
    r["total_bow_mm"] = cfg["bow_mm"] - 1000*y3[bm]
    # bottom and crown lines at the end of unloading and after release, for a look at the shape
    line = []
    for n in X:
        if abs(abs(ang[n])-180.0) < 1.0 or abs(ang[n]) < 1.0: line.append([round(1000*(X[n][2]-zc), 3), int(round(ang[n])), 1000*data[n][(2, "Y")], 1000*y3[n]])
    r["lines"] = sorted(line); T_ = [float(v) for v in st.GetResultsData().ListTimeFreq]; r["times"] = T_; r["end_force_N"] = []
    # end reactions at many times in one evaluation: same values as one by one, about 20 times faster (checked on CHO_D2_att24)
    def end_forces(times):
        W = []
        for t_ in times:
            for q_ in RD: w_ = sol.AddForceReaction(); w_.LocationMethod = LocationDefinitionMethod.BoundaryCondition; w_.BoundaryConditionSelection = q_; w_.DisplayTime = Quantity(t_, "sec"); W.append(w_)
        sol.EvaluateAllResults(); out = [(W[2*k].ZAxis.Value, W[2*k+1].ZAxis.Value, W[2*k].YAxis.Value, W[2*k+1].YAxis.Value) for k in range(len(times))]
        for w_ in W: w_.Delete()
        return out
    tl_ = [v for v in T_ if 2.0 + 1e-9 < v <= 4.0 + 1e-9]
    for tm, v in zip(tl_, end_forces(tl_)): r["end_force_N"].append([tm] + list(v))
    wz = sol.AddDirectionalDeformation(); wz.Location = sel(tf); wz.NormalOrientation = NormalOrientationType.ZAxis; wz.DisplayTime = Quantity(4, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + cfg["tag"] + "_uz4.txt"; wz.ExportToTextFile(fn)
    uz = dict([(int(ln.split("\t")[0]), 1000*float(ln.split("\t")[-1])) for ln in open(fn).read().splitlines()[1:]]); wz.Delete(); r["ends_after_release_mm"] = []
    for ze in (zlo, zload): e_n = [n for n in X if abs(X[n][2]-ze) < 0.3*hz]; r["ends_after_release_mm"].append(sum([uz[n] for n in e_n])/len(e_n))
    r["ends_after_release_mm"][1] -= Z0[0]
    if max([abs(v) for v in r["ends_after_release_mm"]]) > 0.01 + EPS*cfg["shorten_mm"]: save(); raise Exception("ends moved during release: " + str(r["ends_after_release_mm"]))
    if cfg.get("release_only"): save(); raise Exception("release only, stopping here as asked")
    save()
    def read_case(cid, q, Hs):
        q["peak_plastic_strain"] = str(ep.Maximum)
        T3 = [float(v) for v in st.GetResultsData().ListTimeFreq if float(v) > 4.0 + 1e-9]; got = {}; H = Hs
        def rd3(L):
            L = sorted(set([i for i in L if 0 <= i < len(T3) and i not in got]))
            if L:
                for i, v in zip(L, end_forces([T3[i] for i in L])): got[i] = (v[0], v[1])
        rd3(list(range(0, len(T3), 4)) + [len(T3)-1])
        while True:
            k = max(got, key=lambda i: abs(got[i][0])); n0 = len(got)
            rd3(range(k-4, k+5))
            if len(got) == n0: break
        f = open(D + "\\" + cid + "_curve.csv", "w"); f.write("time,shortening_mm,Rz_fixed_N,Rz_loaded_N\n")
        for i in sorted(got): f.write("%.9g,%.9g,%.9g,%.9g\n" % (T3[i], (EPS+(T3[i]-4.0)*(1-EPS))*H, got[i][0], got[i][1]))
        f.close(); pk = abs(got[k][0]); PY = math.pi*(cfg["OD_mm"]-cfg["t_mm"])*cfg["t_mm"]*cfg["fy_MPa"]
        q["peak_kN"] = pk/1000; q["peak_over_Py"] = pk/PY; q["peak_shortening_mm"] = (EPS+(T3[k]-4.0)*(1-EPS))*H; q["final_over_peak"] = abs(got[len(T3)-1][0])/pk
        # did the ends really go where they were told?
        wz = sol.AddDirectionalDeformation(); wz.Location = sel(tf); wz.NormalOrientation = NormalOrientationType.ZAxis; q["end_check_mm"] = []
        q["rot_check_deg"] = []
        for tm in (3.0, 4.0, T3[k], T3[-1]):
            wz.DisplayTime = Quantity(tm, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + cid + "_uz.txt"; wz.ExportToTextFile(fn)
            uz = dict([(int(ln.split("\t")[0]), 1000*float(ln.split("\t")[-1])) for ln in open(fn).read().splitlines()[1:]]); me = []
            if FIX: q["rot_check_deg"].append([tm] + [ring_rot(dict([(n, uz[n]/1000.0) for n in X]), v) for v in (zrot, zload)] + TH)
            for ze in (zlo, zload): e_n = [n for n in X if abs(X[n][2]-ze) < 0.3*hz]; me.append(sum([uz[n] for n in e_n])/len(e_n))
            q["end_check_mm"].append([tm, me[0], me[1]-Z0[0], -(EPS*max(0.0, min(1.0, tm-3.0)) + max(0.0, tm-4.0)*(1-EPS))*H])
        wz.Delete(); q["ends_ok"] = max([max(abs(v[1]), abs(v[2]-v[3]))/max(0.01, 0.001*abs(v[3])) for v in q["end_check_mm"]]) < 1.0
        q["force_balance_pct"] = 100*max([abs(v[0]+v[1]) for v in got.values()])/pk; save()
        if r.get("stabilised"):
            en = {}
            w = sol.AddStabilizationEnergy(); w.Location = sel(tf); P_ = sol.AddEnergyProbe(); en = {"stabilisation": [], "strain": []}
            for tm in (T3[k], T3[-1]):
                w.DisplayTime = Quantity(tm, "sec"); P_.DisplayTime = Quantity(tm, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + cid + "_energy.txt"; w.ExportToTextFile(fn)
                en["stabilisation"].append(sum([float(ln.split("\t")[-1]) for ln in open(fn).read().splitlines()[1:]])); en["strain"].append(P_.StrainEnergy.Value)
            w.Delete(); P_.Delete()
            q["energy"] = en; q["stabilisation_pct"] = [100*x/y for x, y in zip(en["stabilisation"], en["strain"])]
        # failure mode: movement since the end of unloading, at the peak and at the end of loading
        try:
            U = sol.AddDirectionalDeformation(); U.Location = sel(tf); U.NormalOrientation = NormalOrientationType.YAxis; shp = {}
            tops = sorted([(X[n][2], n) for n in X if abs(ang[n]) < 1.0]); botl = sorted([(X[n][2], n) for n in X if abs(abs(ang[n])-180.0) < 1.0])
            if len(tops) != len(botl): raise Exception("top and bottom lines differ")
            for nm, tm in (("peak", T3[k]), ("end", T3[-1])):
                U.DisplayTime = Quantity(tm, "sec"); sol.EvaluateAllResults(); fn = D + "\\" + cid + "_uy_" + nm + ".txt"; U.ExportToTextFile(fn); uy = {}
                if "(m)" not in open(fn).readline(): raise Exception("text file is not in metres: " + fn)
                for ln in open(fn).read().splitlines()[1:]: c_ = ln.split("\t"); uy[int(c_[0])] = 1000*(float(c_[-1]) - dent_disp[int(c_[0])][(2, "Y")])
                P = [(z1, uy[n1], uy[n2]) for (z1, n1), (z2, n2) in zip(tops, botl)]; fl = max(P, key=lambda v: abs(v[1]-v[2])); bd = max(P, key=lambda v: abs(v[2]))
                shp[nm] = {"diameter_change_mm": fl[1]-fl[2], "diameter_change_at_s_over_D": (fl[0]-zc)/OD, "bottom_line_move_mm": bd[2], "bottom_line_move_at_s_over_D": (bd[0]-zc)/OD}
            q["shape"] = shp; U.Delete()
        except Exception: q["shape_error"] = traceback.format_exc()[-600:]
        save()
        q["ok"] = q["ends_ok"] and q["final_over_peak"] <= 0.9 and q["force_balance_pct"] <= 0.5 and max(q.get("stabilisation_pct", [0])) < 1.0
    read_case(cfg["tag"], r, cfg["shorten_mm"]); r["case_ok"] = r["ok"]; r["ok"] = False; step("base case read")
    # further cases start again from the end of unloading; only loads or the removed patch may change
    r["cases"] = []; a_ok = True
    def choose():
        a.RestartType = RestartType.Manual; seen = []
        for p_ in range(0, int(a.NumberOfRestartPoints)+2):
            try: a.CurrentRestartPoint = p_
            except Exception: continue
            seen.append([p_, str(a.RestartAtLoadStep), str(a.RestartAtSubstep)])
            if str(a.RestartAtLoadStep) == "2": return True, seen
        return False, seen
    for cs in cfg.get("cases", []):
        q = {"id": cs["id"], "case": cs}; r["cases"].append(q); t1 = time.time()
        try:
            Hs = cs.get("shorten_mm", cfg["shorten_mm"]); q["points"] = [int(a.NumberOfRestartPoints)]
            if Hs != cfg["shorten_mm"]: RD[1].ZComponent.Output.SetDiscreteValue(5, mm(-Hs)); q["points"].append(int(a.NumberOfRestartPoints))
            found, q["restart_seen"] = choose(); save()
            if not found: raise Exception("no restart point at the end of step 2")
            ExtAPI.Application.Messages.Clear(); sol.Solve(True); q["solve_s"] = time.time()-t1; q["state"] = str(sol.ObjectState); q["messages"] = msgs()
            if q["state"] != "Solved": raise Exception("not solved")
            read_case(cs["id"], q, Hs)
        except Exception: q["ok"] = False; q["error"] = traceback.format_exc()
        a_ok = a_ok and q["ok"]; step("case " + cs["id"])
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
    r["ok"] = hit and r["max_disp_mm"] <= 1.15*travel and r["asymmetry_mm"] <= 0.01*dent and r["case_ok"] and a_ok; step("exported")
except Exception:
    r["error"] = traceback.format_exc(); r["messages"] = msgs(); save()







