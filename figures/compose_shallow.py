# Plastic strain with the 0.05D dent, two cases, 3D and side view. Same cropping and legends as compose_pairs.py. Usage: compose_shallow.py [out.png] [tag tag]
import sys,os,re
H=os.path.dirname(os.path.abspath(__file__)); src=open(H+'/compose_pairs.py',encoding='utf-8').read().replace('strain(); stress()','').replace('os.path.abspath(__file__)','%r'%(H+'/x'))
exec(src); out=sys.argv[1] if len(sys.argv)>1 else H+'/fig_shallow.png'; t=sys.argv[2:4] or ['D05_C50_S100_P000','D05_C50_S000_P180']
C=[(t[0],'s = 1D, dented side'),(t[1],'s = 0, opposite side')]
code=strain.__code__; keep=Image.Image.save
def save(self,fn,**k): keep(self,out if str(fn).endswith('fig_contours.png') else fn,**k)
Image.Image.save=save; strain(); Image.Image.save=keep; print('saved',out)
