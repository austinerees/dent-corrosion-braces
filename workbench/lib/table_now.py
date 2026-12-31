# Prints the state of the production set on one mesh from stored results (quick view only; the paper uses matlab/interaction.m)
import json,os,sys
P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'production'); n=sys.argv[1] if len(sys.argv)>1 else '48'
def rd(t):
    try: return json.load(open(f'{P}/{t}_m{n}.json'))
    except Exception: return None
ref={}
for b in('MESH','REF','REF2'):
    r=rd(b)
    for c in (r or {}).get('cases',[]):
        if 'peak_over_Py' in c: ref[c['id'].replace(f'_m{n}','')]=c
P0=ref['INTACT']['peak_over_Py']; print('intact',round(P0,4))
for k,c in ref.items(): print(k,'R',round(c['peak_over_Py']/P0,4),'ok',c.get('ok'))
for D in('D10','D05'):
    d=rd(D)
    if not d or 'peak_over_Py' not in d: continue
    Rd=d['peak_over_Py']/P0; print(D,'Rd',round(Rd,4),'ok',d['ok'])
    for ph in('P000','P180'):
        for s in('S000','S050','S100','S200','S400'):
            r=rd(f'{D}_C50_{s}_{ph}'); c=ref.get(f'D00_C50_{s}_{ph}')
            if not r or 'peak_over_Py' not in r: continue
            R=r['peak_over_Py']/P0; Rc=c['peak_over_Py']/P0 if c else None
            print(f' {s} {ph} Rdc {R:.4f}',f'Rc {Rc:.4f} Imin {R/min(Rd,Rc):.4f} Iprod {R/Rd/Rc:.4f}' if Rc else f'R/Rd {R/Rd:.4f}','ok',r['ok'],'drop %.2f'%r['final_over_peak'],'fail',len(r['failed_solves']),'hinge end s/D %.2f'%r['shape']['end']['bottom_line_move_at_s_over_D'],'dent grows at %.2f'%r['shape']['end']['diameter_change_at_s_over_D'])
