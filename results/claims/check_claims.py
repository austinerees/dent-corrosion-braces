# Recomputes the numbers stated in the manuscript from the result files. Writes results/claims/claims.csv. Stated value, recomputed value, allowed rounding.
import csv,json,os
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/../..'); P='workbench/production/'; J=lambda t:json.load(open(P+t+'_m48.json'))
I={(r['dd_D'],float(r['s_D']),r['phi']):{k:float(v) for k,v in r.items() if k not in('id','worst_single','flag')} for r in csv.DictReader(open('results/processed/interaction_m48.csv'))}
M={r['id']:r for r in csv.DictReader(open('results/processed/master_results.csv')) if r['mesh']=='48'}; C=[]
def c(sec,txt,stated,val,tol,src): C.append((sec,txt,stated,round(val,5),tol,'OK' if abs(val-stated)<=tol+1e-9 else 'CHECK',src))
f=lambda i,k:float(M[i][k]); pk=lambda i:f(i,'peak_kN'); P0=pk('INTACT'); Py=7015.3650481; inter='interaction_m48.csv'; mas='master_results.csv'
def rng(sec,txt,a,b,vals,tol,src): c(sec,txt+' (lowest)',a,min(vals),tol,src); c(sec,txt+' (highest)',b,max(vals),tol,src)
c('3','intact peak load / Py',.781,P0/Py,.0005,mas)
for d,i,R,l,b,ld in(('0.1','D10',.683,32,48.6,1.04),('0.05','D05',.888,11,21.5,.71)):
    c('3.1',i+' Rd',R,pk(i)/P0,.0005,mas); c('3.1',i+' loss %',l,100-100*pk(i)/P0,.5,mas); c('3.1',i+' bow mm',b,f(i,'total_bow_mm'),.05,mas); c('3.1',i+' hollow length / D',ld,f(i,'Ld25_mm')/508,.005,mas)
c('3.1','added bow falls by almost three quarters (share)',.75,1-(f('D05','total_bow_mm')-10.7078)/(f('D10','total_bow_mm')-10.7078),.05,mas)
S=(0,.5,1,2,4); Q=lambda k,d,p,s=S:[I[d,x,p][k] for x in s]
rng('3.2','Rc dented side',.719,.743,Q('R_c','0.1','0'),.0005,inter); rng('3.2','Rc opposite side',.864,.875,Q('R_c','0.1','180'),.0005,inter)
c('3.2','change of Rc, 0 to 4D, dented side',.024,I['0.1',4,'0']['R_c']-I['0.1',0,'0']['R_c'],.0005,inter); c('3.2','same, opposite side',.011,I['0.1',4,'180']['R_c']-I['0.1',0,'180']['R_c'],.0005,inter)
for x,v in zip((0,.5),(.749,.792)): c('3.3','Imin 0.10D dented side s=%g'%x,v,I['0.1',x,'0']['I_min'],.0005,inter)
rng('3.3','Imin 0.10D dented side 1D-4D',.896,.908,Q('I_min','0.1','0',S[2:]),.0006,inter)
for x,v in zip(S,(.861,.926,.970,.968,.950)): c('3.3','Imin 0.05D dented side s=%g'%x,v,I['0.05',x,'0']['I_min'],.0005,inter)
c('3.3','rise of Rc 2D to 4D',.020,I['0.1',4,'0']['R_c']-I['0.1',2,'0']['R_c'],.0005,inter); c('3.3','rise of Rdc 2D to 4D, 0.05D',.006,I['0.05',4,'0']['R_dc']-I['0.05',2,'0']['R_dc'],.0005,inter)
rng('3.3','Rdc 0.10D 1D-4D',.612,.621,Q('R_dc','0.1','0',S[2:]),.0005,inter); rng('3.3','Rc 1D-4D',.723,.743,Q('R_c','0.1','0',S[2:]),.0005,inter)
rng('3.4','Imin 0.10D opposite',1.004,1.008,Q('I_min','0.1','180'),.0005,inter); rng('3.4','Imin 0.05D opposite',1.027,1.042,Q('I_min','0.05','180'),.0005,inter)
rng('3.4','0.05D opposite, gain over dent only %',1,1,[100*(I['0.05',x,'180']['R_dc']/I['0.05',x,'180']['R_d']-1) for x in S],.5,inter)
B={k['id'][:-4]:k['peak_kN']/P0 for k in J('BOW')['cases']}; b=B['BOW_INTACT']; c('3.4','bow only',.766,b,.0005,'BOW_m48.json')
for x,v,g in((1,.801,6),(2,.807,5),(4,.815,2)):
    q=B['BOW_D00_C50_S%03d_P000'%(100*x)]; r=I['0.1',x,'0']; c('3.4','bow test Imin s=%gD'%x,v,q/min(b,r['R_c']),.0005,'BOW_m48.json'); c('3.4','bow test, weaker than dented brace %% s=%gD'%x,g,100-100*q/r['R_dc'],.5,'BOW_m48.json')
c('3.4','bow test Imin opposite 2D',1.005,B['BOW_D00_C50_S200_P180']/min(b,I['0.1',2,'180']['R_c']),.0005,'BOW_m48.json')
ov=lambda d,p,x,k:100*(1/I[d,x,p][k]-1)
c('3.5','first rule, overestimate % s=0',33,ov('0.1','0',0,'I_min'),.5,inter); c('3.5','first rule, overestimate % s=0.5D',26,ov('0.1','0',.5,'I_min'),.5,inter); rng('3.5','first rule, overestimate % 1D-4D',10,12,[ov('0.1','0',x,'I_min') for x in(1,2,4)],.5,inter)
c('3.5','Iprod 0.10D s=0',1.042,I['0.1',0,'0']['I_prod'],.0005,inter); rng('3.5','Iprod 0.10D other dented side',1.10,1.25,Q('I_prod','0.1','0',S[1:]),.005,inter); rng('3.5','Iprod 0.10D opposite',1.15,1.16,Q('I_prod','0.1','180'),.005,inter)
c('3.5','Iprod 0.05D s=0',.970,I['0.05',0,'0']['I_prod'],.0005,inter); c('3.5','second rule, overestimate %',3,ov('0.05','0',0,'I_prod'),.5,inter); rng('3.5','Iprod 0.05D 0.5D-4D',1.043,1.092,Q('I_prod','0.05','0',S[1:]),.0005,inter)
E=[]
for (d,x,p),r in I.items(): e=min(r['R_d'],r['R_c']) if p=='180' else r['R_d']*r['R_c']*(.95 if r['g_D']<0 else 1); E.append(100*(e/r['R_dc']-1))
c('3.5','screening rule mean error %',-7,sum(E)/len(E),.5,inter); c('3.5','screening rule lowest error %',-24,min(E),.5,inter); c('3.5','screening rule cases overestimated',0,sum(e>0 for e in E),0,inter)
def cur(t): return [(float(r['shortening_mm']),float(r['Rz_fixed_N'])) for r in csv.DictReader(open(P+t+'_m48_curve.csv'))]
def at(K,u):
    for (a,p),(z,q) in zip(K,K[1:]):
        if a<=u<=z: return p+(q-p)*(u-a)/(z-a)
    return float('nan')
c('3.6','shortening at peak, intact mm',14.5,f('INTACT','peak_short_mm'),.05,mas); c('3.6','shortening at peak, 0.10D dent mm',11.8,f('D10','peak_short_mm'),.05,mas)
N=lambda d,x,p='P000':'%s_C50_S%03d_%s'%(d,100*x,p)
c('3.6','shortening at peak, s=0 mm',8.4,f(N('D10',0),'peak_short_mm'),.05,mas); rng('3.6','shortening at peak, 1D and 4D mm',11.2,11.5,[f(N('D10',x),'peak_short_mm') for x in(1,4)],.05,mas)
for x,v in((0,87),(1,83),(4,76)): K=cur(N('D10',x)); p=f(N('D10',x),'peak_short_mm'); c('3.6','load 5 mm after peak %% s=%gD'%x,v,100*at(K,p+5)/max(q for _,q in K),.5,'curve.csv')
c('3.6','0.05D: peak shortening s=0 mm',9.5,f(N('D05',0),'peak_short_mm'),.05,mas); c('3.6','0.05D dent only mm',13.5,f('D05','peak_short_mm'),.05,mas); rng('3.6','0.05D: peak shortening 1D-4D mm',10.9,11.2,[f(N('D05',x),'peak_short_mm') for x in(1,2,4)],.05,mas)
W=[]
for x in(0,1,2,4): K=cur(N('D05',x)); p=f(N('D05',x),'peak_short_mm'); W.append(100*at(K,p+5)/max(q for _,q in K))
c('3.6','0.05D: load 5 mm after peak % s=0',78,W[0],.5,'curve.csv'); rng('3.6','0.05D: load 5 mm after peak % 1D-4D',66,69,W[1:],.5,'curve.csv')
U=json.load(open('results/processed/uncertainty.json')); us='uncertainty.json'
c('3.7','Imin 24 to 48 %',1.9,100*(U['48']['Imin']/U['24']['Imin']-1),.05,us); c('3.7','Imin 48 to 72 %',.1,100*(U['72']['Imin']/U['48']['Imin']-1),.05,us); c('3.7','Imin extrapolated',.750,U['Imin']['extrapolated'],.0005,us); c('3.7','mesh uncertainty of Imin %',.2,100*U['Imin']['U_mesh'],.05,us)
for q,v in(('Imin',.5),('Rd',1.5),('Rdc',1.8)): c('3.7','combined uncertainty of %s %%'%q,v,100*U[q]['U_total'],.05,us)
for t,e,d in(('BOWP_INTACT',.0113,5.6),('BOWP_S200_P000',.128,78),('BOWP_S400_P000',.147,79),('BOW',.014,7)):
    v=max(float(x.split('\t')[-1]) for x in open('figures/ansys/%s_m48_ep_end_all.txt'%t).read().splitlines()[1:]); c('3.4','bow picture, largest plastic strain '+t,e,v,.0005,'%s_m48_ep_end_all.txt'%t); c('3.4','bow picture, loss of diameter mm '+t,d,-J(t)['cases'][-1]['shape']['end']['diameter_change_mm'],.5,t+'_m48.json')
rng('3.4','bow test, strength with patch / without, inner side',.755,.790,[B['BOW_D00_C50_S%03d_P000'%(100*x)]/b for x in(1,2,4)],.0005,'BOW_m48.json'); rng('3.4','same ratio, dented brace',.896,.908,[I['0.1',x,'0']['R_dc']/I['0.1',x,'0']['R_d'] for x in(1,2,4)],.0005,inter); c('3.7','observed order',4.1,U['Imin']['p_observed'],.05,us)
for t,v in(('-mu0',0.07),('-mu3',0.05)): c('2.2','friction, change of strength % '+t,v,100*abs(J('D10_C50_S000_P000'+t)['peak_over_Py']/J('D10_C50_S000_P000')['peak_over_Py']-1),.005 if v<.1 else .05,t)
gg=[4-(1+f(i,q)/508)/2 for i in('D10','D05') for q in('Ld10_mm','Ld50_mm')]; rng('3.3','gap at 4D, cut-off 10% and 50%',2.4,3.3,gg,.05,mas)
c('3.5','rule, worst overestimate % with cut-offs 10% and 50%',0,max(0,max(100*((.95 if x-(1+f(i,q)/508)/2<0 else 1)*I[d,x,'0']['R_d']*I[d,x,'0']['R_c']/I[d,x,'0']['R_dc']-1) for d,i in(('0.1','D10'),('0.05','D05')) for x in S for q in('Ld10_mm','Ld50_mm'))),.0005,mas)
with open('results/claims/claims.csv','w',newline='',encoding='utf-8') as g: w=csv.writer(g); w.writerow(('section','claim','stated','recomputed','tolerance','result','source')); w.writerows(C)
print(len(C),'claims,',sum(x[5]=='OK' for x in C),'OK'); [print(x) for x in C if x[5]!='OK']
