# Figure of plastic strain: six 3D views, 2 columns, each with its own Ansys legend. Same cropping as compose_pairs.py.
import os
H=os.path.dirname(os.path.abspath(__file__)); exec(open(H+'/compose_pairs.py',encoding='utf-8').read().replace('strain(); stress()',''))
Q=[('D10','0.10D dent only'),('D10_C50_S000_P000','0.10D, s = 0, dented side'),('D10_C50_S200_P000','0.10D, s = 2D, dented side'),('D10_C50_S200_P180','0.10D, s = 2D, opposite side'),('D05_C50_S100_P000','0.05D, s = 1D, dented side'),('D05_C50_S000_P180','0.05D, s = 0, opposite side')]
W=1230; P=[(l,pic(t,'ep_end_all','3d',W),leg(t,'ep_end_all',430)) for t,l in Q]; lw=max(p[2].width for p in P); w=W+lw+50; h=max(p[1].height for p in P)+80
o=Image.new('RGB',(2*w,3*h),'white'); d=ImageDraw.Draw(o)
for k,(l,a,g) in enumerate(P): x,y=(k%2)*w,(k//2)*h; d.text((x,y+2),f'({chr(97+k)}) {l}',font=F,fill='black'); o.paste(a,(x,y+70)); o.paste(g,(x+W+15,y+(h-430)//2))
o.save(H+'/fig_strain6.png',dpi=(450,450)); print('strain6',o.size)
