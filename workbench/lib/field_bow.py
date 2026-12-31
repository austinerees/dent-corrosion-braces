# Colour pictures and nodal values of a solved bow-test case (no dent, two load steps), straight from Mechanical. The project holds the LAST case of its list only. The project is not saved.
import json, traceback
D = r"@OUTDIR@"; T = "@TAG@"; c = json.loads(open(D + "\\" + T + ".json").read()); cfg = c["cfg"]; F = r"@FIGS@"; r = {"ok": False, "made": []}
def save(): f = open(F + "\\" + T + "_images.json", "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardMKS   # text files in Pa and m
    import Ansys.Mechanical.Graphics as MG
    from Ansys.Mechanical.DataModel.Enums import GraphicsImageExportFormat, GraphicsResolutionType, GraphicsBackgroundType
    from Ansys.ACT.Math import Vector3D
    G = ExtAPI.Graphics; model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution; OD = cfg["OD_mm"]/1000.0; L = cfg["L_mm"]/1000.0; zc = L/2; VO = G.ViewOptions
    S = MG.GraphicsImageExportSettings(); S.Resolution = GraphicsResolutionType.EnhancedResolution; S.Background = GraphicsBackgroundType.White; S.CurrentGraphicsDisplay = False; S.Width = 2400; S.Height = 1400
    try: S.FontMagnification = 1.4
    except Exception: pass
    def cam(z, height, v): C = G.Camera; C.FocalPoint = Ansys.Mechanical.Graphics.Point([0, 0, z], "m"); C.ViewVector = Vector3D(*v); C.UpVector = Vector3D(0, 1, 0); C.SceneHeight = Quantity(height, "m")
    def bands(vals, unit):   # same colour limits in every case; the first and last band stay open to the true minimum and maximum
        try:
            g = MG.Tools.CurrentLegendSettings(); n = len(vals) + 1; g.NumberOfBands = n
            if "legend_api" not in r: r["legend_api"] = [x for x in dir(g) if not x.startswith("_")]
            if "legend_doc" not in r:
                try: r["legend_doc"] = [str(g.SetLowerBound.__doc__), str(g.SetUpperBound.__doc__)]
                except Exception: pass
            for i in range(n-1, 0, -1): g.SetLowerBound(i, Quantity(vals[i-1], unit))
            for i in range(0, n-1): g.SetUpperBound(i, Quantity(vals[i], unit))
            r["bounds"] = [[str(g.GetLowerBound(i)), str(g.GetUpperBound(i))] for i in range(n)]
            r["bands"] = "set"
        except Exception: r["bands"] = traceback.format_exc()[-400:]
    def shot(name, z, height, v):
        try: cam(z, height, v); G.ExportImage(F + "\\" + T + "_" + name + ".png", GraphicsImageExportFormat.PNG, S); r["made"].append(name)
        except Exception: r.setdefault("failed", []).append([name, traceback.format_exc()[-400:]])
        save()
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); NB = [k for k in B if k != "INDENTER"]; CS = c["cases"][-1]; r["case"] = CS["id"]
    def loc(names):
        q = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities); q.Ids = [x.Id for k in names if k in B for x in B[k].GetGeoBody().Faces]; return q
    every = loc(NB); ps = CS["peak_shortening_mm"]; h1 = cfg["coarse_to_mm"]; tp = ps/h1 if ps <= h1 else 1 + (ps-h1)/(cfg["shorten_mm"]-h1); r["peak_time"] = tp
    def look():   # allowed only while a result is selected: true shape, no mesh lines
        try: VO.ResultPreference.DeformationScaling = getattr(MechanicalEnums.Graphics.DeformationScaling, "True"); VO.ResultPreference.ExtraModelDisplay = MechanicalEnums.Graphics.ExtraModelDisplay.NoWireframe; r["scaling"] = str(VO.ResultPreference.DeformationScaling)
        except Exception: r["scaling"] = traceback.format_exc()[-300:]
    def font(v):
        try: S.FontMagnification = v
        except Exception: r["font"] = traceback.format_exc()[-200:]
    R = []
    for tn, t in (("peak", tp), ("end", 2.0)):
        for sn, q in (("all", every),):
            e = sol.AddEquivalentPlasticStrain(); e.Location = q; e.DisplayTime = Quantity(t, "sec"); e.Name = "Equivalent plastic strain"; R.append(("ep_" + tn + "_" + sn, e))
            a = sol.AddNormalStress(); a.NormalOrientation = NormalOrientationType.ZAxis; a.Location = q; a.DisplayTime = Quantity(t, "sec"); a.Name = "Axial stress"
            try: a.Position = getattr(ShellFaceType, "Middle")
            except Exception: r["shell_face"] = traceback.format_exc()[-200:]
            R.append(("sz_" + tn + "_" + sn, a))
    sol.EvaluateAllResults(); r["evaluated"] = True; save()
    for n, e in R:
        try: e.ExportToTextFile(F + "\\" + T + "_" + n + ".txt"); h = open(F + "\\" + T + "_" + n + ".txt").readline(); r.setdefault("text", []).append([n, h.strip().split("\t")[-1]])
        except Exception: r.setdefault("failed", []).append([n, traceback.format_exc()[-300:]])
        save()
    ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardNMM   # legends in MPa; the text files above stay in Pa
    try: VO.ShowShellThickness = True; r["thickness"] = "on"
    except Exception: r["thickness"] = traceback.format_exc()[-200:]
    for n, e in R:
        if n not in ("ep_end_all", "sz_peak_all"): continue
        e.Activate(); look()
        r["bands"] = "Ansys default, equal bands"   # custom band limits were drawn in the legend but not in the picture for models with a patch (see docs/deviations.md)
        font(1.4); shot(n + "_legend", zc + 50.0*L, 2.2*OD, (0.55, 0.85, 0.5)); font(0.5)
        shot(n + "_3d", zc + 0.7*OD, 3.8*OD, (0.75, 0.8, 0.45)); shot(n + "_2d", zc + 0.7*OD, 3.2*OD, (1.0, 0.0, 0.0)); shot(n + "_whole", zc, 0.62*L, (1.0, 0.0, 0.0)); shot(n + "_wide", zc + 1.7*OD, 4.6*OD, (0.75, 0.8, 0.45)); shot(n + "_under", zc + 1.7*OD, 4.6*OD, (0.75, -0.8, 0.45)); shot(n + "_brace", zc, 0.62*L, (1.0, 0.45, 0.35))
    r["ok"] = True
except Exception: r["error"] = traceback.format_exc()
try: ExtAPI.Application.ActiveUnitSystem = MechanicalUnitSystem.StandardMKS; r["units_restored"] = True   # leave the setting in metres
except Exception: r["units_restored"] = False
save()
