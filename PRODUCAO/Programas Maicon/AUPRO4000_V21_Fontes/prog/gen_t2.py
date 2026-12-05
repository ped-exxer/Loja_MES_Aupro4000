import itertools
from xml.sax.saxutils import escape
_id=itertools.count(1)
def nid(): return format(next(_id),'X')
def ml(comp, text):
    return f'<MultilingualText ID="{nid()}" CompositionName="{comp}"><ObjectList><MultilingualTextItem ID="{nid()}" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{escape(text)}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
def attrs(d): return '<AttributeList>'+''.join(f'<{k}>{v}</{k}>' for k,v in d.items())+'</AttributeList>'
def item(typ, d, objs=''):
    return f'<Hmi.Screen.{typ} ID="{nid()}" CompositionName="ScreenItems">{attrs(d)}'+(f'<ObjectList>{objs}</ObjectList>' if objs else '')+f'</Hmi.Screen.{typ}>'
def screen(name, num, items, extra_attrs=None):
    a={'BackColor':'182, 182, 182','Height':480,'Name':name,'Number':num,'Width':800}
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs(a)}<ObjectList><Hmi.Screen.ScreenLayer ID="{nid()}" CompositionName="Layers">{attrs({'Index':0})}<ObjectList>{''.join(items)}</ObjectList></Hmi.Screen.ScreenLayer></ObjectList></Hmi.Screen.Screen></Document>'''
def w(fn, txt): open('hmit2/'+fn,'w',encoding='utf-8').write(txt)
B=lambda n,l,t,wd=120,h=40: {'ObjectName':n,'Left':l,'Top':t,'Width':wd,'Height':h}
html=lambda s: '<body><p>'+s+'</p></body>'
# plain objects
w('P1.xml', screen('T_P1',91,[
  item('TextField',B('Txt1',10,10,200,30),ml('Text',html('Teste'))),
  item('Button',B('Btn0',10,60),ml('TextOff','Liga')),
  item('Circle',{**B('Lamp0',200,60,30,30),'Radius':15,'BackColor':'128, 128, 128'}),
  item('Rectangle',{**B('Rect1',300,10,100,50),'BackColor':'0, 0, 128'}),
  item('IOField',{**B('IO0',10,120,120,30),'Mode':'Output'}),
  item('SymbolicIOField',B('Sym0',150,120,120,30)),
  item('Bar',B('Bar0',300,120,40,150)),
  item('Line',{'ObjectName':'Ln0','Left':10,'Top':300,'Width':300,'Height':0}),
]))
# IO with tag dynamic
io_dyn=f'<Hmi.Dynamic.TagConnectionDynamic ID="{nid()}" CompositionName="Dynamics">{attrs({"Indirect":"false","PropertyName":"ProcessValue"})}<LinkList><Tag TargetID="@OpenLink"><Name>T_PV_Nivel</Name></Tag></LinkList></Hmi.Dynamic.TagConnectionDynamic>'
w('IO1.xml', screen('T_IO1',92,[item('IOField',{**B('IO1',10,50,120,30),'Mode':'Output','FormatPattern':'s9999.9'},io_dyn)]))
# event variant 1: EventHandler > SystemFunction(FunctionList) > ValueParameter
ev1=f'<Hmi.Event.EventHandler ID="{nid()}" CompositionName="EventHandlers">{attrs({"EventType":"Click"})}<ObjectList><Hmi.Dynamic.SystemFunction ID="{nid()}" CompositionName="FunctionList">{attrs({"Name":"ActivateScreen"})}<ObjectList><Hmi.Dynamic.ValueParameter ID="{nid()}" CompositionName="Parameters">{attrs({"Name":"Screen name","Value":"T_P1"})}</Hmi.Dynamic.ValueParameter><Hmi.Dynamic.ValueParameter ID="{nid()}" CompositionName="Parameters">{attrs({"Name":"Object number","Value":"0"})}</Hmi.Dynamic.ValueParameter></ObjectList></Hmi.Dynamic.SystemFunction></ObjectList></Hmi.Event.EventHandler>'
w('E1.xml', screen('T_E1',93,[item('Button',B('BtnE1',10,100),ml('TextOff','Nav')+ev1)]))
# event variant 2: EventHandler > FunctionList > SystemFunction(FunctionListItems)
ev2=f'<Hmi.Event.EventHandler ID="{nid()}" CompositionName="EventHandlers">{attrs({"EventType":"Press"})}<ObjectList><Hmi.Dynamic.FunctionList ID="{nid()}" CompositionName="FunctionList"><ObjectList><Hmi.Dynamic.SystemFunction ID="{nid()}" CompositionName="FunctionListItems">{attrs({"Name":"InvertBit"})}<ObjectList><Hmi.Dynamic.TagParameter ID="{nid()}" CompositionName="Parameters">{attrs({"Name":"Tag"})}<LinkList><Tag TargetID="@OpenLink"><Name>T_Cmd_Bomba</Name></Tag></LinkList></Hmi.Dynamic.TagParameter></ObjectList></Hmi.Dynamic.SystemFunction></ObjectList></Hmi.Dynamic.FunctionList></ObjectList></Hmi.Event.EventHandler>'
w('E2.xml', screen('T_E2',94,[item('Button',B('BtnE2',10,100),ml('TextOff','Liga')+ev2)]))
# event variant 3: Hmi.Event.ScreenItemEvent? use Events composition
ev3=f'<Hmi.Event.Event ID="{nid()}" CompositionName="Events">{attrs({"EventType":"Click"})}</Hmi.Event.Event>'
w('E3.xml', screen('T_E3',95,[item('Button',B('BtnE3',10,100),ml('TextOff','Nav')+ev3)]))
# animation variants on circle
an1=f'<Hmi.Dynamic.AppearanceAnimation ID="{nid()}" CompositionName="Animations">{attrs({"Type":"Bin"})}<LinkList><Tag TargetID="@OpenLink"><Name>T_Cmd_Bomba</Name></Tag></LinkList></Hmi.Dynamic.AppearanceAnimation>'
w('A1.xml', screen('T_A1',96,[item('Circle',{**B('LampA1',200,60,30,30),'Radius':15},an1)]))
an2=f'<Hmi.Dynamic.AnimationAppearance ID="{nid()}" CompositionName="Animations"><LinkList><Tag TargetID="@OpenLink"><Name>T_Cmd_Bomba</Name></Tag></LinkList></Hmi.Dynamic.AnimationAppearance>'
w('A2.xml', screen('T_A2',97,[item('Circle',{**B('LampA2',200,60,30,30),'Radius':15},an2)]))
# alarm view variants
w('AV1.xml', screen('T_AV1',98,[item('AlarmView',B('AV1',0,100,800,300))]))
w('AV2.xml', screen('T_AV2',99,[item('AlarmControl',B('AV2',0,100,800,300))]))
# global elements: alarm window + indicator
w('G1.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.ScreenGlobalElements ID="0">{attrs({"BackColor":"182, 182, 182","Height":480,"Width":800})}<ObjectList><Hmi.Screen.ScreenLayer ID="{nid()}" CompositionName="Layers">{attrs({'Index':0})}<ObjectList>{item('AlarmWindow',B('AlarmWindow',0,100,800,300))}{item('AlarmIndicator',B('AlarmIndicator',740,5,50,40))}</ObjectList></Hmi.Screen.ScreenLayer></ObjectList></Hmi.Screen.ScreenGlobalElements></Document>''')
# template
w('TP1.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.ScreenTemplate ID="0">{attrs({"BackColor":"182, 182, 182","Name":"T_Modelo"})}<ObjectList><Hmi.Screen.ScreenLayer ID="{nid()}" CompositionName="Layers">{attrs({'Index':0})}<ObjectList>{item('Rectangle',{**B('Hdr',0,0,800,40),'BackColor':'0, 51, 102'})}</ObjectList></Hmi.Screen.ScreenLayer></ObjectList></Hmi.Screen.ScreenTemplate></Document>''')
# screen with template link
w('ST.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs({'BackColor':'182, 182, 182','Height':480,'Name':'T_ST','Number':90,'Width':800})}<LinkList><Template TargetID="@OpenLink"><Name>T_Modelo</Name></Template></LinkList></Hmi.Screen.Screen></Document>''')
# textlist
w('TL1.xml', f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.TextGraphicList.TextList ID="0">{attrs({"ListRange":"Bit","Name":"T_TL_OnOff"})}<ObjectList>
<Hmi.TextGraphicList.TextListEntry ID="{nid()}" CompositionName="Entries">{attrs({"DefaultEntry":"false","Value":"0"})}<ObjectList>{ml('Text',html('DESLIGADO'))}</ObjectList></Hmi.TextGraphicList.TextListEntry>
<Hmi.TextGraphicList.TextListEntry ID="{nid()}" CompositionName="Entries">{attrs({"DefaultEntry":"false","Value":"1"})}<ObjectList>{ml('Text',html('LIGADO'))}</ObjectList></Hmi.TextGraphicList.TextListEntry>
</ObjectList></Hmi.TextGraphicList.TextList></Document>''')
print('ok')
