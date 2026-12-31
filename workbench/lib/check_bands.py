# Do the colours in the Ansys side view agree with the nodal values? Compares the length along the brace over which plastic strain exceeds a limit
# (nodal values of the outer layer) with the coloured length in the picture, for the band limits that were asked for and for equal bands.
import csv
from PIL import Image
F='figures/ansys/';P='workbench/production/'
def rd(g): return {int(l.split('\t')[0]):float(l.split('\t')[-1]) for l in open(g).read().splitlines()[1:]}
for i in[c for c in __import__('sys').argv[1:]]:
    t=i+'_m48'; N={int(r['node']):((float(r['z'])*1e3-10707.8279/2)/508,float(r['angle_deg'])) for r in csv.DictReader(open(P+t+'_nodes.csv'))}
    e=rd(F+t+'_ep_end_out.txt'); lo,hi=(1.45,2.7) if i.endswith('S200_P000') else (-1.6,1.6); m=max(e.values())
    # near side in the picture: view direction +x or -x, so take both halves
    def span(lim,s):
        z=[N[k][0] for k,v in e.items() if k in N and v>lim and lo<=N[k][0]<=hi and s*N[k][1]>8 and abs(N[k][1])<172]; return (max(z)-min(z)) if z else 0
    im=Image.open(F+t+'_ep_end_all_2d.png').convert('RGB'); W,H=im.size; px=H/(3.2)   # scene height 3.2D
    cols=[]
    for x in range(0,W,2):
        for y in range(420,H,3):
            r,g,b=im.getpixel((x,y))
            if g>70 and min(r,g,b)<25 and abs(r-g)>40: cols.append(x); break
    xs=sorted(cols); 
    # split into groups separated by more than 0.5D and keep the widest
    G=[[xs[0]]]
    for x in xs[1:]:
        (G.append([x]) if x-G[-1][-1]>.3*px else G[-1].append(x))
    g=max(G,key=lambda q:q[-1]-q[0]); print(i,'max outer %.3f'%m,'| picture: coloured length %.2fD'%((g[-1]-g[0])/px),'| nodal > 0.002: %.2f / %.2fD'%(span(.002,1),span(.002,-1)),'| nodal > max/9 (equal bands): %.2f / %.2fD'%(span(m/9,1),span(m/9,-1)))
