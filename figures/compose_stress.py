# Axial stress at the peak load, 3D pictures of four cases on one colour scale (unretouched Ansys pictures, header cropped)
import os
from PIL import Image,ImageDraw,ImageFont,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); Q='sz_peak_all'; F=ImageFont.truetype('C:/Windows/Fonts/times.ttf',62); W=1450
C=[('D10','dent only'),('D10_C50_S000_P000','s = 0, dented side'),('D10_C50_S200_P000','s = 2D, dented side'),('D10_C50_S200_P180','s = 2D, opposite side')]; C=[c for c in C if os.path.exists(f'{H}/ansys/{c[0]}_m48_{Q}_3d.png')]
def trim(i,m=8):
    b=ImageChops.difference(i,Image.new('RGB',i.size,'white')).getbbox(); return i.crop((max(0,b[0]-m),max(0,b[1]-m),min(i.width,b[2]+m),min(i.height,b[3]+m)))
P=[]
for t,l in C:
    i=Image.open(f'{H}/ansys/{t}_m48_{Q}_3d.png').convert('RGB'); ImageDraw.Draw(i).rectangle((0,0,420,395),fill='white'); i=trim(i.crop((0,0,2340,1400))); P.append((l,i.resize((W-50,round(i.height*(W-50)/i.width)),Image.LANCZOS)))
L=trim(Image.open(f'{H}/ansys/{C[0][0]}_m48_{Q}_legend.png').convert('RGB').crop((0,540,760,1400))); h=max(p.height for _,p in P)+90; n=(len(P)+1)//2
o=Image.new('RGB',(2*W+L.width+40,n*h),'white'); d=ImageDraw.Draw(o)
for k,(l,p) in enumerate(P): x,y=(k%2)*W+25,(k//2)*h; d.text((x,y+5),f'({chr(97+k)}) {l}',font=F,fill='black'); o.paste(p,(x,y+75))
d.text((2*W+20,(o.height-L.height)//2-90),'MPa',font=F,fill='black'); o.paste(L,(2*W+20,(o.height-L.height)//2)); o.save(H+'/fig_stress.png',dpi=(450,450)); print(o.size,len(P))
