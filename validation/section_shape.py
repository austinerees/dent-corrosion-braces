# Dented section of the model against Cho's measured outside dimensions (thesis Table 2.4)
import csv,math,sys,json
M={'B1':(50.86,51.60,47.80,23.2),'C2':(50.91,51.50,40.65,44.0),'D2':(50.98,53.00,44.85,34.5),'D3':(50.91,52.60,45.60,32.0),'F2':(50.90,51.45,48.90,19.0),'G1':(50.95,51.40,49.25,16.7)}
f,tag,t,off=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])  # off: reference surface to outer surface
R=list(csv.DictReader(open(f))); g=lambda r,k:float(r[k])*1e3; zc=max(g(r,'z') for r in R)/2
S=sorted((float(r['angle_deg']),g(r,'x')+g(r,'ux2'),g(r,'y')+g(r,'uy2'),g(r,'uz2')) for r in R if abs(g(r,'z')-zc)<.4)
W=max(s[1] for s in S)-min(s[1] for s in S)+2*off; top=max(s[2] for s in S); Hc=[s[2] for s in S if abs(s[0])<1][0]; bot=min(s[2] for s in S)
flat=[s for s in S if abs(s[2]-Hc)<.02*(Hc-bot)]; fw=max(s[1] for s in flat)-min(s[1] for s in flat)
Do,Dx,Dn,sf=M[tag]
print(tag,'outside width: model %.2f, measured %.2f | outside height at centre: model %.2f, measured %.2f | flat width: model about %.1f, measured %.1f'%(W,Dx,Hc-bot+2*off,Dn,fw,sf))
print('highest point is %.2f mm above dent centre'%(top-Hc))
for a,x,y,_ in S:
    if a>=-1: print('%5.0f deg  x %6.2f  height above bottom %6.2f'%(a,x,y-bot))
