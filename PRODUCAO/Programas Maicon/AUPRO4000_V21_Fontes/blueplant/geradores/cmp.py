import csv,spec,sys,re
sys.stdout.reconfigure(encoding='utf-8')
rows=list(csv.DictReader(open(r'D:\PRODUTOS\AUPRO4000\Programas Maicon\AUPRO4000_V21_Fontes\DB_BluePlant_enderecos.tsv',encoding='utf-8-sig'),delimiter='\t'))
tsv={}
for r in rows:
    bb=r['byte.bit']; by,bi=bb.split('.') if '.' in bb else (bb,'0')
    tsv[(int(by),int(bi),r['tipo'])]=r
def key(a):
    m=re.match(r'DB30\.DB(B|W|DW|F)(\d+)(?:\.(\d))?',a); f,o,b=m.groups(); o=int(o)
    t={'B':'Bool','W':'W','DW':'D','F':'Real'}[f]; return o,int(b or 0),t
prob=0; used=set()
for r in spec.R:
    o,b,t=key(r['a']); cand=[k for k in tsv if k[0]==o and k[1]==b]
    ok=None
    for k in cand:
        tt=k[2]
        if (t=='Bool' and tt=='Bool') or (t=='Real' and tt=='Real') or (t=='W' and tt in('Word','Int')) or (t=='D' and tt in('DInt','DWord')): ok=k
    if not ok:
        # bits de palavra de alarme
        if t=='Bool' and o in(16,17,18,19): continue
        print('SEM PAR', r['n'], r['a'], cand); prob+=1
    else:
        used.add(ok); tr=tsv[ok]; sent=tr['sentido'][0]; mine='E' if r['acc']!='Read' else 'L'
        if sent!=mine: print('SENTIDO', r['n'], r['a'], tr['sentido']); prob+=1
        if o>=320: print('AREA INTERNA', r['n']); prob+=1
print('problemas',prob)
for k,v in tsv.items():
    if k not in used and 'eserv' not in v['nome'] and k[0]<320: print('NAO MAPEADO', v['nome'], v['byte.bit'], v['tipo'], v['endereco_s7'])
