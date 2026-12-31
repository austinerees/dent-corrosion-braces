# One-line status of each dented tube: model against test
import csv,json,os
v='workbench/validation/'; R=[]
for r in csv.DictReader(open('validation/dented_models.csv')):
    f=v+r['id']+'_rol.json'
    if not os.path.exists(f): continue
    q=json.load(open(f)); T=float(r['Pu_over_Py_test']); p=q.get('peak_over_Py')
    print(r['id'],'dent/target %s'%(['%.3f'%(x[1]/q['cfg']['target_mm']) for x in q.get('tries',[]) if len(x)>2]),('FE %.4f test %.4f ratio %.3f ok=%s'%(p,T,p/T,q['ok']) if p else q['steps'][-1:]),str(q.get('error') or '')[-160:])
    if p and q['ok']: R.append(p/T)
if len(R)>1:
    m=sum(R)/len(R); s=(sum((x-m)**2 for x in R)/(len(R)-1))**.5; print('n=%d mean %.3f COV %.3f (limits 0.90 to 1.10, 0.10)'%(len(R),m,s/m))
