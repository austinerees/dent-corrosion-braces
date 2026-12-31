# Arranges unretouched Ansys Mechanical pictures into one figure: crops the header text and margins, adds only the letters (a) to (d). Usage: python compose_mesh_figure.py <case tag>
import sys,os
from PIL import Image,ImageDraw,ImageFont,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); T=sys.argv[1]; F=ImageFont.truetype('C:/Windows/Fonts/times.ttf',56)
def op(n,box=None):
    i=Image.open(f'{H}/ansys/{T}_{n}.png').convert('RGB'); return i.crop(box) if box else i
def trim(i,m=10):
    b=ImageChops.difference(i,Image.new('RGB',i.size,'white')).getbbox(); return i.crop((max(0,b[0]-m),max(0,b[1]-m),min(i.width,b[2]+m),min(i.height,b[3]+m)))
def fit(i,w): return i.resize((w,round(i.height*w/i.width)),Image.LANCZOS)
W=1500; a=fit(trim(op('mesh_all',(0,180,2400,1400))),W-60); b=op('supports'); d=ImageDraw.Draw(b); d.rectangle((0,0,900,345),fill='white'); b=fit(trim(b.crop((0,220,2400,1400))),W-60)
c=op('mesh_dent'); ImageDraw.Draw(c).rectangle((0,0,900,200),fill='white'); c=fit(c.crop((300,160,2400,1400)),W-60); L=trim(op('dent_strain_legend',(0,480,700,1400))); e=op('dent_strain',(560,330,2400,1400)); hh=c.height; L=L.resize((round(L.width*hh*.8/L.height),round(hh*.8)),Image.LANCZOS); e=fit(e,W-60-L.width-20)
h1=max(a.height,b.height)+80; h2=max(c.height,e.height)+80; O=Image.new('RGB',(2*W,h1+h2),'white'); D=ImageDraw.Draw(O)
for im,x,y,t in ((a,40,80,'(a)'),(b,W+40,80,'(b)'),(c,40,h1+80,'(c)')): O.paste(im,(x,y)); D.text((x,y-72),t,font=F,fill='black')
O.paste(L,(W+40,h1+80)); O.paste(e,(W+60+L.width,h1+80)); D.text((W+40,h1+8),'(d)',font=F,fill='black'); O.save(f'{H}/fig_mesh.png',dpi=(400,400)); print(O.size)
