# Axial stress at the peak load over the corroded area and over other areas of the same size; largest plastic strain and its place. Units read from the file header.
import csv,json,math,os
F='figures/ansys/';P='workbench/production/'
def rd(t,q):
    A={}
    for w in('in','out'):
        g=F+f'{t}_{q}_{w}.txt'
        if not os.path.exists(g): continue
        L=open(g).read().splitlines(); u=1 if '(MPa)' in L[0] else 1e-6 if '(Pa)' in L[0] else 1 if q[:2]=='ep' else None; assert u,L[0]
        for l in L[1:]:
            c=l.split('\t'); A.setdefault(int(c[0]),[]).append(u*float(c[-1]))
    return {k:(max(v) if q[:2]=='ep' else sum(v)/len(v)) for k,v in A.items()}
for i in('D10','D10_C50_S000_P000','D10_C50_S200_P000','D10_C50_S200_P180','D10_C50_S400_P000'):
    t=i+'_m48'
    if not os.path.exists(F+t+'_images.json') or not json.load(open(F+t+'_images.json'))['ok']: print(i,'not exported'); continue
    J=json.load(open(P+t+'.json')); N={int(r['node']):((float(r['z'])*1e3-10707.8279/2)/508,float(r['angle_deg'])) for r in csv.DictReader(open(P+t+'_nodes.csv'))}
    s=rd(t,'sz_peak'); e=rd(t,'ep_end'); m=max((v,k) for k,v in e.items() if k in N)
    def box(z,a):
        v=[s[k] for k,(x,b) in N.items() if k in s and abs(x-z)<.47 and abs((b-a+180)%360-180)<43]; return '%.0f (%.0f to %.0f, n=%d)'%(sum(v)/len(v),min(v),max(v),len(v))
    print(i,'max ep %.4f at z=%.2fD angle %.0f | stored %s'%(m[0],*N[m[1]],J.get('max_eqv_plastic_strain','-')))
    print('   sz: centre top',box(0,0),'| centre bottom',box(0,180),'| 2D top',box(2,0),'| 2D bottom',box(2,180),'| min %.0f max %.0f'%(min(s.values()),max(s.values())))
