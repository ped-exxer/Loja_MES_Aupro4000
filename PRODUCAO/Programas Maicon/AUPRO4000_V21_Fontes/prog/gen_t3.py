import itertools
from xml.sax.saxutils import escape
_id=itertools.count(1)
def nid(): return format(next(_id),'X')
def ml(comp, text):
    return f'<MultilingualText ID="{nid()}" CompositionName="{comp}"><ObjectList><MultilingualTextItem ID="{nid()}" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{escape("<body><p>"+text+"</p></body>")}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
def attrs(d): return '<AttributeList>'+''.join(f'<{k}>{v}</{k}>' for k,v in d.items())+'</AttributeList>' if d else ''
def obj(typ, comp, d=None, children='', links=''):
    return f'<{typ} ID="{nid()}" CompositionName="{comp}">{attrs(d)}'+(f'<LinkList>{links}</LinkList>' if links else '')+(f'<ObjectList>{children}</ObjectList>' if children else '')+f'</{typ}>'
def item(typ, d, objs=''): return obj('Hmi.Screen.'+typ,'ScreenItems',d,objs)
def screen(name, num, items):
    a={'BackColor':'182, 182, 182','Height':480,'Name':name,'Number':num,'Width':800}
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs(a)}<ObjectList>{obj("Hmi.Screen.ScreenLayer","Layers",{"Index":0},''.join(items))}</ObjectList></Hmi.Screen.Screen></Document>'''
plan=[]
def w(fn, txt, kind='screen'):
    open('hmit3/'+fn,'w',encoding='utf-8').write(txt); plan.append(f'HMIIMPORT {kind}|hmit3/{fn}')
B=lambda n,l,t,wd=120,h=40: {'ObjectName':n,'Left':l,'Top':t,'Width':wd,'Height':h}
TAG=lambda n: f'<Tag TargetID="@OpenLink"><Name>{n}</Name></Tag>'
num=[100]
def scr(fn, items):
    num[0]+=1; w(fn, screen('T3_'+fn.split('.')[0], num[0], items))
# --- tag connection variants on IOField
for comp in ['ProcessValue','Dynamic','DynamicProperties','TagConnections','PropertyDynamics']:
    d=obj('Hmi.Dynamic.TagConnectionDynamic',comp,{'Indirect':'false'} if comp=='ProcessValue' else {'Indirect':'false','PropertyName':'ProcessValue'},links=TAG('T_PV_Nivel'))
    scr(f'IO_{comp}.xml',[item('IOField',{**B('IO1',10,50,120,30),'Mode':'Output','FormatPattern':'s9999.9'},d)])
# --- event attribute variants
for an in ['Name','EventName','Type','Event','EventId','']:
    ev=obj('Hmi.Event.Event','Events',{an:'Click'} if an else None)
    scr(f'EV_{an or "none"}.xml',[item('Button',B('BtnE',10,100),ml('TextOff','Nav')+ev)])
# event composition per event name
for comp in ['Click','Press','Activate']:
    ev=obj('Hmi.Event.Event',comp)
    scr(f'EVC_{comp}.xml',[item('Button',B('BtnE',10,100),ml('TextOff','Nav')+ev)])
# --- animation class variants (composition Animations)
for cls in ['Hmi.Animation.AppearanceAnimation','Hmi.Dynamic.Animation','Hmi.Animation.Appearance','Hmi.Dynamic.AppearanceDynamic','Hmi.Dynamic.XyzUnknown']:
    an=obj(cls,'Animations',links=TAG('T_Cmd_Bomba'))
    scr(f'AN_{cls.split(".")[-1]}.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},an)])
# switch with process value
for comp in ['ProcessValue']:
    d=obj('Hmi.Dynamic.TagConnectionDynamic',comp,{'Indirect':'false'},links=TAG('T_Cmd_Bomba'))
    scr('SW.xml',[item('Switch',{**B('Sw1',10,100,140,50)},d)])
# text list variants
for v,ad in [('a',{'Range':'0'}),('b',{'From':'0','To':'0'}),('c',{}),('d',{'DefaultEntry':'false','Value':'0'})]:
    ents=obj('Hmi.TextGraphicList.TextListEntry','Entries',ad,ml('Text','DESLIGADO'))
    w(f'TL_{v}.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.TextGraphicList.TextList ID="0">{attrs({"ListRange":"Bit","Name":"T3_TL_"+v})}<ObjectList>{ents}</ObjectList></Hmi.TextGraphicList.TextList></Document>''','textlist')
open('plan_hmitest3.txt','w').write('# Teste 3 (tudo desfeito)\nHMIPROBE\nBEGIN\nKEEPGOING\nHMICONN\nHMIIMPORT tagtable|hmit/T_Tags.xml\n'+'\n'.join(plan)+'\nHMIEXPORT hmitest3\nENDTEST\n')
print(len(plan))
