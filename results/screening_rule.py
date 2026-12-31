# Tests the screening rule fixed in docs/deviations.md. Reads results/processed/interaction_m48.csv; fits one number only.
import csv,math,json
R=[{k:(float(v) if k in('dd_D','s_D','phi','g_D','R_d','R_c','R_dc','I_prod') else v) for k,v in r.items()} for r in csv.DictReader(open('results/processed/interaction_m48.csv'))]
ov=lambda r:r['phi']==0 and r['g_D']<0
def fit(S): v=[r['I_prod'] for r in S if ov(r)]; return math.floor(min(min(v),1)*20+1e-9)/20 if v else None
def pred(r,k): return (k if ov(r) else 1)*r['R_d']*r['R_c'] if r['phi']==0 else min(r['R_d'],r['R_c'])
over=lambda r,k:pred(r,k)/r['R_dc']-1
k=fit(R); E=[(over(r,k),r['id']) for r in R]; m=sum(-e for e,_ in E)/len(E)
print(f'{len(R)} of 20 cases, k = {k}'); print('largest overestimate %+.1f%% (%s), largest underestimate %+.1f%% (%s), mean underestimate %.1f%%'%(100*max(E)[0],max(E)[1],100*min(E)[0],min(E)[1],100*m)); print('limit 1',max(E)[0]<=.02,'| limit 2',m<=.15)
ok=True
for key in('dd_D','s_D'):
    for v in sorted({r[key] for r in R}):
        kk=fit([r for r in R if r[key]!=v]); t=[r for r in R if r[key]==v]; w=max((over(r,kk),r['id']) for r in t); ok&=w[0]<=.02; print(f'  without {key}={v:g}: k={kk}, worst left-out case {100*w[0]:+.1f}% {w[1]}')
print('limit 3 (hold-out)',ok)
for n,f in(('worst single defect',lambda r:min(r['R_d'],r['R_c'])),('multiply both',lambda r:r['R_d']*r['R_c'])): e=[f(r)/r['R_dc']-1 for r in R]; print(f'{n}: worst over {100*max(e):+.1f}%, mean {100*sum(e)/len(e):+.1f}%')
