import itertools
from xml.sax.saxutils import escape
_id=itertools.count(1)
def nid(): return format(next(_id),'X')
def ml(comp, text):
    return f'<MultilingualText ID="{nid()}" CompositionName="{comp}"><ObjectList><MultilingualTextItem ID="{nid()}" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{escape("<body><p>"+text+"</p></body>")}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
def attrs(d): return '<AttributeList>'+''.join(f'<{k}>{v}</{k}>' for k,v in d.items())+'</AttributeList>' if d else ''
def obj(typ, comp, d=None, children='', links='', agg=False):
    rel=f'AggregationName="{comp}"' if agg else f'CompositionName="{comp}"'
    return f'<{typ} ID="{nid()}" {rel}>{attrs(d)}'+(f'<LinkList>{links}</LinkList>' if links else '')+(f'<ObjectList>{children}</ObjectList>' if children else '')+f'</{typ}>'
def item(typ, d, objs='', links=''): return obj('Hmi.Screen.'+typ,'ScreenItems',d,objs,links)
def screen(name, num, items):
    a={'BackColor':'182, 182, 182','Height':480,'Name':name,'Number':num,'Width':800}
    return f'''<?xml version="1.0" encoding="utf-8"?>
<Document><Engineering version="V21" />
<Hmi.Screen.Screen ID="0">{attrs(a)}<ObjectList>{obj("Hmi.Screen.ScreenLayer","Layers",{"Index":0},''.join(items))}</ObjectList></Hmi.Screen.Screen></Document>'''
plan=[]
def w(fn, txt, kind='screen'):
    open('hmit4/'+fn,'w',encoding='utf-8').write(txt); plan.append(f'HMIIMPORT {kind}|hmit4/{fn}')
B=lambda n,l,t,wd=120,h=40: {'ObjectName':n,'Left':l,'Top':t,'Width':wd,'Height':h}
TAG=lambda n,el='Tag': f'<{el} TargetID="@OpenLink"><Name>{n}</Name></{el}>'
num=[110]
def scr(fn, items):
    num[0]+=1; w(fn, screen('T4_'+fn.split('.')[0], num[0], items))
IOA={**B('IO1',10,50,120,30),'Mode':'Output','FormatPattern':'s9999.9'}
scr('IO_Agg.xml',[item('IOField',IOA,obj('Hmi.Dynamic.TagConnectionDynamic','ProcessValue',{'Indirect':'false'},links=TAG('T_PV_Nivel'),agg=True))])
scr('IO_Link.xml',[item('IOField',IOA,links=TAG('T_PV_Nivel','ProcessValue'))])
# events with aggregation
def fle(fn, params):  # params list of (name,value) or (name,'@tag:x')
    ps=''
    for pn,pv in params:
        if pv.startswith('@tag:'): ps+=obj('Hmi.Event.FunctionListEntryParameter','Parameters',{'Name':pn},links=TAG(pv[5:]))
        else: ps+=obj('Hmi.Event.FunctionListEntryParameter','Parameters',{'Name':pn,'Value':pv})
    return obj('Hmi.Event.FunctionListEntry','FunctionListEntries',{'Name':fn},ps)
ev=lambda en, entries, agg=True, hcomp='EventHandler': obj('Hmi.Event.Event','Events',{'Name':en},obj('Hmi.Event.FunctionListEventHandler',hcomp,None,entries,agg=agg))
scr('EV_AggNav.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+ev('Click',fle('ActivateScreen',[('Screen name','Screen_1'),('Object number','0')])))])
scr('EV_CompNav.xml',[item('Button',B('BtnN',10,100),ml('TextOff','Nav')+ev('Click',fle('ActivateScreen',[('Screen name','Screen_1'),('Object number','0')]),agg=False))])
scr('EV_AggBit.xml',[item('Button',B('BtnB',10,100),ml('TextOff','Liga')+ev('Press',fle('SetBit',[('Tag','@tag:T_Cmd_Bomba')])))])
scr('EV_AggEmpty.xml',[item('Button',B('BtnE',10,100),ml('TextOff','E')+ev('Click',''))])
# animations
scr('AN_SB.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',None,links=TAG('T_Cmd_Bomba')))])
scr('AN_SB2.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations',None,links=TAG('T_Cmd_Bomba','SingleBitTag')))])
scr('AN_RG.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.RangeAppearanceAnimation','Animations',None,links=TAG('T_Cmd_Bomba')))])
scr('AN_SBnone.xml',[item('Circle',{**B('LampA',200,60,30,30),'Radius':15},obj('Hmi.Dynamic.SingleBitAppearanceAnimation','Animations'))])
# alarm view basic
scr('AVB.xml',[item('AlarmViewBasic',B('AV1',0,100,800,300))])
open('plan_hmitest4.txt','w').write('# Teste 4 (tudo desfeito)\nEOMINFO hmi\nEOMINFO hmirt\nEOMINFO screen:Screen_1\nBEGIN\nKEEPGOING\nHMICONN\nHMIIMPORT tagtable|hmit/T_Tags.xml\n'+'\n'.join(plan)+'\nEOMINFO hmi/DiscreteAlarms\nEOMINFO hmi/DeviceSettings\nEOMINFO hmi/ScreenSettings\nEOMINFO hmi/AlarmClasses\nEOMINFO hmi/TagFolder/TagTables{Name=T_Tags}/Tags[0]\nHMIEXPORT hmitest4\nENDTEST\n')
print(len(plan))
