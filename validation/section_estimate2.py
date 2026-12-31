# Column estimate for the six Cho tubes with the dented wall carrying either full yield or only its plate-bending share.
# Measured section data from thesis Table 2.4. Purpose: see whether the test loads themselves are plausible. No fitting.
import math,csv
S={'B1':(34.,0),'C2':0,'D2':0}
SF={'B1':23.2,'C2':44.0,'D2':34.5,'D3':32.0,'F2':19.0,'G1':16.7}
R={r['id'][4:]:r for r in csv.DictReader(open('validation/dented_models.csv')) if r['id'].startswith('CHO')}
def solve(D,t,L,E,fy,bow_pna,dd,sf,fp):
    # circle with a flat chord of width sf on top; flat wall strength fp*fy in compression, fy in tension
    r=D/2; a=math.asin(min(1,sf/2/r)); n=720; seg=[]
    for i in range(n):
        th=a+(2*math.pi-2*a)*(i+.5)/n; seg.append((r*math.cos(th),r*(2*math.pi-2*a)/n*t,1.0))
    seg.append((r-dd,sf*t,fp)); seg.sort(reverse=True)
    A=sum(s[1] for s in seg); Py=math.pi*D*t*fy; Pe=math.pi**2*E*math.pi*D**3*t/8/L**2
    ax=0-bow_pna+0.0  # load line lies above the tube centre by the tube bow
    best=0
    for k in range(1,n+2):
        N=M=0
        for j,(y,ar,q) in enumerate(seg):
            f=(q if j<k else -1.0)*fy*ar; N+=f; M+=f*y
        if N<=0 or N>=Pe: continue
        if N*bow_pna/(1-N/Pe)<=M: best=max(best,N)
    return best/Py
print('tube  test | dented wall at full yield | dented wall at plate-bending share')
for k in ('G1','F2','B1','D3','D2','C2'):
    q=R[k]; D,t,L,E,fy=[float(q[c]) for c in ('D_mid_mm','t_mm','L_mm','E_MPa','fy_MPa')]; dd=float(q['dent_mm']); b=float(q['bow_mm']); x=dd/t
    fp=math.sqrt(4/9*x*x*4/4+1)-2/3*x
    print(k,'%.3f'%float(q['Pu_over_Py_test']),'| %.3f | %.3f (share %.2f)'%(solve(D,t,L,E,fy,b,dd,SF[k],1),solve(D,t,L,E,fy,b,dd,SF[k],fp),fp))
