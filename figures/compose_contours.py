# Arranges unretouched Ansys Mechanical pictures into one figure: left 3D, right flat side view, one shared legend. Only crops the header and adds panel letters. Usage: python compose_contours.py [quantity] [output]
import sys,os
from PIL import Image,ImageDraw,ImageFont,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); Q=sys.argv[1] if len(sys.argv)>1 else 'ep_end_all'; O=sys.argv[2] if len(sys.argv)>2 else 'fig_contours.png'
C=[('D10','dent only'),('D10_C50_S000_P000','s = 0, dented side'),('D10_C50_S200_P000','s = 2D, dented side'),('D10_C50_S200_P180','s = 2D, opposite side')]
C=[c for c in C if os.path.exists(f'{H}/ansys/{c[0]}_m48_{Q}_3d.png')]; F=ImageFont.truetype('C:/Windows/Fonts/times.ttf',58)
def op(t,n):
    i=Image.open(f'{H}/ansys/{t}_m48_{Q}_{n}.png').convert('RGB'); d=ImageDraw.Draw(i); d.rectangle((0,0,420,395),fill='white'); return i
def trim(i,m=8):
    b=ImageChops.difference(i,Image.new('RGB',i.size,'white')).getbbox(); return i.crop((max(0,b[0]-m),max(0,b[1]-m),min(i.width,b[2]+m),min(i.height,b[3]+m)))
W=1500; rows=[]
for t,lab in C:
    p=[]
    for n in('3d','2d'):
        i=trim(op(t,n)); i=i.resize((W-60,round(i.height*(W-60)/i.width)),Image.LANCZOS); p.append(i)
    rows.append((lab,p))
L=trim(Image.open(f'{H}/ansys/{C[0][0]}_m48_{Q}_legend.png').convert('RGB').crop((0,470,760,1400))); L=L.resize((round(L.width*.8),round(L.height*.8)),Image.LANCZOS)
hs=[max(x.height for x in p)+90 for _,p in rows]; im=Image.new('RGB',(2*W+L.width+40,sum(hs)),'white'); d=ImageDraw.Draw(im); y=0; k=0
for (lab,p),h in zip(rows,hs):
    for j,x in enumerate(p): d.text((j*W+30,y+8),f'({chr(97+k)}) {lab}',font=F,fill='black'); im.paste(x,(j*W+30,y+80)); k+=1
    y+=h
im.paste(L,(2*W+20,(im.height-L.height)//2)); im.save(f'{H}/{O}',dpi=(450,450)); print(O,im.size,[c[0] for c in C])
