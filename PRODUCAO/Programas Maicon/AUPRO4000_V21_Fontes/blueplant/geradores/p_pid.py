from ui import *
import json
E=[]
BLUE='#FF2563EB'; ORANGE='#FFF97316'; PURPLE='#FF9333EA'
def loop(px,py,title,pv,pvu,sp,mv,ativo,inst,cmds,sp_entry,man_entry,pens,ymin,ymax,extra=None):
    out=panel(px,py,675,346,title)
    x=px+14; y=py+40
    out+=value(x,y,248,28,'Processo/'+pv,pvu,size=22,label='PV',lw=86); y+=32
    out+=value(x,y,248,22,'Processo/'+sp,pvu,size=15,label='SP em uso',lw=86); y+=24
    out+=value(x,y,248,22,'Processo/'+mv,'%',size=15,label='MV',lw=86); y+=24
    if extra:
        out+=value(x,y,248,22,extra[0],extra[1],size=15,label=extra[2],lw=86); y+=24
    for t,l in ativo:
        out+=ledlabel(x,y,250,'Status/'+t,l); y+=22
    out+=ledlabel(x,y,250,'Status/'+inst,'Instrumento OK',on=GREEN,off=RED); y+=26
    for row in cmds:
        for i,(lab,c,conf) in enumerate(row):
            out.append(cmd(x+i*124,y,118,30,lab,c,conf,12))
        y+=36
    lab,t,mn,mx,fmt,step,u=sp_entry
    out.append(text(x,y+6,86,20,lab,12,theme='TextSubtleForeground'))
    out.append(entry(x+86,y,110,30,t,mn,mx,fmt,step,u))
    out.append(text(x+200,y+7,60,20,f'{mn}–{mx}',11,theme='TextSubtleForeground')); y+=36
    if man_entry:
        lab,t,mn,mx,fmt,step,u=man_entry
        out.append(text(x,y+6,86,20,lab,12,theme='TextSubtleForeground'))
        out.append(entry(x+86,y,110,30,t,mn,mx,fmt,step,u))
        out.append(text(x+200,y+7,60,20,f'{mn}–{mx}',11,theme='TextSubtleForeground'))
    out.append(trend(px+275,py+36,388,300,pens,'10m',ymin,ymax))
    return out
L1=(8,8); L2=(683,8); L3=(8,358); L4=(683,358)
E+=loop(*L1,'Malha de pressão do TQ-01  (PIC-103 → B1 / FY102)','PV_Pressao_TQ01','bar','SP_Ativo_Pressao','MV_Bomba',
        [('PID_Pressao_Ativo','Malha em automático (PID ligado)')],'Inst_OK_Pressao',
        [[('Ligar malha','Liga_PID_Pressao','Ligar o PID de pressão (bomba B1)?'),('Desligar malha','Desliga_PID_Pressao',None)]],
        ('Novo SP','SP_Pressao',0,3.5,'N2','0.1','bar'),('B1 manual','SP_Bomba_Man',0,100,'N1','5','%'),
        [('Processo/PV_Pressao_TQ01','PV (bar)',BLUE,0,4),('Processo/SP_Ativo_Pressao','SP (bar)',ORANGE,0,4),('Processo/MV_Bomba','MV B1 (%)',PURPLE,0,100)],0,4)
E+=loop(*L2,'Malha de temperatura do TQ-01  (TIC-104 → aquecedor)','PV_Temp_TQ01','°C','SP_Ativo_Temp','MV_Aquecedor',
        [('PID_Temp_Ativo','Malha em automático (PID ligado)')],'Inst_OK_Temp',
        [[('Ligar malha','Liga_PID_Temp','Ligar o PID de temperatura (aquecedor)?'),('Desligar malha','Desliga_PID_Temp',None)]],
        ('Novo SP','SP_Temp',0,68,'N1','1','°C'),('Aquec. manual','SP_Aquecedor_Man',0,100,'N1','5','%'),
        [('Processo/PV_Temp_TQ01','PV (°C)',RED,0,100),('Processo/SP_Ativo_Temp','SP (°C)',ORANGE,0,100),('Processo/MV_Aquecedor','MV aquec. (%)',PURPLE,0,100)],0,100)
E+=loop(*L3,'Malhas de vazão  (FIC-102 → FV-102  /  FIC-102 → B1)','PV_Vazao','','SP_Ativo_Vazao','MV_Valvula',
        [('PID_Valvula_Ativo','PID da válvula FV-102 ligado'),('PID_Vazao_Ativo','PID de vazão na bomba B1 ligado')],'Inst_OK_Vazao',
        [[('Ligar PID FV-102','Liga_PID_Valvula','Ligar o PID de vazão na válvula FV-102?'),('Desligar PID FV-102','Desliga_PID_Valvula',None)],
         [('Ligar PID B1','Liga_PID_Vazao','Ligar o PID de vazão na bomba B1?'),('Desligar PID B1','Desliga_PID_Vazao',None)]],
        ('Novo SP','SP_Vazao',0,6000,'N1','50',''),('FV-102 man.','SP_Valvula_Man',0,100,'N1','5','%'),
        [('Processo/PV_Vazao','PV vazão',BLUE,0,6000),('Processo/SP_Ativo_Vazao','SP vazão',ORANGE,0,6000),('Processo/MV_Valvula','MV FV-102 (%)',PURPLE,0,100),('Processo/PV_Pos_Valvula','Posição FV-102 (%)','#FF10B981',0,100)],0,6000)
E+=loop(*L4,'Malha de nível do TQ-02  (LIC-101 → B1 / FY102)','PV_Nivel_TQ02','L','SP_Ativo_Nivel','MV_Bomba',
        [('PID_Nivel_Ativo','Malha em automático (PID ligado)')],'Inst_OK_Nivel',
        [[('Ligar malha','Liga_PID_Nivel','Ligar o PID de nível (bomba B1)?'),('Desligar malha','Desliga_PID_Nivel',None)]],
        ('Novo SP','SP_Nivel',0,22,'N1','0.5','L'),('B1 manual','SP_Bomba_Man',0,100,'N1','5','%'),
        [('Processo/PV_Nivel_TQ02','PV (L)',BLUE,0,22),('Processo/SP_Ativo_Nivel','SP (L)',ORANGE,0,22),('Processo/MV_Bomba','MV B1 (%)',PURPLE,0,100)],0,22)
D=page('Malhas_PID',E,desc='Malhas PID: PV, SP, MV, liga/desliga e tendência')
json.dump([D],open('d_pid.json','w',encoding='utf-8'),ensure_ascii=False)
print(len(E))
