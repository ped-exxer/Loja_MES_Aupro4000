import socket,struct,sys
ip='10.0.100.20'; s=socket.create_connection((ip,102),timeout=5)
def tpkt(p): return struct.pack('>BBH',3,0,len(p)+4)+p
def rx():
    h=s.recv(4); n=struct.unpack('>H',h[2:4])[0]; d=b''
    while len(d)<n-4: d+=s.recv(n-4-len(d))
    return d
s.sendall(tpkt(bytes([0x11,0xE0,0,0,0,1,0,0xC0,1,0x0A,0xC1,2,1,0,0xC2,2,1,1]))); rx()
s.sendall(tpkt(bytes([2,0xF0,0x80,0x32,1,0,0,0,1,0,8,0,0,0xF0,0,0,1,0,1,0x01,0xE0]))); rx()
def rd(start,n):
    item=bytes([0x12,0x0A,0x10,0x02])+struct.pack('>HH',n,30)+bytes([0x84])+(start*8).to_bytes(3,'big')
    s.sendall(tpkt(bytes([2,0xF0,0x80,0x32,1,0,0,0,2,0,14,0,0,0x04,1])+item)); p=rx()[3:]
    assert p[14]==0xFF, hex(p[14]); return p[18:18+n]
a=rd(0,200); b=rd(200,120)
d=a+b
print('assin',hex(struct.unpack('>H',d[0:2])[0]),'ver',struct.unpack('>h',d[2:4])[0],'vida',struct.unpack('>H',d[4:6])[0])
print('bytes 8-21',d[8:22].hex())
for o in range(24,136,4): print(o, round(struct.unpack('>f',d[o:o+4])[0],4), end=' | ')
print()
print('OP',struct.unpack('>ihhhh',d[136:148]))
print('escrita 256..299',d[256:300].hex())
for o in range(264,300,4): print(o, round(struct.unpack('>f',d[o:o+4])[0],4), end=' | ')
print()
import time; v1=struct.unpack('>H',rd(4,2))[0]; time.sleep(1); v2=struct.unpack('>H',rd(4,2))[0]; print('vida clp em 1 s',v1,'->',v2)
v1=struct.unpack('>H',rd(256,2))[0]; time.sleep(2); v2=struct.unpack('>H',rd(256,2))[0]; print('vida BP em 2 s',v1,'->',v2)
