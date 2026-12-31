# Numerical uncertainty of I_min for the most severe case, by the rule fixed in docs/deviations.md on 2026-12-29 19:49, before the 72-element runs with a dent were finished.
import json,math,os,sys
def solve_p(f1,f2,f3,h):   # f = F0 + C h^p through three meshes, coarse to fine; p by bisection
    q=(f1-f2)/(f2-f3); g=lambda p:(h[0]**p-h[1]**p)/(h[1]**p-h[2]**p)-q; a,b=.01,20
    if g(a)*g(b)>0: return None
    for _ in range(200):
        m=(a+b)/2
        if g(a)*g(m)<=0: b=m
        else: a=m
    return (a+b)/2
def rule(F,N=(24,48,72),ustep=.0049):
    h=[N[-1]/n for n in N]; d1,d2=F[1]-F[0],F[2]-F[1]; r={}
    if d1*d2>0 and abs(d2)<abs(d1):
        p0=solve_p(*F,h); p=min(2,max(1,p0 if p0 else (2 if abs(d2)<1e-3*abs(d1) else 1))); C=(F[1]-F[2])/(h[1]**p-h[2]**p); x=F[2]-C*h[2]**p
        r=dict(kind='one direction',p_observed=p0,p_used=p,extrapolated=x,U_mesh=1.25*abs(F[1]-x)/F[1])
    else: r=dict(kind='range of three',U_mesh=(max(F)-min(F))/F[1])
    r['U_total']=math.hypot(r['U_mesh'],ustep); r['u']=max(.02,r['U_total']); return r
if __name__=='__main__':
    if 'test' in sys.argv:
        F=[.7+.01*(72/n)**1.5 for n in(24,48,72)]; r=rule(F); assert abs(r['p_observed']-1.5)<1e-6 and abs(r['extrapolated']-.7)<1e-9; assert rule([1,1.02,1.01])['kind']=='range of three'; print('test passed',r); sys.exit()
    os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..'); P='workbench/production/'; J=lambda f:json.load(open(P+f+'.json')); T={}
    for m in(24,48,72):
        if m==48: c={k['id']:k for f in('REF_m48','REF2_m48') for k in J(f)['cases']}
        else: c={k['id']:k for k in J('MESH_m%d'%m)['cases']}
        both=J('D10_C50_S000_P000_m%d'%m); assert both['case_ok'],m
        P0=c['INTACT_m%d'%m]['peak_over_Py']; T[m]=dict(P0=P0,Rd=J('D10_m%d'%m)['peak_over_Py']/P0,Rc=c['D00_C50_S000_P000_m%d'%m]['peak_over_Py']/P0,Rdc=both['peak_over_Py']/P0)
        T[m]['Imin']=T[m]['Rdc']/min(T[m]['Rd'],T[m]['Rc']); T[m]['Iprod']=T[m]['Rdc']/T[m]['Rd']/T[m]['Rc']; print(m,{k:round(v,4) for k,v in T[m].items()})
    for q in('Imin','Iprod','Rd','Rdc'): r=rule([T[m][q] for m in(24,48,72)]); print(q,'<- defines u' if q=='Imin' else '(information)',r); T[q]=r
    json.dump({str(k):v for k,v in T.items()},open('results/processed/uncertainty.json','w'),indent=1)
