import socket, json, sys
# uso: mcpc.py port toolname 'jsonargs' [outfile]  | mcpc.py port --quit
sys.stdout.reconfigure(encoding="utf-8")
port=int(sys.argv[1])
s=socket.create_connection(("127.0.0.1",port))
if sys.argv[2]=="--quit": s.sendall(b'{"quit":1}\n'); print(s.recv(100)); sys.exit()
if sys.argv[2]=="--list": req={"method":"tools/list","params":{}}
else:
    a=sys.argv[3] if len(sys.argv)>3 else "{}"
    if a.startswith("@"): a=open(a[1:],encoding="utf-8").read()
    req={"params":{"name":sys.argv[2],"arguments":json.loads(a)}}
s.sendall((json.dumps(req)+"\n").encode())
buf=b''
while True:
    d=s.recv(1<<20)
    if not d: break
    buf+=d
r=json.loads(buf.decode())
out=[]
if "result" in r:
    for c in r["result"].get("content",[]):
        out.append(c.get("text",json.dumps(c)))
    if r["result"].get("isError"): out.insert(0,"ISERROR")
else: out.append(json.dumps(r))
txt="\n".join(out)
if len(sys.argv)>4: open(sys.argv[4],"w",encoding="utf-8").write(txt); print(txt[:3000])
else: sys.stdout.reconfigure(encoding="utf-8"); print(txt)
