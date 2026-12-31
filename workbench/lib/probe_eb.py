import json, math, traceback
F = r"@FIGS@"; T = "@TAG@"; D = r"@OUTDIR@"; r = {"log": []}
def save(): f = open(F + "\\" + T + "_images.json", "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; eb = [c for c in st.Children if c.Name == "Element Birth and Death"][0]
    def g(f):
        try: return str(f())
        except Exception, e: return "n/a " + str(e)[:80]
    def look(tag, o):
        r["log"].append([tag, g(lambda: o.ObjectState), "status " + g(lambda: o.Status), [g(lambda: o.GetActivateAtLoadStep(k)) for k in (1, 2, 3, 4, 5)], [[p.Caption, g(lambda: p.StringValue)] for p in o.VisibleProperties]]); save()
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); r["bodies"] = list(B.keys())
    md = ExtAPI.DataModel.MeshDataByName(list(ExtAPI.DataModel.MeshDataNames)[0]); reg = md.MeshRegionById([b for k, b in B.items() if "SKIN" in k][0].GetGeoBody().Id); ids = []
    for e in reg.ElementIds:
        nn = list(md.ElementById(e).NodeIds)[:4]; P = [md.NodeById(n) for n in nn]; z = sum([p.Z for p in P])/4; x = sum([p.X for p in P])/4; y = sum([p.Y for p in P])/4 + 0.0107078
        if abs(z - 5.35391) < 0.254 and abs(math.degrees(math.atan2(x, y))) < 45: ids.append(e)
    r["n_elements"] = len(ids); skin = [b for k, b in B.items() if "SKIN" in k][0]
    q0 = model.AddNamedSelection(); q0.Name = "SKIN_BODY"; s = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities); s.Ids = [skin.GetGeoBody().Id]; q0.Location = s; r["body_ns"] = str(q0.ObjectState)
    ns = model.AddNamedSelection(); ns.Name = "PATCH"; ns.ScopingMethod = GeometryDefineByType.Worksheet
    def crit(action, **k):
        c = Ansys.ACT.Automation.Mechanical.NamedSelectionCriterion(); c.Active = True; c.Action = action
        for n_, v in k.items(): setattr(c, n_, v)
        ns.GenerationCriteria.Add(c)
    crit(SelectionActionType.Add, EntityType=SelectionType.GeoBody, Criterion=SelectionCriterionType.NamedSelection, Operator=SelectionOperatorType.Equal, Value=q0)
    crit(SelectionActionType.Convert, EntityType=SelectionType.MeshElement)
    crit(SelectionActionType.Filter, EntityType=SelectionType.MeshElement, Criterion=SelectionCriterionType.LocationZ, Operator=SelectionOperatorType.RangeInclude, LowerBound=Quantity(5.35391-0.254, "m"), UpperBound=Quantity(5.35391+0.254, "m"))
    crit(SelectionActionType.Filter, EntityType=SelectionType.MeshElement, Criterion=SelectionCriterionType.LocationY, Operator=SelectionOperatorType.GreaterThan, Value=Quantity(0.24765*0.70711-0.0107078, "m"))
    ns.Generate(); got = list(ns.Location.Ids); r["ns"] = [str(ns.ObjectState), len(got), "same elements", set(got) == set(ids)]; save()
    def attempt(tag, fn):
        try: o = fn(); look(tag, o); return o
        except Exception: r["log"].append([tag, traceback.format_exc()[-300:]]); save()
    def a2(): o = st.AddElementBirthAndDeath(); o.Location = ns; return o
    n = attempt("named selection of elements", a2)
    def a3(): n.SetActivateAtLoadStep(4, False); n.SetActivateAtLoadStep(5, False); return n
    if n: attempt("dead in 4 and 5", a3)
    r["messages"] = [str(m.DisplayString)[:300] for m in ExtAPI.Application.Messages][-8:]
except Exception: r["error"] = traceback.format_exc()
save()
