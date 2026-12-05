# Especificacao unica dos tags do DB30 "DB_BluePlant" -> UnsTags + DevicesPoints
import json
DB=30
R=[]  # (name, tagType, desc, units, address, dataType, access, extra)
def add(n,t,d,u,a,dt,acc='Read',**k): R.append(dict(n=n,t=t,d=d,u=u,a=a,dt=dt,acc=acc,k=k))
def bit(n,byte,b,d,acc='Read'): add(n,'Digital',d,'',f'DB{DB}.DBB{byte}.{b}','Byte' if acc=='Read' else 'Bit',acc)
def real(n,off,d,u,acc='Read',fmt='N2',**k): add(n,'Double',d,u,f'DB{DB}.DBF{off}','Single',acc,Format=fmt,**k)
def int16(n,off,d,u='',acc='Read'): add(n,'Integer',d,u,f'DB{DB}.DBW{off}','Short',acc)
def word(n,off,d,acc='Read'): add(n,'Integer',d,'',f'DB{DB}.DBW{off}','Word',acc)
def dint(n,off,d,u=''): add(n,'Long',d,u,f'DB{DB}.DBDW{off}','Integer','Read')
# 4.1 cabecalho e estados
word('Bancada/Com/Assinatura',0,'Assinatura do DB30 (16#4250 = "BP")')
int16('Bancada/Com/Versao',2,'Versao do layout do DB30')
word('Bancada/Com/VidaClp',4,'Vida do CLP: +1 a cada 100 ms')
S=[(8,['Emergencia_OK','Permissao_Bomba','Permissao_Aquecedor','Bomba_FY102_Ligada','Arrefecimento_Ligado','Aquecedor_Ligado','Dreno_VY01_Aberto','Valvula_FV102_Ativa']),
   (9,['Modo_Auto_Bomba','PID_Nivel_Ativo','PID_Pressao_Ativo','PID_Vazao_Ativo','PID_Temp_Ativo','PID_Valvula_Ativo']),
   (12,['Inst_OK_Nivel','Inst_OK_Pressao','Inst_OK_Vazao','Inst_OK_Temp','Inst_OK_Valvula','LT105_OK','FTIT105_OK','PTT105_OK']),
   (13,['TT105_OK','PM5340_Comunicacao_OK','Rearme_S1','Rearme_S2','Rearme_S3','Rearme_S4','LSL101_TQ02']),
   (14,['Modo_Automatico','Producao_Habilitada','Pedido_Disponivel','MES_Comunicacao_OK','BP_Comunicacao_OK','Somente_Local','Aguarda_Confirmacao_Devolver','OP_Pausada'])]
DS={'Emergencia_OK':'Emergencia OK (botao nao acionado)','Permissao_Bomba':'Permissao para ligar a bomba B1','Permissao_Aquecedor':'Permissao para ligar o aquecedor',
 'Bomba_FY102_Ligada':'Bomba B1 (FY102) ligada (%Q0.0)','Arrefecimento_Ligado':'Arrefecimento M1 (FY105) ligado (%Q0.3)','Aquecedor_Ligado':'Aquecedor ligado (%Q0.1)',
 'Dreno_VY01_Aberto':'Dreno VY-01 aberto (%Q0.2)','Valvula_FV102_Ativa':'Valvula FV-102 ativa','Modo_Auto_Bomba':'Alguma malha comandando a B1',
 'Rearme_S1':'Seletora S1 (bomba) pede rearme','Rearme_S2':'Seletora S2 (aquecedor) pede rearme','Rearme_S3':'Seletora S3 (dreno) pede rearme','Rearme_S4':'Seletora S4 (arrefecimento) pede rearme',
 'LSL101_TQ02':'Chave de nivel LSL-101 do TQ-02 (%I0.4)','Modo_Automatico':'Bancada em modo automatico (sequencia da OP)','Producao_Habilitada':'Producao habilitada',
 'Pedido_Disponivel':'Ha pedido do MES disponivel','MES_Comunicacao_OK':'Vida do MES andando','BP_Comunicacao_OK':'CLP vendo a vida do BluePlant',
 'Somente_Local':'IHM em Somente local: comandos do BluePlant ignorados','Aguarda_Confirmacao_Devolver':'Sequencia aguardando confirmacao para devolver','OP_Pausada':'OP em pausa'}
for byte,names in S:
  for i,n in enumerate(names): bit('Bancada/Status/'+n,byte,i,DS.get(n,n.replace('_',' ')))
for byte,dr in ((10,'FY102'),(11,'FY105')):
  for i,n in enumerate(['Pronto','Operando','Falha','Alarme','Comunicacao_OK','Falha_Contato']):
    bit(f'Bancada/{dr}/{n}',byte,i,f'Inversor {dr}: {n.replace("_"," ")}')
word('Bancada/Alarmes/Alarmes_W1',16,'Palavra de alarmes 1 (bit 0 emergencia ... 15 VVP10 ruim)')
word('Bancada/Alarmes/Alarmes_W2',18,'Palavra de alarmes 2 (bit 0 conflito, 1 rearme, 2 timeout, 3 OP em pausa)')
int16('Bancada/Alarmes/Alarme_MES',20,'Codigo de alarme publicado ao MES (tabela 2.3)')
# bits individuais das palavras (Word S7 big-endian: bit 0..7 no byte+1, 8..15 no byte)
W1=['Emergencia','LSH101_Nivel_Alto_TQ02','LSL105_Nivel_Baixo_Reserv','FSL102_Contraseco','PSH103_Pressao_Alta_TQ01','TSH104_Temp_Alta_TQ01','LSL104_Nivel_Baixo_TQ01',
    'FY102_Falha','FY105_Falha','FY102_Sem_Comunicacao','FY105_Sem_Comunicacao','Inst_Nivel_Ruim','Inst_Pressao_Ruim','Inst_Vazao_Ruim','Inst_Temp_Ruim','Inst_Valvula_Ruim']
W2=['Conflito_PID_Bomba','Rearme_Seletora','Timeout_Etapa','OP_Em_Pausa']
for i,n in enumerate(W1): bit('Bancada/Alarmes/'+n,17 if i<8 else 16,i%8,f'Alarmes_W1 bit {i}')
for i,n in enumerate(W2): bit('Bancada/Alarmes/'+n,19,i,f'Alarmes_W2 bit {i}')
# 4.2 processo
real('Bancada/Processo/PV_Nivel_TQ02',24,'Nivel do TQ-02 (LIT-101)','L')
real('Bancada/Processo/PV_Pressao_TQ01',28,'Pressao do TQ-01 (PIT-103)','bar')
real('Bancada/Processo/PV_Vazao',32,'Vazao (FIT-102), unidade do VPT10','unid.VPT10')
real('Bancada/Processo/PV_Temp_TQ01',36,'Temperatura do TQ-01 (TIT-104)','°C',fmt='N1')
real('Bancada/Processo/PV_Pos_Valvula',40,'Posicao da valvula FV-102','%',fmt='N1')
real('Bancada/Processo/MV_Bomba',44,'Saida para a bomba B1','%',fmt='N1')
real('Bancada/Processo/MV_Aquecedor',48,'Saida para o aquecedor','%',fmt='N1')
real('Bancada/Processo/MV_Valvula',52,'Saida para a valvula FV-102','%',fmt='N1')
real('Bancada/Processo/MV_Arrefecimento',56,'Saida do arrefecimento','%',fmt='N1')
real('Bancada/FY102/Vel',60,'Velocidade real do inversor FY102','%',fmt='N1')
real('Bancada/FY105/Vel',64,'Velocidade real do inversor FY105','%',fmt='N1')
real('Bancada/IOLink/LT105_Nivel',68,'Nivel do reservatorio (LT-105)','mm',fmt='N0')
real('Bancada/IOLink/FTIT105_Vazao',72,'Vazao do arrefecimento (FTIT-105)','L/h',fmt='N0')
real('Bancada/IOLink/PTT105_Pressao',76,'Pressao PTT-105','bar')
real('Bancada/Processo/TE_TQ02',80,'Temperatura da agua do TQ-02','°C',fmt='N1')
real('Bancada/Processo/TE_Reservatorio',84,'Temperatura da agua do reservatorio','°C',fmt='N1')
for i,(n,u,d) in enumerate([('Tensao','V','Tensao'),('Corrente','A','Corrente'),('Potencia_Ativa','kW','Potencia ativa'),('Potencia_Reativa','kVAr','Potencia reativa'),
                            ('Potencia_Aparente','kVA','Potencia aparente'),('Fator_Potencia','','Fator de potencia'),('Frequencia','Hz','Frequencia'),('Energia_Ativa','kWh','Energia ativa')]):
  real('Bancada/Energia/'+n,88+4*i,d+' (PM5340)',u,fmt='N3' if n in('Fator_Potencia','Potencia_Ativa','Potencia_Reativa','Potencia_Aparente','Corrente') else 'N1')
real('Bancada/Processo/SP_Ativo_Nivel',120,'Setpoint em uso na malha de nivel','L')
real('Bancada/Processo/SP_Ativo_Pressao',124,'Setpoint em uso na malha de pressao','bar')
real('Bancada/Processo/SP_Ativo_Vazao',128,'Setpoint em uso nas malhas de vazao','unid.VPT10',fmt='N1')
real('Bancada/Processo/SP_Ativo_Temp',132,'Setpoint em uso na malha de temperatura','°C',fmt='N1')
dint('Bancada/OP/Numero',136,'OP em execucao')
int16('Bancada/OP/Estado',140,'Estado (0 ocioso, 1 em producao, 2 parada, 3 em falha)')
int16('Bancada/OP/Etapa',142,'Etapa (0 nenhuma, 1 pressurizar, 2 aquecer, 3 transferir, 4 aguardar, 5 devolver, 6 resfriar)')
int16('Bancada/OP/Rodada',144,'Rodada atual')
int16('Bancada/OP/Rodadas',146,'Total de rodadas')
real('Bancada/OP/SpVolume',148,'Volume pedido','L',fmt='N1')
real('Bancada/OP/SpTemperatura',152,'Temperatura pedida','°C',fmt='N1')
real('Bancada/OP/SpVazao',156,'Vazao pedida','L/min',fmt='N1')
real('Bancada/OP/SpPressao',160,'Pressao pedida','bar')
dint('Bancada/OP/Tempo_Etapa',164,'Tempo na etapa','ms')
dint('Bancada/OP/Tempo_Total',168,'Tempo total da OP','ms')
dint('Bancada/OP/Ultima_OP',172,'Ultima OP publicada')
int16('Bancada/OP/Ultima_ResultadoOp',176,'Resultado da ultima OP (1 concluida, 2 abortada)')
int16('Bancada/OP/Ultimo_Resultado_Pedido',178,'Ultimo resultado (recusa) dado ao MES')
dint('Bancada/OP/Pedido_Disponivel_Op',180,'Numero da OP disponivel no MES (0 = nenhuma)')
int16('Bancada/OP/Motivo_Parada',184,'Motivo da parada (0 nenhum, 1 intertravamento, 2 emergencia, 3 instrumento ruim, 4 timeout, 5 modo manual)')
bit('Bancada/Status/Retorno_SP_Fora_Da_Faixa',186,0,'Ultimo setpoint do BluePlant recusado (fora da faixa)')
bit('Bancada/Status/Retorno_Cmd_Recusado_Local',186,1,'Comando recusado: IHM em Somente local')
bit('Bancada/Status/Retorno_Cmd_Recusado_Auto',186,2,'Comando manual recusado: modo automatico')
# 4.3 escrita
word('Bancada/Com/VidaBP',256,'Vida do BluePlant: +1 a cada 1 s (script)',acc='Write')
C=[(258,['Liga_Bomba','Desliga_Bomba','Liga_Arrefecimento','Desliga_Arrefecimento','Liga_Aquecedor','Desliga_Aquecedor','Abre_Dreno','Fecha_Dreno']),
   (259,['Liga_Valvula_FV102','Desliga_Valvula_FV102','Reset_Falhas']),
   (260,['Liga_PID_Nivel','Desliga_PID_Nivel','Liga_PID_Pressao','Desliga_PID_Pressao','Liga_PID_Vazao','Desliga_PID_Vazao','Liga_PID_Temp','Desliga_PID_Temp']),
   (261,['Liga_PID_Valvula','Desliga_PID_Valvula']),
   (262,['Modo_Automatico','Modo_Manual','Iniciar_Retomar','Parar_Apos_Batelada','Abortar_OP','Confirma_Devolver'])]
for byte,names in C:
  for i,n in enumerate(names): bit('Bancada/Cmd/'+n,byte,i,f'Pulso de comando DB30.DBX{byte}.{i} (o CLP zera)',acc='Write')
for i,(n,u,mn,mx,d) in enumerate([('SP_Nivel','L',0,22,'Setpoint de nivel do TQ-02'),('SP_Pressao','bar',0,3.5,'Setpoint de pressao do TQ-01'),('SP_Vazao','unid.VPT10',0,6000,'Setpoint de vazao'),
     ('SP_Temp','°C',0,68,'Setpoint de temperatura do TQ-01'),('SP_Bomba_Man','%',0,100,'Velocidade manual da bomba B1'),('SP_Aquecedor_Man','%',0,100,'Potencia manual do aquecedor'),
     ('SP_Valvula_Man','%',0,100,'Abertura manual da FV-102'),('SP_Arrefecimento','%',0,100,'Velocidade do arrefecimento M1'),('SP_FV105_Abertura','%',0,100,'Abertura da FV-105')]):
  real('Bancada/SP/'+n,264+4*i,d+f' ({mn} a {mx} {u})',u,acc='ReadWrite',fmt='N2' if u=='bar' else 'N1',Min=mn,Max=mx)
# tags internos (sem ponto)
INTERNOS=[dict(Name='Bancada/Com/ComunicacaoOK',Type='Digital',Description='Comunicacao com o CLP OK (VidaClp mudando nos ultimos 5 s)'),
          dict(Name='Bancada/Com/SegundosSemVida',Type='Integer',Description='Segundos desde a ultima mudanca de VidaClp'),
          dict(Name='Bancada/Com/AssinaturaOK',Type='Digital',Description='Assinatura 16#4250 e versao 1 conferem')]
def tags():
  out=[]
  for r in R:
    t=dict(Name=r['n'],Type=r['t'],Description=r['d'])
    if r['u']: t['Units']=r['u']
    for k in ('Format','Min','Max'):
      if k in r['k']: t[k]=str(r['k'][k])
    out.append(t)
  return out+INTERNOS
def points(node='CLP_Bancada'):
  return [dict(TagName=r['n'],Node=node,Address=r['a'],DataType=r['dt'],AccessType=r['acc']) for r in R]
if __name__=='__main__':
  import sys
  json.dump(tags(),open('tags.json','w',encoding='utf-8'),ensure_ascii=False)
  json.dump(points(),open('points.json','w',encoding='utf-8'),ensure_ascii=False)
  print(len(tags()),'tags',len(points()),'points')
  # checagem de sobreposicao
  from collections import Counter
  c=Counter(r['a'] for r in R); print([a for a,v in c.items() if v>1])
