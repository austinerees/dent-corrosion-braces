# Strength ratios of the severe case on two meshes, straight from the stored results. Usage: python mesh_compare.py 24 48
import json,sys,os
P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'production'); g=lambda t: json.load(open(f'{P}/{t}.json')); R=[]
for m in sys.argv[1:3]:
    c=g(f'MESH_m{m}')['cases']; c=list(c.values()) if isinstance(c,dict) else c; I,C=c[0]['peak_over_Py'],c[1]['peak_over_Py']; D=g(f'D10_m{m}')['peak_over_Py']; q=g(f'D10_C50_S000_P000_m{m}'); B=q['peak_over_Py']; print('mesh',m,'ok',q['ok'],'failed solves',q['failed_solves'],'dent',q['permanent_dent_mm'],'peak/Py',round(B,4)); d,c_,b=D/I,C/I,B/I; R.append((I,d,c_,b,b/min(d,c_),b/d/c_))
for n,x,y in zip(('intact/Py','Rd','Rc','Rdc','Imin','Iprod'),*R): print(f'{n:10s} {x:.4f} {y:.4f} {100*(y/x-1):+.2f}%')
