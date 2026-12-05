import json,sys
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open(sys.argv[1],encoding='utf-8'))
d=d.get('data',d)
for x in d['Data']:
  print('=====',x.get('Name'),json.dumps({k:v for k,v in x.items() if k not in('Elements','Contents')},ensure_ascii=False)[:1500])
  print('Contents:',str(x.get('Contents'))[:800])
  for e in x.get('Elements',[]): print(json.dumps(e,ensure_ascii=False)[:int(sys.argv[2]) if len(sys.argv)>2 else 600])
