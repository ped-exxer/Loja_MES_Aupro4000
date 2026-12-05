import json,subprocess,sys,time
SID="5710e6360c256fa7a2d7c6a1a3cee84b"
def call(tool,args,out='_c.txt',tmo=None):
    args=dict(args); args['solution_id']=SID
    open('_ca.json','w',encoding='utf-8').write(json.dumps(args,ensure_ascii=False))
    subprocess.run([sys.executable,'-I','mcpc.py','47123',tool,'@_ca.json',out],capture_output=True)
    t=open(out,encoding='utf-8').read()
    try: return json.loads(t)
    except Exception: return {'raw':t[:500]}
lay=json.load(open('layout.txt',encoding='utf-8'))['data']['Data'][0]
res={}
for pg in sys.argv[1:]:
    for m in lay['Members']:
        if m['Region']=='Content': m['Page']='Display.'+pg
    r=call('write_objects',{'table_type':'DisplaysLayouts','data':[lay]})
    call('designer_action',{'action':'stop_runtime'})
    time.sleep(3)
    r=call('designer_action',{'action':'start_runtime','options':'richclient'})
    ok=False
    for i in range(25):
        time.sleep(3)
        st=call('get_state',{'target':'runtime'})
        if st.get('visualizerScreenshotReady'): ok=True; break
    time.sleep(6)
    path=None
    for i in range(3):
        sh=call('get_screenshot',{'target':'runtime','max_width':1400})
        path=sh.get('screenshotPath')
        if path: break
        time.sleep(4)
    res[pg]=path; print(pg,ok,path,flush=True)
json.dump(res,open('shots.json','w'),indent=1)
