# CHO_D2: does carrying the denting history (hardening, locked-in stress) close the gap? Rule fixed in PROGRESS.md before the run.
import json,os
v='workbench/validation/'; T=0.4614
r=json.load(open(v+'CHO_D2_cont.json')); print('steps',r['steps']); print('tries',r.get('tries'),'error',str(r.get('error'))[-300:])
if 'peak_over_Py' in r:
    print('continuous: peak %.4f Py, ratio to test %.3f, end/peak %.3f, force balance %.3f%%, dent/target %.3f, peak plastic strain %s'%(r['peak_over_Py'],r['peak_over_Py']/T,r['final_over_peak'],r['force_balance_pct'],r.get('dent_over_target',-1),r['peak_plastic_strain']))
    f=v+'CHO_D2_comp.json'
    if os.path.exists(f):
        c=json.load(open(f))['cases'][0]; print('stress-free (same model): %.4f, ratio %.3f; history changes strength by %+.1f%%'%(c['peak_over_Py'],c['peak_over_Py']/T,100*(r['peak_over_Py']/c['peak_over_Py']-1)))
