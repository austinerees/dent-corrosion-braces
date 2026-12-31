# As check_bands.py, for cases with two separate hollows: picture and nodal values are split into groups in the same way (gap > 0.3D),
# and the nodal limit is the first band limit printed in the Ansys legend (argument 2). Usage: check_bands_groups.py CASE LIMIT
import csv,sys
from PIL import Image
F='figures/ansys/';P='workbench/production/'; t=sys.argv[1]+'_m48'; lim=float(sys.argv[2])
def grp(v,gap):
    v=sorted(v); G=[[v[0]]]
    for x in v[1:]: (G.append([x]) if x-G[-1][-1]>gap else G[-1].append(x))
    return [(g[0],g[-1]) for g in G]
N={int(r['node']):((float(r['z'])*1e3-10707.8279/2)/508,float(r['angle_deg'])) for r in csv.DictReader(open(P+t+'_nodes.csv'))}
e={int(l.split('\t')[0]):float(l.split('\t')[-1]) for l in open(F+t+'_ep_end_out.txt').read().splitlines()[1:]}
for s in(1,-1): print('nodal side %+d:'%s,['%.2f to %.2f (%.2fD)'%(a,b,b-a) for a,b in grp([N[k][0] for k,v in e.items() if k in N and v>lim and s*N[k][1]>8 and abs(N[k][1])<172],.3)])
im=Image.open(F+t+'_ep_end_all_2d.png').convert('RGB'); W,H=im.size; px=H/3.2; X=[]
for x in range(0,W,2):
    if any(g>70 and min(r,g,b)<25 and abs(r-g)>40 for r,g,b in(im.getpixel((x,y)) for y in range(420,H,3))): X.append(x/px)
print('picture:',['%.2f to %.2f (%.2fD)'%(a,b,b-a) for a,b in grp(X,.3)],'image width %.2fD'%(W/px))
