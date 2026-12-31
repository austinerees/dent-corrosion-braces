# Final Ansys figures. Every picture keeps its own Ansys legend, because the bands follow the largest and smallest value of each case. Pictures are only cropped.
import os,sys
from PIL import Image,ImageDraw,ImageFont,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); F=ImageFont.truetype('C:/Windows/Fonts/times.ttf',56)
C=[('D10','dent only'),('D10_C50_S000_P000','s = 0, dented side'),('D10_C50_S200_P000','s = 2D, dented side'),('D10_C50_S200_P180','s = 2D, opposite side')]
def trim(i,m=8):
    b=ImageChops.difference(i,Image.new('RGB',i.size,'white')).getbbox(); return i.crop((max(0,b[0]-m),max(0,b[1]-m),min(i.width,b[2]+m),min(i.height,b[3]+m)))
def pic(t,q,n,w):
    i=Image.open(f'{H}/ansys/{t}_m48_{q}_{n}.png').convert('RGB'); ImageDraw.Draw(i).rectangle((0,0,420,430),fill='white'); i=trim(i.crop((0,230,2340,1230) if n=='3d' else (0,0,2340,1400))); return i.resize((w,round(i.height*w/i.width)),Image.LANCZOS)
def leg(t,q,h):
    i=trim(Image.open(f'{H}/ansys/{t}_m48_{q}_legend.png').convert('RGB').crop((0,470 if q[:2]=='ep' else 540,760,1400))); return i.resize((round(i.width*h/i.height),h),Image.LANCZOS)
def strain():
    W=1380; rows=[]
    for t,l in C:
        a=pic(t,'ep_end_all','3d',W); b=pic(t,'ep_end_all','2d',W); rows.append((l,a,b,leg(t,'ep_end_all',430)))
    lw=max(r[3].width for r in rows); hs=[max(r[1].height,r[2].height+80,430)+70 for r in rows]; o=Image.new('RGB',(2*W+lw+90,sum(hs)),'white'); d=ImageDraw.Draw(o); y=0; k=0
    for (l,a,b,g),h in zip(rows,hs):
        o.paste(a,(0,y+70)); o.paste(b,(W+30,y+70)); o.paste(g,(2*W+80,y+70))
        for x in(0,W+30): d.text((x,y+2),f'({chr(97+k)}) {l}',font=F,fill='black'); k+=1
        y+=h
    o.save(H+'/fig_contours.png',dpi=(450,450)); print('strain',o.size)
def stress():
    W=1230; P=[(l,pic(t,'sz_peak_all','3d',W),leg(t,'sz_peak_all',430)) for t,l in C]; lw=max(p[2].width for p in P); w=W+lw+50; h=max(p[1].height for p in P)+80
    o=Image.new('RGB',(2*w,2*h),'white'); d=ImageDraw.Draw(o)
    for k,(l,a,g) in enumerate(P): x,y=(k%2)*w,(k//2)*h; d.text((x,y+2),f'({chr(97+k)}) {l}',font=F,fill='black'); o.paste(a,(x,y+70)); o.paste(g,(x+W+15,y+(h-430)//2))
    o.save(H+'/fig_stress.png',dpi=(450,450)); print('stress',o.size)
strain(); stress()
