# Where is the real pivot of Cho's test rig? Uses ONLY the five undamaged tubes (Tables 4.1 and 4.3).
# First-yield (Perry) load of a pinned column with the measured bow; pivot a distance d inside each tube end.
import math
T={'A1':(1400,49.69,1.20,505,.0005,66.6),'A2':(1000,49.71,1.20,505,.0002,83.8),'B2':(902,49.74,1.20,506,.0001,77.5),'E1':(1400,48.87,2.05,484,.0004,97.7),'E2':(1000,48.88,2.04,484,.0003,113.8)}
E=2.12e5
def perry(L,D,t,fy,b,d):
    A=math.pi*D*t; I=math.pi*D*t*(D*D+t*t)/8; W=2*I/(D+t); Le=L-2*d; e=b*L*(1-math.sin(math.pi*d/L)); Pe=math.pi**2*E*I/Le**2; Py=A*fy
    B=Py+Pe*(1+e*A/W); return (B-math.sqrt(B*B-4*Pe*Py))/2e3, Pe/1e3, Py/1e3
print('tube  test  Euler(d=0)  yield | FE-free model/test at d = 0, 20, 40, 60, 70 mm')
for k,(L,D,t,fy,b,P) in T.items(): print(k,P,'%.1f %.1f |'%perry(L,D,t,fy,b,0)[1:],*['%.3f'%(perry(L,D,t,fy,b,d)[0]/P) for d in (0,20,40,60,70)])
best={k:next((d for d in range(0,301) if perry(*v[:5],d)[0]>=v[5]),None) for k,v in T.items()}; print('d needed for each tube alone (mm):',best)
for d in range(0,101,10):
    r=[perry(*v[:5],d)[0]/v[5] for v in T.values()]; m=sum(r)/5; print(d,'mean %.3f'%m,'rms error %.3f'%math.sqrt(sum((x-1)**2 for x in r)/5))
