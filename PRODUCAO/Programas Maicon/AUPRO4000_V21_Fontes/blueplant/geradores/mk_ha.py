import json
A='Bancada/Alarmes/'
crit=[('Emergencia','Emergência acionada',10),('LSH101_Nivel_Alto_TQ02','LSH-101: nível alto no TQ-02',8),('LSL105_Nivel_Baixo_Reserv','LSL-105: nível baixo no reservatório',8),
 ('FSL102_Contraseco','FSL-102: contrasseco da bomba B1',9),('PSH103_Pressao_Alta_TQ01','PSH-103: pressão alta no TQ-01',9),('TSH104_Temp_Alta_TQ01','TSH-104: temperatura alta no TQ-01',9),
 ('FY102_Falha','FY102: falha do inversor da bomba B1',8),('FY105_Falha','FY105: falha do inversor do arrefecimento M1',8),
 ('FY102_Sem_Comunicacao','FY102: inversor sem comunicação PROFIBUS',7),('FY105_Sem_Comunicacao','FY105: inversor sem comunicação PROFIBUS',7)]
warn=[('LSL104_Nivel_Baixo_TQ01','LSL-104: nível baixo no TQ-01',6),('Inst_Nivel_Ruim','LIT-101 (VPT10 nível) com status ruim: malha de nível bloqueada',5),
 ('Inst_Pressao_Ruim','PIT-103 (VPT11 pressão) com status ruim: malha de pressão bloqueada',5),('Inst_Vazao_Ruim','FIT-102 (VPT10 vazão) com status ruim: malhas de vazão bloqueadas',5),
 ('Inst_Temp_Ruim','TIT-104 (VTT10) com status ruim: malha de temperatura bloqueada',5),('Inst_Valvula_Ruim','FV-102 (VVP10) com leitura de posição ruim',5),
 ('Conflito_PID_Bomba','Mais de uma malha pedida para a bomba B1: nenhuma roda',5),('Rearme_Seletora','Seletora S1..S4 precisa voltar a 0 (rearme)',3),
 ('Timeout_Etapa','Tempo-limite de etapa da OP estourado',5),('OP_Em_Pausa','OP em pausa',3)]
items=[]
for n,m,p in crit: items.append(dict(TagName=A+n,Condition='Equal',Limit='1',Group='Falhas',Priority=p,Message=m))
for n,m,p in warn: items.append(dict(TagName=A+n,Condition='Equal',Limit='1',Group='Avisos',Priority=p,Message=m))
items+= [dict(TagName='Bancada/Com/ComunicacaoOK',Condition='Equal',Limit='0',Group='Falhas',Priority=10,Message='Sem comunicação com o CLP (vida do CLP parada ou DB30 inacessível)'),
 dict(TagName='Bancada/Alarmes/Alarme_MES',Condition='GreaterThan',Limit='0',Group='Avisos',Priority=4,Message='Alarme publicado ao MES: código {Tag.Bancada/Alarmes/Alarme_MES}'),
 dict(TagName='Bancada/Status/Retorno_SP_Fora_Da_Faixa',Condition='Equal',Limit='1',Group='Avisos',Priority=2,Message='Setpoint enviado pelo supervisório recusado pelo CLP (fora da faixa)'),
 dict(TagName='Bancada/Status/Retorno_Cmd_Recusado_Local',Condition='Equal',Limit='1',Group='Avisos',Priority=2,Message='Comando recusado: IHM em "Somente local"'),
 dict(TagName='Bancada/Status/Retorno_Cmd_Recusado_Auto',Condition='Equal',Limit='1',Group='Avisos',Priority=2,Message='Comando manual recusado: bancada em modo automático')]
json.dump(items,open('alarms.json','w',encoding='utf-8'),ensure_ascii=False)
H=['Bancada/Processo/'+x for x in ['PV_Nivel_TQ02','PV_Pressao_TQ01','PV_Vazao','PV_Temp_TQ01','PV_Pos_Valvula','MV_Bomba','MV_Aquecedor','MV_Valvula','MV_Arrefecimento',
   'TE_TQ02','TE_Reservatorio','SP_Ativo_Nivel','SP_Ativo_Pressao','SP_Ativo_Vazao','SP_Ativo_Temp']]
H+=['Bancada/FY102/Vel','Bancada/FY105/Vel','Bancada/IOLink/LT105_Nivel','Bancada/IOLink/FTIT105_Vazao','Bancada/IOLink/PTT105_Pressao',
    'Bancada/Energia/Potencia_Ativa','Bancada/Energia/Tensao','Bancada/Energia/Corrente','Bancada/Energia/Energia_Ativa']
hist={"tables":[{"table_type":"HistorianHistorianTables","data":[{"Name":"Processo","StorageLocation":"TagHistorian","Description":"Variáveis de processo da bancada (na mudança, no máximo 1 registro/s por tag; 30 dias)","SaveOnChange":True,"TimeDeadband":"1000","LifeTime":30}]},
 {"table_type":"HistorianHistorianTags","data":[dict(TagName=t,HistorianTable='Processo',DeviationDeadBandType='Absolute',DeadBand=0) for t in H]}]}
json.dump(hist,open('hist.json','w',encoding='utf-8'),ensure_ascii=False)
print(len(items),len(H))
