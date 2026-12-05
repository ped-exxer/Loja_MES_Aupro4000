# uso: w.py table jsonfile [start end]  -> write_objects em lotes
import json,sys,subprocess
SID="5710e6360c256fa7a2d7c6a1a3cee84b"
t=sys.argv[1]; data=json.load(open(sys.argv[2],encoding='utf-8'))
if isinstance(data,list):
  n=int(sys.argv[3]) if len(sys.argv)>3 else 70
  chunks=[data[i:i+n] for i in range(0,len(data),n)]
else: chunks=[data]
for c in chunks:
  a={"data":c,"solution_id":SID}
  if t!='-': a["table_type"]=t
  open('_w.json','w',encoding='utf-8').write(json.dumps(a,ensure_ascii=False))
  r=subprocess.run([sys.executable,'-I','mcpc.py','47123','write_objects','@_w.json','_wr.txt'],capture_output=True)
  txt=open('_wr.txt',encoding='utf-8').read()
  try:
    d=json.loads(txt); 
    keep={k:d[k] for k in d if k in('success','created','modified','unchanged','skipped','errors','warnings','error','errorCode','results','skippedDetails','commissioningWarnings','tablesNotProcessed')}
    print(json.dumps(keep,ensure_ascii=False)[:3000])
  except Exception: print(txt[:3000])
