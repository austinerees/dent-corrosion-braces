def set_steel(system, c):
    # one place for every steel curve used in the study
    mat = system.GetContainer(ComponentName="Engineering Data").GetMaterial(Name="Structural Steel")
    mat.GetProperty(Name="Elasticity").SetData(Variables=["Young's Modulus"], Values=[["%.8g [MPa]" % c["E_MPa"]]])
    if c["steel"] == "S355_C208":
        s0, sy, s2, e1, e2, K, n = 320.0, 357.0, 363.3, 0.004, 0.015, 740.0, 0.166
        off = (s2/K)**(1.0/n) - e2; eps = [0.0, e1, e2, 0.02, 0.03, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30, 0.50, 0.80]
        sig = [s0, sy, s2] + [K*(e + off)**n for e in eps[3:]]
    elif c["steel"] == "S355_DNV2013": eps, sig = [0.0, 0.004, 0.0197, 0.1391], [320.0, 357.0, 366.1, 541.6]   # DNV-RP-C208 June 2013, Table 4-7, t <= 16 mm, read from the standard
    elif c["steel"] == "TEST_NEAR_FLAT":
        # test yield stress, then a tangent of E/1000 (curve not published)
        eps = [0.0, 0.05, 0.2, 0.8]; sig = [c["fy_MPa"] + c["E_MPa"]/1000.0*e for e in eps]
    elif c["steel"] == "TEST_POINTS": eps, sig = c["curve"]
    else: raise Exception("unknown steel " + c["steel"])
    try: mat.GetProperty(Name="Isotropic Hardening").Delete()
    except Exception: pass
    iso = mat.CreateProperty(Name="Isotropic Hardening", Definition="Multilinear")
    iso.SetData(SheetName="Isotropic Hardening", SheetQualifiers={"Definition Method": "Multilinear"}, Variables=["Temperature", "Plastic Strain", "Stress"],
        Values=[[0]*len(eps), [Quantity(e, "m m^-1") for e in eps], [Quantity(v, "MPa") for v in sig]])
    return " ".join(["%g:%.1f" % q for q in zip(eps, sig)])
