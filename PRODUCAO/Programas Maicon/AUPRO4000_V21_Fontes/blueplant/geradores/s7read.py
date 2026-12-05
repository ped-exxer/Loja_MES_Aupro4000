# Leitura S7 (somente leitura) de DB30 bytes 0..23 para diagnostico
import socket,struct,sys
ip=sys.argv[1]; slot=int(sys.argv[2])
s=socket.create_connection((ip,102),timeout=5)
def tpkt(p): return struct.pack('>BBH',3,0,len(p)+4)+p
def rx():
    h=s.recv(4); n=struct.unpack('>H',h[2:4])[0]; d=b''
    while len(d)<n-4: d+=s.recv(n-4-len(d))
    return d
tsap=bytes([0x01,0x00+slot]) # rack0 slot
cotp=bytes([0x11,0xE0,0,0,0,1,0,0xC0,1,0x0A,0xC1,2,1,0,0xC2,2])+tsap
s.sendall(tpkt(cotp)); r=rx(); print('COTP CC' if r[1]==0xD0 else 'COTP falhou',r.hex())
setup=bytes([2,0xF0,0x80, 0x32,1,0,0,0,1,0,8,0,0, 0xF0,0,0,1,0,1,0x01,0xE0])
s.sendall(tpkt(setup)); r=rx(); print('setup erro classe/cod',r[3+14:3+16].hex() if len(r)>20 else r.hex(), 'pdu', struct.unpack('>H',r[-2:])[0])
item=bytes([0x12,0x0A,0x10,0x02])+struct.pack('>HH',24,30)+bytes([0x84])+(0).to_bytes(3,'big')
read=bytes([2,0xF0,0x80, 0x32,1,0,0,0,2,0,14,0,0, 0x04,1])+item
s.sendall(tpkt(read)); r=rx(); p=r[3:]
print('hdr erro', p[10:12].hex(), 'retorno item', hex(p[14]))
if p[14]==0xFF: d=p[18:18+24]; print('dados',d.hex(), 'assin',hex(struct.unpack('>H',d[0:2])[0]),'versao',struct.unpack('>h',d[2:4])[0],'vida',struct.unpack('>H',d[4:6])[0])
