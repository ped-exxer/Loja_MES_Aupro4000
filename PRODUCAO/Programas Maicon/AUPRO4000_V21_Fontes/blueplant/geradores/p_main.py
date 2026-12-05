from ui import *
import json
E=[]
# zona do processo
E+=panel(8,8,992,696,'Sinóptico do processo')
# --- tubulações primeiro (ficam atrás) ---
# reservatório -> B1
E.append(pipe([(330,600),(392,600)],flowexpr=tag('Status/Bomba_FY102_Ligada')))
# B1 -> TQ-01 (fundo)
E.append(pipe([(452,600),(560,600),(560,440)],flowexpr=tag('Status/Bomba_FY102_Ligada')))
# TQ-01 -> FV-102 -> TQ-02
E.append(pipe([(620,400),(700,400)],flowexpr=tag('Status/Valvula_FV102_Ativa')))
E.append(pipe([(744,400),(800,400),(800,250),(830,250)],flowexpr=tag('Status/Valvula_FV102_Ativa')))
# TQ-02 -> VY-01 -> reservatório (dreno)
E.append(pipe([(905,470),(905,560)],flowexpr=tag('Status/Dreno_VY01_Aberto')))
E.append(pipe([(905,604),(905,690),(200,690),(200,640)],flowexpr=tag('Status/Dreno_VY01_Aberto')))
# TQ-01 -> FV-105 -> trocador -> reservatório (arrefecimento)
E.append(pipe([(500,330),(430,330)],flowexpr=tag('Status/Arrefecimento_Ligado')))
E.append(pipe([(386,330),(330,330)],flowexpr=tag('Status/Arrefecimento_Ligado')))
E.append(pipe([(230,330),(180,330),(180,470)],flowexpr=tag('Status/Arrefecimento_Ligado')))
# --- reservatório TQ-00 ---
E.append({"Type":"Rectangle","Left":60,"Top":470,"Width":270,"Height":170,"Fill":"#FFE2E8F0","Stroke":DARK,"StrokeThickness":2,
          "Dynamics":[{"Type":"BargraphDynamic","LinkedValue":tag('IOLink/LT105_Nivel'),"MinValueLink":"0","MaxValueLink":"400","BarColor":WATER,"Orientation":"VerticalUp"}]})
E.append(text(70,476,250,20,'Reservatório TQ-00',14,bold=True,align='Center'))
E+=value(80,580,230,22,'IOLink/LT105_Nivel','mm',size=15,label='LT-105',lw=70)
E+=value(80,604,230,22,'Processo/TE_Reservatorio','°C',size=15,label='TE reserv.',lw=70)
E+=ledlabel(80,500,230,'Alarmes/LSL105_Nivel_Baixo_Reserv','LSL-105 nível baixo',on=RED)
# --- bomba B1 / FY102 ---
E.append({"Type":"Ellipse","Left":392,"Top":570,"Width":60,"Height":60,"Stroke":DARK,"StrokeThickness":2,"Fill":GRAY,
          "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":tag('Status/Bomba_FY102_Ligada')+' + 2*'+tag('FY102/Falha'),"ChangeColorItems":[
              {"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GRAY},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN},{"Type":"ChangeColorItem","ChangeLimit":2,"LimitColor":RED}]}]})
E.append({"Type":"Polygon","Left":407,"Top":585,"Width":30,"Height":30,"Points":"0,0 30,15 0,30","Stretch":"None","Fill":"#FFFFFFFF"})
E.append(text(372,632,110,20,'B1 / FY102',13,bold=True,align='Center'))
E+=value(372,652,110,20,'FY102/Vel','%',size=13,label='Vel.',lw=36)
# --- TQ-01 (pressurizado, aquecido) ---
E.append({"Type":"Rectangle","Left":500,"Top":160,"Width":120,"Height":280,"RadiusX":20,"RadiusY":20,"Fill":"#FFBAE6FD","Stroke":DARK,"StrokeThickness":2})
E.append(text(500,170,120,20,'TQ-01',15,bold=True,align='Center'))
# resistência (visível quando ligada)
E.append({"Type":"Path","Left":515,"Top":380,"Width":90,"Height":40,"Data":"M0,0 L10,20 L20,0 L30,20 L40,0 L50,20 L60,0 L70,20 L80,0 L90,20","Stroke":RED,"StrokeThickness":3,"Fill":"#00000000",
          "Dynamics":[{"Type":"VisibilityDynamic","VisibleLink":tag('Status/Aquecedor_Ligado')}]})
E+=ledlabel(510,350,110,'Status/Aquecedor_Ligado','Aquecedor',on=RED)
# instrumentos do TQ-01
E+=panel(640,150,150,150)
E+=value(650,158,135,22,'Processo/PV_Pressao_TQ01','bar',size=16,label='PIT-103',lw=60)
E+=value(650,184,135,22,'Processo/PV_Temp_TQ01','°C',size=16,label='TIT-104',lw=60)
E+=ledlabel(650,212,135,'Alarmes/PSH103_Pressao_Alta_TQ01','PSH-103',on=RED)
E+=ledlabel(650,234,135,'Alarmes/TSH104_Temp_Alta_TQ01','TSH-104',on=RED)
E+=ledlabel(650,256,135,'Alarmes/LSL104_Nivel_Baixo_TQ01','LSL-104',on=AMBER)
# --- FV-102 (válvula de controle) ---
E.append({"Type":"Polygon","Left":700,"Top":385,"Width":44,"Height":30,"Points":"0,0 44,30 44,0 0,30","Stretch":"None","Stroke":DARK,"StrokeThickness":2,"Fill":GRAY,
          "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":tag('Status/Valvula_FV102_Ativa'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GRAY},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
E.append({"Type":"Rectangle","Left":719,"Top":362,"Width":6,"Height":24,"Fill":DARK})
E.append({"Type":"Rectangle","Left":708,"Top":352,"Width":28,"Height":12,"Fill":DARK})
E.append(text(680,420,110,20,'FV-102',13,bold=True,align='Center'))
E+=value(660,440,140,20,'Processo/PV_Pos_Valvula','%',size=13,label='Posição',lw=56)
E+=value(660,462,140,20,'Processo/PV_Vazao','',size=13,label='FIT-102',lw=56)
# --- TQ-02 ---
E.append({"Type":"Rectangle","Left":830,"Top":200,"Width":150,"Height":270,"Fill":"#FFE2E8F0","Stroke":DARK,"StrokeThickness":2,
          "Dynamics":[{"Type":"BargraphDynamic","LinkedValue":tag('Processo/PV_Nivel_TQ02'),"MinValueLink":"0","MaxValueLink":"22","BarColor":WATER,"Orientation":"VerticalUp"}]})
E.append(text(830,208,150,20,'TQ-02',15,bold=True,align='Center'))
E+=value(840,236,135,22,'Processo/PV_Nivel_TQ02','L',size=16,label='LIT-101',lw=58)
E+=value(840,262,135,22,'Processo/TE_TQ02','°C',size=16,label='TE TQ-02',lw=58)
E+=ledlabel(840,290,135,'Alarmes/LSH101_Nivel_Alto_TQ02','LSH-101',on=RED)
E+=ledlabel(840,312,135,'Status/LSL101_TQ02','LSL-101',on=AMBER)
# --- VY-01 (dreno) ---
E.append({"Type":"Polygon","Left":890,"Top":560,"Width":30,"Height":44,"Points":"0,0 30,0 0,44 30,44","Stretch":"None","Stroke":DARK,"StrokeThickness":2,"Fill":GRAY,
          "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":tag('Status/Dreno_VY01_Aberto'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GRAY},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
E.append(text(926,572,70,20,'VY-01',13,bold=True))
# --- FV-105 e trocador com M1/FY105 ---
E.append({"Type":"Polygon","Left":386,"Top":315,"Width":44,"Height":30,"Points":"0,0 44,30 44,0 0,30","Stretch":"None","Stroke":DARK,"StrokeThickness":2,"Fill":GRAY,
          "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":tag('Status/Arrefecimento_Ligado'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GRAY},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
E.append(text(368,348,80,20,'FV-105',13,bold=True,align='Center'))
E.append({"Type":"Rectangle","Left":230,"Top":305,"Width":100,"Height":50,"Fill":"#FFE2E8F0","Stroke":DARK,"StrokeThickness":2})
E.append({"Type":"Path","Left":238,"Top":318,"Width":84,"Height":24,"Data":"M0,12 L12,0 L24,24 L36,0 L48,24 L60,0 L72,24 L84,12","Stroke":WATER,"StrokeThickness":2,"Fill":"#00000000"})
E.append(text(230,358,100,20,'Trocador',12,align='Center',theme='TextSubtleForeground'))
E.append({"Type":"Ellipse","Left":255,"Top":235,"Width":50,"Height":50,"Stroke":DARK,"StrokeThickness":2,"Fill":GRAY,
          "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":tag('Status/Arrefecimento_Ligado')+' + 2*'+tag('FY105/Falha'),"ChangeColorItems":[
              {"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GRAY},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN},{"Type":"ChangeColorItem","ChangeLimit":2,"LimitColor":RED}]}]})
E.append({"Type":"Path","Left":265,"Top":245,"Width":30,"Height":30,"Data":"M15,15 L15,0 M15,15 L28,22 M15,15 L2,22","Stroke":"#FFFFFFFF","StrokeThickness":3,"Fill":"#00000000"})
E.append(text(200,196,160,20,'M1 / FY105',13,bold=True,align='Center'))
E+=value(200,216,160,20,'FY105/Vel','%',size=13,label='Vel.',lw=36)
E+=value(60,390,160,20,'IOLink/FTIT105_Vazao','L/h',size=13,label='FTIT-105',lw=62)
E+=value(60,412,160,20,'IOLink/PTT105_Pressao','bar',size=13,label='PTT-105',lw=62)
# legenda
E+=panel(20,40,330,120)
E.append(text(32,46,300,18,'Legenda',12,bold=True,theme='TextSubtleForeground'))
E+=[{"Type":"Rectangle","Left":34,"Top":72,"Width":30,"Height":6,"Fill":WATER},text(72,66,260,18,'Tubulação com fluxo',12)]
E+=[{"Type":"Rectangle","Left":34,"Top":94,"Width":30,"Height":6,"Fill":PIPE_OFF},text(72,88,260,18,'Tubulação parada',12)]
def dot(x,y,c): return {"Type":"Ellipse","Left":x,"Top":y,"Width":14,"Height":14,"Fill":c,"StrokeThickness":1,"StrokeTheme":"DefaultBorder"}
E+=[dot(36,112,GREEN),text(58,108,110,18,'Ligado / OK',12),dot(170,112,RED),text(192,108,140,18,'Alarme / falha',12)]
E+=[dot(36,134,GRAY),text(58,130,110,18,'Desligado',12),dot(170,134,AMBER),text(192,130,150,18,'Atenção',12)]
# --- coluna da direita ---
X=1010; W=348
E+=panel(X,8,W,168,'Comunicação')
E+=ledlabel(X+14,40,W-20,'Com/ComunicacaoOK','CLP 10.0.100.20 (DB30)',on=GREEN,off=RED)
E+=value(X+14,62,W-28,20,'Com/VidaClp','',size=13,label='Vida do CLP',lw=150,lsize=12)
E+=value(X+14,82,W-28,20,'Com/SegundosSemVida','s',size=13,label='Sem vida há',lw=150,lsize=12)
E+=ledlabel(X+14,104,W-20,'Com/AssinaturaOK','Assinatura e versão do DB30',on=GREEN,off=AMBER)
E+=ledlabel(X+14,126,W-20,'Status/BP_Comunicacao_OK','CLP recebe a vida do supervisório',on=GREEN,off=AMBER)
E+=ledlabel(X+14,148,W-20,'Status/MES_Comunicacao_OK','MES comunicando com o CLP',on=GREEN,off=AMBER)
E+=panel(X,184,W,214,'Modo e ordem de produção')
E.append(text(X+14,214,120,22,'Modo',12,theme='TextSubtleForeground'))
E.append({**text(X+130,210,200,26,'{'+tag('Status/ModoTexto')+'}',18,bold=True),"Dynamics":[{"Type":"TextColorDynamic","LinkedValue":tag('Status/Modo_Automatico'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":AMBER},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
E+=value(X+14,242,W-28,20,'OP/Numero','',size=14,label='OP em execução',lw=116,lsize=12)
E+=value(X+14,264,W-28,20,'OP/EstadoTexto','',size=14,label='Estado',lw=116,lsize=12)
E+=value(X+14,286,W-28,20,'OP/EtapaTexto','',size=14,label='Etapa',lw=116,lsize=12)
E.append(text(X+14,309,116,20,'Rodada',12,theme='TextSubtleForeground'))
E.append(text(X+130,308,200,20,'{'+tag('OP/Rodada')+'} de {'+tag('OP/Rodadas')+'}',14,bold=True))
E+=value(X+14,330,W-28,20,'OP/MotivoTexto','',size=14,label='Motivo parada',lw=116,lsize=12)
E+=ledlabel(X+14,354,160,'Status/Producao_Habilitada','Produção habilitada')
E+=ledlabel(X+180,354,160,'Status/OP_Pausada','OP em pausa',on=AMBER)
E+=ledlabel(X+14,374,160,'Status/Pedido_Disponivel','Pedido disponível')
E+=ledlabel(X+180,374,160,'Status/Somente_Local','Somente local',on=AMBER)
E+=panel(X,406,W,120,'Malhas PID ligadas')
for i,(t,l) in enumerate([('PID_Pressao_Ativo','Pressão (B1)'),('PID_Temp_Ativo','Temperatura'),('PID_Valvula_Ativo','Vazão (FV-102)'),('PID_Vazao_Ativo','Vazão (B1)'),('PID_Nivel_Ativo','Nível (B1)')]):
    E+=ledlabel(X+14+(i%2)*168,438+(i//2)*24,160,'Status/'+t,l)
E+=panel(X,534,W,170,'Alarmes e segurança')
E+=ledlabel(X+14,566,W-20,'Status/Emergencia_OK','Emergência liberada',on=GREEN,off=RED)
E.append(text(X+14,590,150,20,'Alarmes ativos',12,theme='TextSubtleForeground'))
E.append({**text(X+164,586,80,26,'{@Alarm.TotalCount}',20,bold=True),"Dynamics":[{"Type":"TextColorDynamic","LinkedValue":"@Alarm.TotalCount","ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":GREEN},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":RED}]}]})
E.append(text(X+14,616,150,20,'Não reconhecidos',12,theme='TextSubtleForeground'))
E.append(text(X+164,614,80,22,'{@Alarm.UnAckCount}',16,bold=True))
E.append(nav(X+14,646,150,40,'Ver alarmes','Alarmes',14))
E.append(cmd(X+180,646,154,40,'Rearme de falhas','Reset_Falhas','Enviar rearme de falhas ao CLP?',14))
D=page('MainPage',E,desc='Visão geral / sinóptico do processo AUPRO4000')
json.dump([D],open('d_main.json','w',encoding='utf-8'),ensure_ascii=False)
print(len(E))
