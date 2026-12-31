# Applies the end-position rule of 29 Dec 2026 (0.01 mm or 0.1% of the shortening, whichever is larger) to stored runs made with the old fixed 0.01 mm rule. Only the verdict changes.
import json,sys,os
P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'production')
for t in sys.argv[1:]:
    f=f'{P}/{t}.json'; r=json.load(open(f)); e=r['end_check_mm']; old=max(max(abs(v[1]),abs(v[2]-v[3])) for v in e); new=max(max(abs(v[1]),abs(v[2]-v[3]))/max(.01,.001*abs(v[3])) for v in e)
    ends=new<1; case=ends and r['final_over_peak']<=.9 and r['force_balance_pct']<=.5 and max(r.get('stabilisation_pct',[0]))<1; act=r['active']==[['Remote Displacement 2',True,True,True,True,True],['Remote Displacement 4',False,False,True,True,True]]
    ok=abs(r['dent_over_target']-1)<=.02 and r['max_disp_mm']<=1.15*r['travel_mm'] and r['asymmetry_mm']<=.01*r['permanent_dent_mm'] and case and act
    print(t,'largest end error mm',round(old,4),'share of new limit',round(new,2),'ok',r['ok'],'->',ok); r.setdefault('ok_old_end_rule',r['ok']); r.update(ends_ok=ends,case_ok=case,ok=ok); json.dump(r,open(f,'w'),indent=1)
