# settings of production cases: python make_prod.py <mesh 24|48|72> <case id ...>; case table config/cases.csv
import csv,json,math,sys,os
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); P=f'{root}/workbench/production'; n=int(sys.argv[1])
B=json.load(open(f'{root}/workbench/baseline/BD10.json.cfg')); R={r['id']:r for r in csv.DictReader(open(f'{root}/config/cases.csv',encoding='utf-8-sig'))}
VAR={'steps':dict(fine_steps=200),'mu0':dict(mu=0.0),'mu3':dict(mu=0.3),'mirror':{},'press':dict(release_only=True,shorten_mm=0.05,fine_steps=5,max_retries=0)}   # numerical checks, written as <case id>-<name>
for i in sys.argv[2:]:
    full=i; i,_,var=i.partition('-'); r=dict(R[i]); dd=float(r['dd_over_D']); dc=float(r['dc_over_t']); c=dict(B); D=c['OD_mm']
    if dd==0: print(i,'has no dent: run with flat_mech'); continue
    c.update(steel='S355_DNV2013',check_MPa=366.1,tag=f'{i}_m{n}',n_around=n,mid_size_mm=D/(n/3),end_size_mm=D/(n/3)*2.264,indenter_size_mm=26.6*48/n if n!=24 else 40.0,target_mm=dd*D,support='rollers',contact_off=True,
             bow_mm=c['L_mm']/1000,fine_steps=100,max_retries=2,offset_sign=1)
    ref=f"{P}/D{round(100*dd):02d}_m{n}.json"
    if dc==0 and not var and os.path.exists(f"{P}/{i}-press_m{n}.json"): ref=f"{P}/{i}-press_m{n}.json"   # denting-only run on the same mesh sets the press travel
    if os.path.exists(ref) and var!='press':
        q=json.load(open(ref)); c.update(travel_mm=q['tries'][-1][0],z_free_mm=q['z_free_mm'][-1][1])
    else: c['travel_mm']=dd*D+2.3*dd*D*.35+60   # first guess only
    if dc>0:
        assert abs(dc-.5)<1e-9 or dc==.3; c.update(skin_frac=dc,patch=dict(s=float(r['s_over_D']),phi=float(r['phi_deg']),Lc=float(r['Lc_over_D']),width=float(r['width_deg'])))
    if var:
        c.update(VAR[var]); c['tag']=f'{full}_m{n}'
        if var=='mirror': c['patch']['s']*=-1
    for k in ('coarse_to_mm',): c.pop(k,None)
    json.dump(c,open(f"{P}/{c['tag']}_cfg.json",'w'),indent=1); print(c['tag'],'target',c['target_mm'],'travel',round(c['travel_mm'],2),'patch',c.get('patch'))
