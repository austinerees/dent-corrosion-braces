# Pictures of a solved case, straight from Mechanical (mesh, supports, dent, plastic strain). Nothing in the project is saved.
import json, traceback
D = r"@OUTDIR@"; T = "@TAG@"; c = json.loads(open(D + "\\" + T + ".json").read()); cfg = c["cfg"]; F = r"@FIGS@"; r = {"ok": False, "made": []}
def save(): f = open(F + "\\" + T + "_images.json", "w"); f.write(json.dumps(r, indent=1)); f.close()
try:
    import Ansys.Mechanical.Graphics as MG
    from Ansys.Mechanical.DataModel.Enums import GraphicsImageExportFormat, GraphicsResolutionType, GraphicsBackgroundType
    G = ExtAPI.Graphics; model = ExtAPI.DataModel.Project.Model; st = model.Analyses[0]; sol = st.Solution; OD = cfg["OD_mm"]/1000.0; L = cfg["L_mm"]/1000.0; zc = cfg.get("dent_z_mm", 500.0*L*2/2)/1000.0 if "dent_z_mm" in cfg else L/2
    S = MG.GraphicsImageExportSettings(); S.Resolution = GraphicsResolutionType.EnhancedResolution; S.Background = GraphicsBackgroundType.White; S.CurrentGraphicsDisplay = False; S.Width = 2400; S.Height = 1400
    try: S.FontMagnification = 1.4
    except Exception: r["font"] = "not available"
    from Ansys.ACT.Math import Vector3D
    def cam(z, height, v=(1.0, 0.55, 0.75), y=0.0):
        C = G.Camera; C.FocalPoint = G.CreatePoint([0, y, z], "m") if hasattr(G, "CreatePoint") else Ansys.Mechanical.Graphics.Point([0, y, z], "m"); C.ViewVector = Vector3D(*v); C.UpVector = Vector3D(0, 1, 0); C.SceneHeight = Quantity(height, "m")
    def shot(name, obj, z, height, **k):
        try: obj.Activate(); cam(z, height, **k); fn = F + "\\" + T + "_" + name + ".png"; G.ExportImage(fn, GraphicsImageExportFormat.PNG, S); r["made"].append(name)
        except Exception: r.setdefault("failed", []).append([name, traceback.format_exc()[-500:]])
        save()
    try: G.ViewOptions.ShowShellThickness = True
    except Exception: r["thickness_view"] = traceback.format_exc()[-300:]
    shot("mesh_dent", model.Mesh, zc, 2.6*OD); shot("mesh_all", model.Mesh, L/2, 0.62*L, v=(1.0, 0.45, 0.35)); shot("supports", st, L/2, 0.62*L, v=(1.0, 0.45, 0.35))
    B = dict([(b.Name.split("\\")[-1], b) for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True)]); tf = [x.Id for k in ("END_A", "MID", "END_B") for x in B[k].GetGeoBody().Faces]
    q = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities); q.Ids = tf; B["INDENTER"].Visible = False
    tp = 4.0 + (c["peak_shortening_mm"]/cfg["shorten_mm"] - 0.001)/0.999; r["peak_time"] = tp
    try: G.ViewOptions.ResultPreference.DeformationScaling = MechanicalEnums.Graphics.DeformationScaling.True; G.ViewOptions.ResultPreference.ExtraModelDisplay = MechanicalEnums.Graphics.ExtraModelDisplay.NoWireframe
    except Exception:
        try:
            for a in ("DeformationScaling",): r["scaling_values"] = [str(v) for v in dir(MechanicalEnums.Graphics.DeformationScaling)]; G.ViewOptions.ResultPreference.DeformationScaling = getattr(MechanicalEnums.Graphics.DeformationScaling, "True")
        except Exception: r["scaling"] = traceback.format_exc()[-300:]
    R = []
    for n, t in (("dent_strain", 2.0), ("peak_strain", tp), ("end_strain", 5.0)):
        e = sol.AddEquivalentPlasticStrain(); e.Location = q; e.DisplayTime = Quantity(t, "sec"); e.Name = "Equivalent plastic strain"; R.append((n, e))
    sol.EvaluateAllResults()
    VT = (0.55, 0.85, 0.5); VO = G.ViewOptions
    try: shot("mesh_top", model.Mesh, zc, 2.2*OD, v=VT)
    except Exception: pass
    for n, e in R:
        try: VO.ShowLegend = True; r["legend_switch"] = "ok"
        except Exception: r["legend_switch"] = traceback.format_exc()[-300:]
        shot(n + "_legend", e, zc + 50.0*L, 2.2*OD, v=VT)
        try: VO.ShowLegend = False
        except Exception: pass
        shot(n, e, zc, 2.2*OD, v=VT); shot(n + "_all", e, L/2, 0.62*L, v=(1.0, 0.45, 0.35))
    try: VO.ShowLegend = True
    except Exception: pass
    r["ok"] = True
except Exception: r["error"] = traceback.format_exc()
save()
