import itertools,re
from xml.sax.saxutils import escape
_id=itertools.count(1)
def nid(): return format(next(_id),'X')
def ml(comp, text):
    return f'<MultilingualText ID="{nid()}" CompositionName="{comp}"><ObjectList><MultilingualTextItem ID="{nid()}" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{escape("<body><p>"+text+"</p></body>")}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
def attrs(d): return '<AttributeList>'+''.join((f'<{k}>{v}</{k}>' if not isinstance(v,tuple) else f'<{k} Type="{v[0]}">{v[1]}</{k}>') for k,v in d.items())+'</AttributeList>' if d else ''
def obj(typ, comp, d=None, children='', links=''):
    return f'<{typ} ID="{nid()}" CompositionName="{comp}">{attrs(d)}'+(f'<LinkList>{links}</LinkList>' if links else '')+(f'<ObjectList>{children}</ObjectList>' if children else '')+f'</{typ}>'
def item(typ, d, objs='', links=''): return obj('Hmi.Screen.'+typ,'ScreenItems',d,objs,links)
def screen(name, num, items):
    a={'BackColor':'182, 182, 182','Height':480,'Name':name,'Number':num,'Width':800}
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs(a)}<ObjectList>{obj("Hmi.Screen.ScreenLayer","Layers",{"Index":0},''.join(items))}</ObjectList></Hmi.Screen.Screen></Document>'''
plan=[]
def w(fn, txt, kind='screen'):
    open('hmit5/'+fn,'w',encoding='utf-8').write(txt); plan.append(f'HMIIMPORT {kind}|hmit5/{fn}')
B=lambda n,l,t,wd=120,h=40: {'ObjectName':n,'Left':l,'Top':t,'Width':wd,'Height':h}
TAG=lambda n,el='Tag': f'<{el} TargetID="@OpenLink"><Name>{n}</Name></{el}>'
num=[130]
def scr(fn, items):
    num[0]+=1; w(fn, screen('T5_'+fn.split('.')[0], num[0], items))
s=[l.strip() for l in open('../wincc_impl_strings16.txt')]
ids=sorted(set(x for x in s if re.fullmatch(r'[A-Z][A-Za-z0-9]{2,40}',x)))
dyn=['PropertyConnections','TagConnection']+[x for x in ids if re.search(r'Dyn|Connect|Binding|Link|Propert',x) and x not in ('PropertyConnections','TagConnection')]
tagn=['AnimationTag']+[x for x in ids if re.search(r'Tag',x) and x!='AnimationTag']
IOA={**B('IO1',10,50,120,30),'Mode':'Output','FormatPattern':'s9999.9'}
# 1) tag connection composition names (first two most likely)
for c in dyn[:40]:
    scr(f'IO_{c}.xml',[item('IOField',IOA,obj('Hmi.Dynamic.TagConnectionDynamic',c,{'Indirect':'false','PropertyName':'ProcessValue'},links=TAG('T_PV_Nivel')))])
    scr(f'IOb_{c}.xml',[item('IOField',IOA,obj('Hmi.Dynamic.TagConnectionDynamic',c,{'Indirect':'false','Name':'ProcessValue'},links=TAG('T_PV_Nivel')))])
# 2) events: Value with Type
def evx(func, params):
    ps=''.join(obj('Hmi.Event.FunctionListEntryParameter','Parameters',{'Name':pn, **({'Value':pv} if pv is not None else {})},links=lk) for pn,pv,lk in params)
    e=obj('Hmi.Event.FunctionListEntry','FunctionListEntries',{'Name':func},ps)
    return obj('Hmi.Event.Event','Events',{'Name':'Click'},obj('Hmi.Event.FunctionListEventHandler','EventHandler',None,e))
for t in ['String','System.String','Int32','Constant','Screen','Hmi.Screen.Screen']:
    scr(f'EVT_{t}.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+evx('ActivateScreen',[('Screen name',(t,'Screen_1'),''),('Object number',('Int32' if t!='System.String' else 'System.Int32','0'),'')]))])
scr('EVL_Value.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+evx('ActivateScreen',[('Screen name',None,TAG('Screen_1','Value')),('Object number',('Int32','0'),'')]))])
for el in ['Value','Tag','Reference','Object']:
    scr(f'EVB_{el}.xml',[item('Button',B('BtnB',10,100),ml('TextOff','Liga')+evx('InvertBit',[('Tag',None,TAG('T_Cmd_Bomba',el))]))])
scr('EVB_noparam.xml',[item('Button',B('BtnB',10,100),ml('TextOff','Liga')+evx('InvertBit',[]))])
# 3) animation tag link names, with Name Appearance
for nm in ['Appearance','SingleBitAppearance']:
    scr(f'ANN_{nm}.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',{'Name':nm}))])
for ln in tagn[:45]:
    scr(f'ANL_{ln}.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',{'Name':'Appearance'},links=TAG('T_Cmd_Bomba',ln)))])
open('plan_hmitest5.txt','w').write('# Teste 5 (tudo desfeito)\nBEGIN\nKEEPGOING\nHMICONN\nHMIIMPORT tagtable|hmit/T_Tags.xml\n'+'\n'.join(plan)+'\nHMIEXPORT hmitest5\nENDTEST\n')
print(len(plan))
