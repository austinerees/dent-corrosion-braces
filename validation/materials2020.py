# Yield load of the Materials 2020 tubes by the rule fixed in docs/PROGRESS.md before the runs:
# initial elastic line meets the straight line through the curve at 0.5 and 1.0 percent shortening; peak load if the peak comes before 1.0 percent.
import csv,os,statistics as st
V='workbench/validation/'
def at(c,x):
    for (a,p),(b,q) in zip(c,c[1:]):
        if a<=x<=b: return p+(q-p)*(x-a)/(b-a)
q=[]
for t in csv.DictReader(open('validation/materials2020.csv')):
    f=V+'MAT_'+t['specimen']+'_curve.csv'
    if not os.path.exists(f): print(t['specimen'],'not run'); continue
    L=float(t['L_mm']); c=sorted((float(r['shortening_mm']),abs(float(r['Rz_fixed_N']))/1e3) for r in csv.DictReader(open(f)))
    e=[r for r in c if 0<r[0]<=.0005*L+1e-9][-1]; k=e[1]/e[0]; pk=max(c,key=lambda r:r[1])
    if pk[0]<.01*L: y=pk[1]; how='peak before 1.0%'
    else:
        a,b=at(c,.005*L),at(c,.01*L); m=(b-a)/(.005*L); i=a-m*.005*L; x=i/(k-m); y=k*x; how='tangent rule'
    P=float(t['Pyield_test_kN']); r=y/P; print('%-13s %-10s FE yield %.1f test %.0f ratio %.3f (%s) peak %.1f at %.2f%% points %d'%(t['specimen'],t['use'],y,P,r,how,pk[1],100*pk[0]/L,len(c)))
    if t['use']=='validation': q.append(r)
if len(q)>1: m=st.mean(q); v=st.stdev(q)/m; print('patched tubes n=%d mean %.3f COV %.3f -> %s'%(len(q),m,v,'INCOMPLETE' if len(q)<4 else 'WITHIN LIMITS' if .9<=m<=1.1 and v<=.1 else 'OUTSIDE LIMITS'))
