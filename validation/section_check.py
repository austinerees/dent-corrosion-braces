# Independent estimate for a dented tube: plastic strength of the ACTUAL deformed midspan section from the model's dent run,
# with second-order bending. No finite elements in the compression step. Assumes full plasticity and no further denting, so it is an upper estimate.
import csv,math,sys,json
tag=sys.argv[1]; d='workbench/validation/'; c=json.load(open(d+tag+'_cfg.json')); R=list(csv.DictReader(open(d+tag+'_nodes.csv')))
L,t,fy,E=c['L_mm'],c['t_mm'],c['fy_MPa'],c['E_MPa']; zc=L/2; g=lambda r,k:float(r[k])*1e3
sec=sorted(((float(r['angle_deg']),g(r,'x')+g(r,'ux2'),g(r,'y')+g(r,'uy2')) for r in R if abs(g(r,'z')-zc)<.3*c['mid_size_mm']))
n=len(sec); seg=[]
for i in range(n):
    (a,x0,y0),(b,x1,y1)=sec[i],sec[(i+1)%n]; l=math.hypot(x1-x0,y1-y0)
    nx,ny=(y1-y0)/l,-(x1-x0)/l; ym=(y0+y1)/2; s=1 if (nx*(x0+x1)/2+ny*(ym+c['bow_mm']))>0 else -1; seg.append((ym+s*ny*(0 if 'Rref_mm' in c else t/2),l*(c['OD_mm']-t)/(2*c.get('Rref_mm',c['Ri_mm']))*t))
A=sum(a for _,a in seg); yb=sum(y*a for y,a in seg)/A; I=sum((y-yb)**2*a for y,a in seg)
D=c['OD_mm']-t; A0=math.pi*D*t; I0=math.pi*D**3*t/8; Pe=math.pi**2*E*I0/L**2; e=-yb
pts=[]; S=sorted(seg)
for k in range(1001):  # neutral axis sweep: top part (dent side) in compression
    q=A*k/1000; acc=0; N=M=0
    for y,a in reversed(S):
        m=max(0,min(a,q-acc)); acc+=a; f=fy*(2*m-a); N+=f; M+=f*(y-yb)
    pts.append((N/1e3,M/1e3))
Pc=max((N for N,M in pts if N>0 and N<Pe/1e3 and N*(e/(1-N*1e3/Pe))<=M),default=0); Py=A0*fy/1e3
print(tag,'D2 section area/undented %.3f, I/undented %.3f, centroid offset %.2f mm (bow %.2f)'%(A/A0,I/I0,e,c['bow_mm'])); print('estimate %.3f of yield load'%(Pc/Py))
