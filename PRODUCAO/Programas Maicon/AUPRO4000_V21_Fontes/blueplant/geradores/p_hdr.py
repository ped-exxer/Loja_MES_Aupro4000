from ui import *
import json
E=[{"Type":"Rectangle","Left":0,"Top":0,"Width":1366,"Height":48,"FillTheme":"PanelBackground","StrokeTheme":"DefaultBorder","StrokeThickness":1,"IsWidthAlign":True}]
E.append(text(12,6,250,22,'AUPRO4000',17,bold=True,theme='TextAccentForeground'))
E.append(text(12,27,250,16,'Supervisório da bancada didática',11,theme='TextSubtleForeground'))
for i,(l,d) in enumerate([('Visão geral','MainPage'),('Malhas PID','Malhas_PID'),('Tendências','Tendencias'),('Acionamentos','Acionamentos'),('Energia','Energia'),('Alarmes','Alarmes')]):
    E.append(nav(262+i*124,7,118,34,l,d,13))
x=1014
E.append(led(x,17,'Com/ComunicacaoOK',on=GREEN,off=RED))
E.append(text(x+20,14,90,20,'CLP',13,bold=True))
E.append({**text(x+58,14,120,20,'Alarmes: {@Alarm.TotalCount}',13,bold=True),"Dynamics":[{"Type":"TextColorDynamic","LinkedValue":"@Alarm.TotalCount","ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GREEN},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":RED}]}]})
E.append({**text(x+180,14,100,20,'{'+tag('Status/ModoTexto')+'}',13,bold=True),"Dynamics":[{"Type":"TextColorDynamic","LinkedValue":tag('Status/Modo_Automatico'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":AMBER},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
E.append(text(x+282,6,70,18,'{@Client.Time}',12,bold=True))
E.append(text(x+282,25,70,18,'{@Client.Date}',10,theme='TextSubtleForeground'))
for e in E[1:]:
    if e['Left']>=1000: e['IsLeftAlign']=True
D={"Name":"Header","PanelType":"Canvas","DisplayMode":"Page","Navigate":False,"Size":"1366 x 48","OnResize":"Responsive","LockedHeight":True,"Width":1366,"Height":48,
   "Background":"theme:PanelBackground","Description":"Cabeçalho comum com navegação e estado","Elements":E}
json.dump([D],open('d_hdr.json','w',encoding='utf-8'),ensure_ascii=False)
