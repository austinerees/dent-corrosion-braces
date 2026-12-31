# Hand check of the bending explanation: stress difference between the two sides from beam theory, P*e/W with the bow of the model, against the model stress.
import csv,json,math
P='workbench/production/';F='figures/ansys/'; Rm=247.65;t=12.7;L=10707.8279;W=math.pi*Rm**2*t;A=2*math.pi*Rm*t; k=math.sin(math.pi/4)/(math.pi/4)
def rd(f,u=1): 
    L_=open(f).read().splitlines(); s=u if '(Pa)' in L_[0] or '(m)' in L_[0] else 1; return {int(l.split('\t')[0]):s*float(l.split('\t')[-1]) for l in L_[1:]}
print('A %.0f mm2 W %.4g mm3 Py %.1f kN sector factor %.4f'%(A,W,A*355/1e3,k))
E,I=210000.0,math.pi*Rm**3*t; Pe=math.pi**2*E*I/L**2; print('thin-wall Pe %.0f kN, slenderness %.4f'%(Pe/1e3,math.sqrt(A*355/Pe)))
for c in('D10','D10_C50_S200_P180','D10_C50_S200_P000','D10_C50_S000_P000'):
    J=json.load(open(P+c+'_m48.json')); PP=J['peak_kN']*1e3; N={int(r['node']):(1e3*float(r['z']),1e3*float(r['y']),float(r['angle_deg'])) for r in csv.DictReader(open(P+c+'_m48_nodes.csv'))}
    u=rd(P+c+'_m48_uy_peak.txt'); 
    if max(abs(v) for v in u.values())<5: u={a:1e3*b for a,b in u.items()}
    sin=rd(F+c+'_m48_sz_peak_in.txt',1e-6); so=rd(F+c+'_m48_sz_peak_out.txt',1e-6)
    s={a:(sin[a]+so[a])/2 if a in sin and a in so else sin.get(a,so.get(a)) for a in set(sin)|set(so)}
    for zd in(-2,2,3.5,-3.5):
        ring=[(y+u[a]) for a,(z,y,g) in N.items() if a in u and abs((z-L/2)/508-zd)<.47]; e=-(sum(ring)/len(ring))
        top=[s[a] for a,(z,y,g) in N.items() if a in s and abs((z-L/2)/508-zd)<.47 and abs(g)<=43]; bot=[s[a] for a,(z,y,g) in N.items() if a in s and abs((z-L/2)/508-zd)<.47 and abs(abs(g)-180)<=43]
        if not top or not bot: continue
        a_=sum(top)/len(top); b_=sum(bot)/len(bot); d=2*k*PP*e/W
        print('%-20s z=%+.1fD e=%.1f mm  P/A %.0f | model top %.0f bottom %.0f diff %.0f | beam diff %.0f ratio %.3f | beam top %.0f bottom %.0f'%(c,zd,e,-PP/A,a_,b_,b_-a_,d,(b_-a_)/d,-PP/A-d/2,-PP/A+d/2))
