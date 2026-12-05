# Alarmes discretos da IHM (para importar no editor "HMI alarms" do HMI_1: aba Discrete alarms -> Import)
import openpyxl, csv
AL = [
 ('Alarmes_W1',0,'Emergência acionada (relé de segurança RS1 / %I1.4 = 0)','Errors'),
 ('Alarmes_W1',1,'Nível alto no TQ-02 (LSH101)','Errors'),
 ('Alarmes_W1',2,'Nível baixo no reservatório TQ-00 (LSL105)','Errors'),
 ('Alarmes_W1',3,'Contraseco da bomba B1 (FSL102)','Errors'),
 ('Alarmes_W1',4,'Pressão alta no TQ-01 (PSH103)','Errors'),
 ('Alarmes_W1',5,'Temperatura alta no TQ-01 (TSH104)','Errors'),
 ('Alarmes_W1',6,'Nível baixo no TQ-01 (LSL104)','Errors'),
 ('Alarmes_W1',7,'Falha do inversor FY102 (PROFIBUS ou contato)','Errors'),
 ('Alarmes_W1',8,'Falha do inversor FY105 (PROFIBUS ou contato)','Errors'),
 ('Alarmes_W1',9,'Inversor FY102 sem comunicação PROFIBUS','Errors'),
 ('Alarmes_W1',10,'Inversor FY105 sem comunicação PROFIBUS','Errors'),
 ('Alarmes_W1',11,'VPT11 nível com status ruim: malha de nível bloqueada','Warnings'),
 ('Alarmes_W1',12,'VPT11 pressão com status ruim: malha de pressão bloqueada','Warnings'),
 ('Alarmes_W1',13,'VPT10 vazão com status ruim: malhas de vazão bloqueadas','Warnings'),
 ('Alarmes_W1',14,'VTT10 temperatura com status ruim: malha de temperatura bloqueada','Warnings'),
 ('Alarmes_W1',15,'Readback da válvula VVP10 com status ruim','Warnings'),
 ('Alarmes_W2',0,'Mais de uma malha pedida para a bomba: nenhuma roda','Warnings'),
 ('Alarmes_W2',1,'Seletora S1..S4 precisa voltar a 0 para religar','Warnings'),
 # 05/12/2026: bits 2..11 de Alarmes_W2 (FC6 seção 9; DB_OP.Alarme e DB_IHM.Alarme 92.2..92.5)
 ('Alarmes_W2',2,'OP em pausa: a etapa passou do tempo-limite','Warnings'),
 ('Alarmes_W2',3,'OP em pausa: veja o motivo na tela Produção e dê Iniciar/Retomar','Warnings'),
 ('Alarmes_W2',4,'OP em pausa: instrumento PA da etapa com status ruim','Warnings'),
 ('Alarmes_W2',5,'TQ-02 sem produto na etapa aguardar (LSL101)','Warnings'),
 ('Alarmes_W2',6,'Bomba B1 comandada e o inversor FY102 não gira: Reset falhas','Errors'),
 ('Alarmes_W2',7,'Ventilador M1 comandado e o inversor FY105 não gira: Reset falhas','Errors'),
 ('Alarmes_W2',8,'Aquecedor em manual desligado pelo tempo máximo','Warnings'),
 ('Alarmes_W2',9,'Temperatura do TQ-01 acima do limite do aquecedor (68 °C): aquecedor bloqueado','Warnings'),
 ('Alarmes_W2',10,'Aquecimento implausível: potência alta e a temperatura não sobe (OP em pausa)','Warnings'),
 ('Alarmes_W2',11,'OP em pausa: passou do tempo máximo da OP','Warnings'),
]
hdr = ['ID','Name','Alarm text [en-US], Alarm text','FieldInfo [Alarm text]','Class','Trigger tag','Trigger bit',
       'Acknowledgement tag','Acknowledgement bit','PLC acknowledgement tag','PLC acknowledgement bit','Group','Report','Info text [en-US], Info text']
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'DiscreteAlarms'; ws.append(hdr)
rows=[]
for i,(tag,bit,txt,cls) in enumerate(AL, start=1):
    r=[i,f'Alarme_{i:02d}',txt,'',cls,tag,bit,'<No value>',0,'<No value>',0,'<No value>','False','']
    ws.append(r); rows.append(r)
for c,wd in zip('ABCDEFGHIJKLMN',[5,12,70,10,10,14,10,16,8,16,8,12,8,20]): ws.column_dimensions[c].width=wd
wb.save('hmi/IHM_Alarmes_Discretos.xlsx')
# Só os novos (19..28), para quem já importou os 18 primeiros
wb2 = openpyxl.Workbook(); ws2 = wb2.active; ws2.title = 'DiscreteAlarms'; ws2.append(hdr)
for r in rows[18:]: ws2.append(r)
for c,wd in zip('ABCDEFGHIJKLMN',[5,12,70,10,10,14,10,16,8,16,8,12,8,20]): ws2.column_dimensions[c].width=wd
wb2.save('hmi/IHM_Alarmes_Discretos_novos_19a28.xlsx')
with open('hmi/IHM_Alarmes_Discretos.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(hdr); w.writerows(rows)
print(len(AL))
