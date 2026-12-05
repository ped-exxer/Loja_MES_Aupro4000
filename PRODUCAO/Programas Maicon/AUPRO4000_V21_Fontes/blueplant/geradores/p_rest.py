from ui import *
import json
BLUE='#FF2563EB'; ORANGE='#FFF97316'; PURPLE='#FF9333EA'; TEAL='#FF14B8A6'; PINK='#FFDB2777'; BROWN='#FF92400E'
pages=[]
# ---------------- Tendências ----------------
E=[]
E+=panel(8,8,1350,430,'Processo  (escala própria por pena; use os controles para navegar no histórico)')
E.append(trend(20,38,1326,392,[('Processo/PV_Pressao_TQ01','Pressão TQ-01 (0–4 bar)',BLUE,0,4),('Processo/PV_Temp_TQ01','Temperatura TQ-01 (0–100 °C)',RED,0,100),
    ('Processo/TE_TQ02','Temperatura TQ-02 (0–100 °C)',ORANGE,0,100),('Processo/TE_Reservatorio','Temperatura reservatório (0–100 °C)',TEAL,0,100),
    ('Processo/PV_Nivel_TQ02','Nível TQ-02 (0–22 L)',PURPLE,0,22),('Processo/PV_Vazao','Vazão FIT-102 (0–6000)',GREEN,0,6000)],'30m',0,100,nav=True))
E+=panel(8,446,1350,258,'Saídas das malhas e inversores (%)')
E.append(trend(20,476,1326,220,[('Processo/MV_Bomba','MV bomba B1',BLUE,0,100),('Processo/MV_Aquecedor','MV aquecedor',RED,0,100),('Processo/MV_Valvula','MV FV-102',PURPLE,0,100),
    ('Processo/MV_Arrefecimento','MV arrefecimento',TEAL,0,100),('FY102/Vel','Velocidade FY102',ORANGE,0,100),('FY105/Vel','Velocidade FY105',PINK,0,100)],'30m',0,100,nav=True))
pages.append(page('Tendencias',E,desc='Tendências das principais variáveis (historian tabela Processo)'))
# ---------------- Acionamentos e ajustes ----------------
E=[]
E+=panel(8,8,440,336,'Modo de operação e produção')
E.append(text(22,42,80,22,'Modo atual',12,theme='TextSubtleForeground'))
E.append({**text(110,38,200,26,'{'+tag('Status/ModoTexto')+'}',18,bold=True),"Dynamics":[{"Type":"TextColorDynamic","LinkedValue":tag('Status/Modo_Automatico'),"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":AMBER},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":GREEN}]}]})
B=[[('Modo automático','Modo_Automatico','Passar a bancada para modo AUTOMÁTICO (sequência da OP)?'),('Modo manual','Modo_Manual','Passar a bancada para modo MANUAL? Uma OP em curso entra em pausa.')],
   [('Iniciar / retomar','Iniciar_Retomar','Iniciar ou retomar a produção?'),('Parar após batelada','Parar_Apos_Batelada','Parar após a batelada atual?')],
   [('Confirmar devolução','Confirma_Devolver','Confirmar a devolução da água do TQ-02 ao reservatório?'),('Abortar OP','Abortar_OP','ABORTAR a OP em curso? A OP será registrada como abortada.')],
   [('Rearme de falhas','Reset_Falhas','Enviar rearme de falhas ao CLP?'),None]]
y=74
for row in B:
    for i,b in enumerate(row):
        if b: E.append(cmd(22+i*208,y,200,38,b[0],b[1],b[2],13,bg=('#FFFCA5A5' if b[1]=='Abortar_OP' else None)))
    y+=46
E+=ledlabel(22,262,410,'Status/Retorno_SP_Fora_Da_Faixa','Último setpoint recusado (fora da faixa)',on=AMBER)
E+=ledlabel(22,284,410,'Status/Retorno_Cmd_Recusado_Local','Comando recusado: IHM em "Somente local"',on=AMBER)
E+=ledlabel(22,306,410,'Status/Retorno_Cmd_Recusado_Auto','Comando manual recusado: modo automático',on=AMBER)
# Equipamentos
X=456; W=902
E+=panel(X,8,W,336,'Equipamentos (comando manual)')
hdr=[('Equipamento',14),('Estado',230),('Comando',300),('Ajuste manual',560),('Saída / leitura',740)]
for h,dx in hdr: E.append(text(X+dx,38,170,18,h,11,bold=True,theme='TextSubtleForeground'))
rows=[('Bomba B1 (FY102)','Bomba_FY102_Ligada','Liga_Bomba','Desliga_Bomba','Ligar a bomba B1?','SP_Bomba_Man',('Processo/MV_Bomba','%')),
      ('Aquecedor','Aquecedor_Ligado','Liga_Aquecedor','Desliga_Aquecedor','Ligar o aquecedor?','SP_Aquecedor_Man',('Processo/MV_Aquecedor','%')),
      ('Arrefecimento M1 (FY105)','Arrefecimento_Ligado','Liga_Arrefecimento','Desliga_Arrefecimento','Ligar o arrefecimento M1?','SP_Arrefecimento',('Processo/MV_Arrefecimento','%')),
      ('Válvula FV-102 (manual)','Valvula_FV102_Ativa','Liga_Valvula_FV102','Desliga_Valvula_FV102','Ativar a válvula FV-102 em manual?','SP_Valvula_Man',('Processo/PV_Pos_Valvula','%')),
      ('Dreno VY-01','Dreno_VY01_Aberto','Abre_Dreno','Fecha_Dreno','Abrir o dreno VY-01 (TQ-02 → reservatório)?',None,None),
      ('Válvula FV-105 (abertura)',None,None,None,None,'SP_FV105_Abertura',('IOLink/FTIT105_Vazao','L/h'))]
y=62
for nm,st,on,off,conf,sp,rd in rows:
    E.append(text(X+14,y+8,215,20,nm,13,bold=True))
    if st: E.append(led(X+238,y+10,'Status/'+st))
    if on:
        lo,lf=('Abrir','Fechar') if on=='Abre_Dreno' else ('Ligar','Desligar')
        E.append(cmd(X+300,y+2,120,32,lo,on,conf,13)); E.append(cmd(X+428,y+2,120,32,lf,off,None,13))
    if sp: E.append(entry(X+560,y+3,130,30,sp,0,100,'N1','5','%'))
    if rd: E+=value(X+740,y+6,150,22,rd[0],rd[1],size=15)
    y+=40
E+=ledlabel(X+14,y+10,220,'Status/Emergencia_OK','Emergência liberada',on=GREEN,off=RED)
E+=ledlabel(X+240,y+10,220,'Status/Permissao_Bomba','Permissão da bomba')
E+=ledlabel(X+470,y+10,220,'Status/Permissao_Aquecedor','Permissão do aquecedor')
# Setpoints
E+=panel(8,352,440,352,'Setpoints das malhas')
for h,dx in [('Malha',14),('SP em uso',150),('Novo SP',258),('Faixa',380)]: E.append(text(8+dx,384,120,18,h,11,bold=True,theme='TextSubtleForeground'))
y=408
for nm,a,s,mn,mx,fmt,stp,u in [('Pressão TQ-01','SP_Ativo_Pressao','SP_Pressao',0,3.5,'N2','0.1','bar'),('Temperatura TQ-01','SP_Ativo_Temp','SP_Temp',0,68,'N1','1','°C'),
                               ('Vazão','SP_Ativo_Vazao','SP_Vazao',0,6000,'N1','50',''),('Nível TQ-02','SP_Ativo_Nivel','SP_Nivel',0,22,'N1','0.5','L')]:
    E.append(text(22,y+7,130,20,nm,13,bold=True))
    E+=value(158,y+5,100,22,'Processo/'+a,u,size=14)
    E.append(entry(266,y+2,112,30,s,mn,mx,fmt,stp,u))
    E.append(text(388,y+8,56,20,f'{mn}–{mx}',11,theme='TextSubtleForeground'))
    y+=44
E.append(text(22,y+6,410,40,'Em modo automático, com OP em curso, as malhas usam os\nsetpoints da OP; o CLP devolve aqui o valor aceito.',11,theme='TextSubtleForeground'))
E.items if False else None
E[-1]["TextWrapping"]="Wrap"; E[-1]["Height"]=44
y+=56
E.append(text(22,y,200,20,'Setpoints da OP (MES)',12,bold=True,theme='TextSubtleForeground'))
E+=value(22,y+22,210,20,'OP/SpVolume','L',size=13,label='Volume',lw=90)
E+=value(230,y+22,210,20,'OP/SpTemperatura','°C',size=13,label='Temperatura',lw=90)
E+=value(22,y+44,210,20,'OP/SpVazao','L/min',size=13,label='Vazão',lw=90)
E+=value(230,y+44,210,20,'OP/SpPressao','bar',size=13,label='Pressão',lw=90)
# Inversores
E+=panel(X,352,W,352,'Inversores e seletoras')
for j,dr in enumerate(['FY102','FY105']):
    bx=X+14+j*300
    E.append(text(bx,384,280,22,f'{dr}  —  {"bomba B1" if dr=="FY102" else "arrefecimento M1"}',14,bold=True))
    E+=value(bx,410,280,24,dr+'/Vel','%',size=18,label='Velocidade',lw=100)
    for i,(t,l,on) in enumerate([('Pronto','Pronto',GREEN),('Operando','Operando',GREEN),('Comunicacao_OK','Comunicação PROFIBUS OK',GREEN),('Falha','Falha',RED),('Alarme','Alarme',AMBER),('Falha_Contato','Falha pelo contato do relé',RED)]):
        E+=ledlabel(bx,446+i*24,280,dr+'/'+t,l,on=on)
bx=X+620
E.append(text(bx,384,260,22,'Seletoras e intertravamentos',14,bold=True))
for i,(t,l,on) in enumerate([('Rearme_S1','S1 (bomba) pede rearme',AMBER),('Rearme_S2','S2 (aquecedor) pede rearme',AMBER),('Rearme_S3','S3 (dreno) pede rearme',AMBER),
                             ('Rearme_S4','S4 (arrefecimento) pede rearme',AMBER),('Somente_Local','IHM em "Somente local"',AMBER),('Modo_Auto_Bomba','Alguma malha na bomba B1',GREEN)]):
    E+=ledlabel(bx,414+i*24,268,'Status/'+t,l,on=on)
E.append(cmd(bx,594,200,38,'Rearme de falhas','Reset_Falhas','Enviar rearme de falhas ao CLP?',13))
pages.append(page('Acionamentos',E,desc='Comandos, modo, setpoints, ajustes manuais e inversores'))
# ---------------- Energia ----------------
E=[]
E+=panel(8,8,1350,272,'Energia — medidor PM5340')
E+=ledlabel(1100,14,250,'Status/PM5340_Comunicacao_OK','Comunicação Modbus OK',on=GREEN,off=RED)
tiles=[('Tensao','Tensão','V'),('Corrente','Corrente','A'),('Potencia_Ativa','Potência ativa','kW'),('Potencia_Reativa','Potência reativa','kVAr'),
       ('Potencia_Aparente','Potência aparente','kVA'),('Fator_Potencia','Fator de potência',''),('Frequencia','Frequência','Hz'),('Energia_Ativa','Energia ativa','kWh')]
for i,(t,l,u) in enumerate(tiles):
    x=20+(i%4)*334; y=44+(i//4)*114
    E.append({"Type":"Rectangle","Left":x,"Top":y,"Width":322,"Height":104,"FillTheme":"ControlBackground","StrokeTheme":"DefaultBorder","StrokeThickness":1,"RadiusX":4,"RadiusY":4})
    E.append(text(x+14,y+10,290,20,l,13,theme='TextSubtleForeground'))
    E.append(text(x+14,y+38,290,40,'{'+tag('Energia/'+t)+'}'+((' '+u) if u else ''),28,bold=True))
E+=panel(8,288,1350,416,'Tendência de potência, tensão e corrente')
E.append(trend(20,318,1326,378,[('Energia/Potencia_Ativa','Potência ativa (0–5 kW)',BLUE,0,5),('Energia/Tensao','Tensão (0–260 V)',ORANGE,0,260),('Energia/Corrente','Corrente (0–25 A)',PURPLE,0,25)],'30m',0,100,nav=True))
pages.append(page('Energia',E,desc='Grandezas elétricas do PM5340'))
# ---------------- Alarmes ----------------
E=[]
E+=panel(8,8,1350,360,'Alarmes ativos')
E.append(text(900,12,450,20,'Ativos: {@Alarm.TotalCount}    Não reconhecidos: {@Alarm.UnAckCount}',13,bold=True,align='Right'))
E.append({"Type":"AlarmViewer","Left":20,"Top":38,"Width":1326,"Height":320,"List":"OnlineAlarms","ShowRowSelectorPane":False,"GridBorderThickness":"1,1,1,1",
          "BackgroundTheme":"ControlBackground","ForegroundTheme":"TextForeground","BorderBrushTheme":"DefaultBorder"})
E+=panel(8,376,1350,328,'Histórico de alarmes (últimas 24 h)')
E.append(text(760,380,590,20,'Alarmes_W1 = {'+tag('Alarmes/Alarmes_W1')+'}   Alarmes_W2 = {'+tag('Alarmes/Alarmes_W2')+'}   Código MES = {'+tag('Alarmes/Alarme_MES')+'}',12,align='Right',theme='TextSubtleForeground'))
E.append({"Type":"AlarmViewer","Left":20,"Top":406,"Width":1326,"Height":290,"List":"AlarmHistory","StartDateTime":"{}{@Now.AddDays(-1)}","EndDateTime":"{}{@Now}","ShowRowSelectorPane":False,"GridBorderThickness":"1,1,1,1",
          "BackgroundTheme":"ControlBackground","ForegroundTheme":"TextForeground","BorderBrushTheme":"DefaultBorder"})
pages.append(page('Alarmes',E,desc='Alarmes ativos e histórico'))
for p in pages: json.dump([p],open('d_'+p['Name']+'.json','w',encoding='utf-8'),ensure_ascii=False)
print([ (p['Name'],len(p['Elements'])) for p in pages])
