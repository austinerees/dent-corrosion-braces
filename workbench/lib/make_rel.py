# settings for the two runs of one dented tube: A = dent and release on 24 elements around, B = production mesh with the bow corrected
import json,sys,os
v,t,stage=sys.argv[1:4]; c=json.load(open(f'{v}/{t}_cont.json.cfg'))   # targets as measured, 2 percent
want=c['bow_mm']; load=lambda p: json.load(open(p)) if os.path.exists(p) else {}
D0={'CHO_B1':.72,'CHO_C2':.31,'CHO_D2':.14,'CHO_D3':.64,'CHO_F2':.71,'CHO_G1':.17}.get(t,0.0)   # bow before impact, thesis Table 2.1
c.update(support='rollers',contact_off=True,bow_wanted_mm=want,bow_before_mm=D0,bow_mm=D0)
if stage=='A':
    c.update(tag=f'{t}_rolA',n_around=24,mid_size_mm=2*c['mid_size_mm'],end_size_mm=2*c['end_size_mm'],indenter_size_mm=1.5*c['indenter_size_mm'],release_only=True,shorten_mm=0.05,fine_steps=5,
             travel_mm=c['target_mm']+want+6.6*(c['L_mm']/1000)**2*(c['fy_MPa']/504)*(50.98/c['OD_mm']),max_retries=0)
else:
    src=load(f'{v}/{t}_rolA.json') if stage=='B' else load(f'{v}/{t}_rol.json'); used=src['cfg']['bow_mm']
    c.update(tag=f'{t}_rol',bow_mm=used+want-src['total_bow_mm']
            ,shorten_mm=c['shorten_mm']*(1 if t=='CHO_C2' else .65),fine_steps=150 if t=='CHO_C2' else 100,max_retries=2,z_free_mm=src['z_free_mm'][-1][1],travel_mm=src['tries'][-1][0])
if t=='SMI79_C3' and stage!='A': c['travel_mm']=5.483   # press travel interpolated from the two measured presses of 28 Dec (dents 2.270 and 1.430 mm, target 1.7)
json.dump(c,open(f"{v}/{c['tag']}_cfg.json",'w'),indent=1); print(c['tag'],'bow',round(c['bow_mm'],4),'wanted total',round(want,4),'travel',round(c['travel_mm'],3))
