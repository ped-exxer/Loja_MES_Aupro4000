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
    open('hmit6/'+fn,'w',encoding='utf-8').write(txt); plan.append(f'HMIIMPORT {kind}|hmit6/{fn}')
B=lambda n,l,t,wd=120,h=40: {'ObjectName':n,'Left':l,'Top':t,'Width':wd,'Height':h}
TAG=lambda n,el='Tag': f'<{el} TargetID="@OpenLink"><Name>{n}</Name></{el}>'
num=[130]
def scr(fn, items):
    num[0]+=1; w(fn, screen('T6_'+fn.split('.')[0], num[0], items))
s=[l.strip() for l in open('../wincc_impl_strings16.txt')]
ids=sorted(set(x for x in s if re.fullmatch(r'[A-Z][A-Za-z0-9]{2,40}',x)))
num=[300]
IOA={**B('IO1',10,50,120,30),'Mode':'Output','FormatPattern':'s9999.9'}
def tcd(rel, a=None):
    return f'<Hmi.Dynamic.TagConnectionDynamic ID="{nid()}" {rel}>{attrs(a or {"Indirect":"false"})}<LinkList>{TAG("T_PV_Nivel")}</LinkList></Hmi.Dynamic.TagConnectionDynamic>'
for i,rel in enumerate(['CompositionName="Dynamic" AggregationName="ProcessValue"','CompositionName="ProcessValue" AggregationName="Dynamic"',
                        'CompositionName="Dynamics" AggregationName="ProcessValue"','AggregationName="ProcessValue" CompositionName="ProcessValue"',
                        'CompositionName="Dynamic"','CompositionName="ProcessValue"']):
    scr(f'IO_{i}.xml',[item('IOField',IOA,tcd(rel))])
    scr(f'IOp_{i}.xml',[item('IOField',IOA,tcd(rel,{"Indirect":"false","PropertyName":"ProcessValue"}))])
def evx(func, params, ev='Click'):
    ps=''.join(obj('Hmi.Event.FunctionListEntryParameter','Parameters',{'Name':pn, **({'Value':pv} if pv is not None else {})},links=lk) for pn,pv,lk in params)
    e=obj('Hmi.Event.FunctionListEntry','FunctionListEntries',{'Name':func,'Type':'SystemFunction'},ps)
    return obj('Hmi.Event.Event','Events',{'Name':ev},obj('Hmi.Event.FunctionListEventHandler','EventHandler',None,e))
scr('EV_noparam.xml',[item('Button',B('BtnB',10,100),ml('TextOff','X')+evx('InvertBit',[]))])
for t in ['String','System.String','Int32','System.Int32']:
    scr(f'EVT_{t}.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+evx('ActivateScreen',[('Screen name',(t,'Screen_1'),''),('Object number',(t.replace('String','Int32'),'0'),'')]))])
scr('EVL_scr.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+evx('ActivateScreen',[('Screen name',None,TAG('Screen_1','Value')),('Object number',('Int32','0'),'')]))])
scr('EVB_Value.xml',[item('Button',B('BtnB',10,100),ml('TextOff','Liga')+evx('InvertBit',[('Tag',None,TAG('T_Cmd_Bomba','Value'))]))])
scr('EVB_Press.xml',[item('Button',B('BtnB',10,100),ml('TextOff','Liga')+evx('SetBit',[('Tag',None,TAG('T_Cmd_Bomba','Value'))],'Press'))])
# animation with trigger tag
trig=lambda: obj('Hmi.Dynamic.TagElementTrigger','SingleBitTag',None,links=TAG('T_Cmd_Bomba'))
scr('AN_trig.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',{'Name':'SingleBitAppearanceAnimation','BitPosition':0},trig()))])
for k,pv in enumerate([{'BackColor':'0, 170, 0'},{'Name':'1','BackColor':'0, 170, 0'},{'BitValue':'true','BackColor':'0, 170, 0'},{'Value':'1','BackColor':'0, 170, 0'}]):
    vals=obj('Hmi.Dynamic.SingleBitPropertyValue','SingleBitPropertyValues',pv)
    scr(f'AN_val{k}.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',{'Name':'SingleBitAppearanceAnimation','BitPosition':0},trig()+vals))])
# word bit animation (for alarm words) - BitPosition 5 on word tag
scr('AN_word.xml',[item('Circle',{**B('LampW',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',{'Name':'SingleBitAppearanceAnimation','BitPosition':5},obj('Hmi.Dynamic.TagElementTrigger','SingleBitTag',None,links=TAG('T_Abs_W1'))))])
# Screen_1 with Loaded event (redirect) - name T6_Start
w('Start.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs({'BackColor':'182, 182, 182','Height':480,'Name':'T6_Start','Number':399,'Width':800})}<ObjectList>{evx('ActivateScreen',[('Screen name',('String','Screen_1'),''),('Object number',('Int32','0'),'')],'Loaded')}</ObjectList></Hmi.Screen.Screen></Document>''')
open('plan_hmitest6.txt','w').write('# Teste 6 (tudo desfeito)\nBEGIN\nKEEPGOING\nHMICONN\nHMIIMPORT tagtable|hmit/T_Tags.xml\n'+'\n'.join(plan)+'\nHMIEXPORT hmitest6\nENDTEST\n')
print(len(plan))
