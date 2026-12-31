# TAP 143 tubes with both defects. python make_tap.py <01|08> <A|P|B>: A = dent only on 24 elements around, P = dent only on 48 (press travel), B = full run on 48. Rules: docs/deviations.md 2026-12-28.
import csv,json,os,sys
root=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); V=f'{root}/workbench/validation'; i,st=sys.argv[1:3]; k=6.894757; m=25.4
q={r['specimen']:r for r in csv.DictReader(open(f'{root}/validation/tap143_combined.csv',encoding='utf-8-sig'))}[i]
D=float(q['OD_in'])*m; t=float(q['t_effective_in'])*m; L=float(q['L_ft'])*304.8; n=24 if st=='A' else 48; e=D/(n/3)
c=dict(tag=f'TAP_{i}'+{'A':'_A','P':'_P','B':''}[st],OD_mm=D,t_mm=t,Ri_mm=D/2-t,Rref_mm=(D-t)/2,L_mm=L,bow_mm=L/1000,E_MPa=29500*k,fy_MPa=float(q['fy_static_ksi'])*k,steel='TEST_NEAR_FLAT',
  target_mm=float(q['dent_depth_in'])*m,dent_z_mm=float(q['dent_from_end_B_ft'])*304.8,ends='fixed',support='rollers',contact_off=True,zone_D=1.5 if i=='01' else 2.5,indenter_R_mm=D/4,
  indenter_size_mm=0.079*D if n==24 else D/19.1*1.0,mu=0.2,n_around=n,mid_size_mm=e,end_size_mm=1.5*e,align_tol=0.2,Pu_over_Py_test=float(q['Pmeas_over_Pyld_effective']),
  shorten_mm=L*(.006 if i=='01' else .005),fine_steps=100,max_retries=2,travel_mm=float(q['dent_depth_in'])*m*2.2+0.01*D)
if st!='B': c.update(release_only=True,shorten_mm=0.05,fine_steps=5,max_retries=0)
if st!='A':
    src=f'{V}/TAP_{i}_P.json' if st=='B' and os.path.exists(f'{V}/TAP_{i}_P.json') else f'{V}/TAP_{i}_A.json'
    a=json.load(open(src)); c.update(travel_mm=a['tries'][-1][0],z_free_mm=a['z_free_mm'][-1][1],rot_free_deg=a['rot_free_deg'][-1][1])
json.dump(c,open(f"{V}/{c['tag']}_cfg.json",'w'),indent=1); print(json.dumps({x:(round(y,3) if isinstance(y,float) else y) for x,y in c.items()}))
