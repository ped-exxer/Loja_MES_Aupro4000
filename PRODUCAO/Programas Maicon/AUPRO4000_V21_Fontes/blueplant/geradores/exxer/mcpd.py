import subprocess, json, sys, time, threading, socket
exe=sys.argv[1]; port=int(sys.argv[2]); exeargs=sys.argv[3:]
p=subprocess.Popen([exe]+exeargs,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
resp={}; cv=threading.Condition()
log=open(sys.argv[0]+f".{port}.log","a",encoding="utf-8")
def rd():
    for line in iter(p.stdout.readline,b''):
        try: t=line.decode('utf-8').strip()
        except UnicodeDecodeError: t=line.decode('cp1252','replace').strip()
        try: o=json.loads(t)
        except Exception: log.write("NONJSON "+t+"\n"); log.flush(); continue
        if 'id' in o and ('result' in o or 'error' in o):
            with cv: resp[o['id']]=o; cv.notify_all()
        else: log.write("MSG "+t[:2000]+"\n"); log.flush()
def er():
    for line in iter(p.stderr.readline,b''):
        log.write("ERR "+line.decode('utf-8','replace')); log.flush()
threading.Thread(target=rd,daemon=True).start(); threading.Thread(target=er,daemon=True).start()
nid=[0]; lk=threading.Lock()
def call(method,params,tmo=600):
    with lk: nid[0]+=1; i=nid[0]
    p.stdin.write((json.dumps({"jsonrpc":"2.0","id":i,"method":method,"params":params})+"\n").encode()); p.stdin.flush()
    end=time.time()+tmo
    with cv:
        while i not in resp:
            if time.time()>end or p.poll() is not None: return {"error":"timeout/exit"}
            cv.wait(1)
        return resp.pop(i)
r=call("initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"sup","version":"1"}},90)
log.write("INIT "+json.dumps(r)[:500]+"\n"); log.flush()
p.stdin.write((json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})+"\n").encode()); p.stdin.flush()
srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); srv.bind(("127.0.0.1",port)); srv.listen(5)
print("ready",flush=True)
while True:
    c,_=srv.accept()
    data=b''
    while not data.endswith(b"\n"):
        d=c.recv(65536)
        if not d: break
        data+=d
    req=json.loads(data.decode())
    if req.get("quit"):
        p.kill(); c.sendall(b'{"bye":1}\n'); c.close(); break
    r=call(req.get("method","tools/call"),req["params"],req.get("tmo",600))
    c.sendall((json.dumps(r)+"\n").encode()); c.close()
