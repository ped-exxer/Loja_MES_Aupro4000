import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open(sys.argv[1],encoding='utf-8'))
def walk(s):
  for p in s.get('Properties',[]): print('  ',p['Name'],p['Type'],p.get('Default'),'|',(p.get('Description') or '')[:int(sys.argv[2]) if len(sys.argv)>2 else 200],'|',p.get('ValidValues'))
  for k in s:
    if k not in ('Properties',): print('  ',k,':',json.dumps(s[k],ensure_ascii=False)[:1500])
sc=d.get('schemas') or {d.get('tableType','x'):{'schema':d.get('schema')}}
for k,v in sc.items():
  print('##',k); walk(v['schema'])
  for kk in v:
    if kk!='schema': print('  >',kk,json.dumps(v[kk],ensure_ascii=False)[:1500])
for k in d:
  if k not in ('schemas','schema'): print('>>',k,json.dumps(d[k],ensure_ascii=False)[:1500])
