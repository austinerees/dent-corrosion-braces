# Four Ansys pictures of the bow test in one panel figure. Refuses to run if a repeated case does not match the first run of the same case. Pictures are only cropped.
# usage: compose_bow.py ep_end_all|sz_peak_all wide|under|3d|brace   (or: compose_bow.py test <scratch folder>, layout check with other pictures, never for the paper)
import os,sys,json
from PIL import Image,ImageDraw,ImageFont,ImageChops
H=os.path.dirname(os.path.abspath(__file__)); F=ImageFont.truetype('C:/Windows/Fonts/times.ttf',56); P=H+'/../workbench/production/'
C=[('BOWP_INTACT','BOW_INTACT','bow only'),('BOWP_S200_P000','BOW_D00_C50_S200_P000','s = 2D, inner side of the bow'),('BOWP_S400_P000','BOW_D00_C50_S400_P000','s = 4D, inner side of the bow'),('BOW','BOW_D00_C50_S200_P180','s = 2D, outer side of the bow')]
def trim(i,m=8):
    b=ImageChops.difference(i,Image.new('RGB',i.size,'white')).getbbox(); assert b,'empty picture'; return i.crop((max(0,b[0]-m),max(0,b[1]-m),min(i.width,b[2]+m),min(i.height,b[3]+m)))
def check():
    J=lambda t:json.load(open(P+t+'_m48.json')); O={k['id']:k for k in J('BOW')['cases']}
    for t,o,l in C:
        r=J(t); k=r['cases'][-1]; a,b=k['peak_over_Py'],O[o+'_m48']['peak_over_Py']; d=100*(a/b-1); print(f'{t}: {a:.5f} first run {b:.5f} difference {d:+.4f}% ok={k["ok"]}')
        assert r['ok'] and k['ok'] and abs(d)<0.05,'repeat does not match'
        m=json.load(open(f'{H}/ansys/{t}_m48_images.json')); assert m['ok'] and m['case']==k['id'],'wrong case in picture'
def build(files,q,view,out):
    W=1230; S=[]
    for t,l in files:
        i=Image.open(f'{H}/ansys/{t}_m48_{q}_{view}.png').convert('RGB'); ImageDraw.Draw(i).rectangle((0,0,420,430),fill='white'); i=trim(i.crop((0,0,2340,1290))); i=i.resize((W,round(i.height*W/i.width)),Image.LANCZOS)
        g=trim(Image.open(f'{H}/ansys/{t}_m48_{q}_legend.png').convert('RGB').crop((0,470 if q[:2]=='ep' else 540,760,1400))); S.append((l,i,g.resize((round(g.width*430/g.height),430),Image.LANCZOS)))
    lw=max(g.width for _,_,g in S); w=W+lw+50; h=max(max(i.height for _,i,_ in S),430)+90; o=Image.new('RGB',(2*w,2*h),'white'); d=ImageDraw.Draw(o)
    for k,(l,i,g) in enumerate(S): x,y=(k%2)*w,(k//2)*h; d.text((x,y+2),f'({chr(97+k)}) {l}',font=F,fill='black'); o.paste(i,(x,y+75)); o.paste(g,(x+W+15,y+75+(h-90-430)//2))
    o.save(out,dpi=(450,450)); print(out,o.size)
if sys.argv[1]=='test': build([(t,l) for t,(_,_,l) in zip(('D10','D10_C50_S000_P000','D10_C50_S200_P000','D10_C50_S200_P180'),C)],'ep_end_all','3d',sys.argv[2]+'/bow_layout_test.png')
else: check(); build([(t,l) for t,_,l in C],sys.argv[1],sys.argv[2],H+f'/_trial_bow3d_{sys.argv[1]}_{sys.argv[2]}.png')
