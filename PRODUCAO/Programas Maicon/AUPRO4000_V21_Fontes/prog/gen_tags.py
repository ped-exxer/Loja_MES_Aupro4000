# Gera a tabela de tags da IHM (HMI_1) ligada ao DB_IHM (acesso simbólico, conexão integrada HMI_Connection_1)
from xml.sax.saxutils import escape
CONN='HMI_Connection_1'
T=[]  # (nome IHM, caminho no CLP, comentário, ciclo)
def add(n,p,c,cyc='500 ms'): T.append((n,p,c,cyc))
cmd=[('Liga_Bomba_FY102','Liga a bomba B1 (FY102) em manual'),('Liga_Arrefecimento','Liga o arrefecimento (FY105 + FV105)'),
 ('Liga_Aquecedor','Liga o aquecedor TZ104 em manual'),('Abre_Dreno_VY01','Abre a solenoide de dreno VY01'),
 ('Valvula_FV102_Man','Válvula FV102 em manual'),('PID_Nivel','Liga a malha de nível'),('PID_Pressao','Liga a malha de pressão'),
 ('PID_Vazao','Liga a malha de vazão'),('PID_Temp','Liga a malha de temperatura'),('PID_Valvula','Liga a malha da válvula FV102'),
 ('Reset_Falhas','Reconhece as falhas dos inversores (pulso)')]
for n,c in cmd: add('Cmd_'+n,'DB_IHM.Cmd.'+n,c)
sp=[('Nivel_L','SP de nível TQ-02 (L)'),('Pressao','SP de pressão TQ-01 (bar)'),('Vazao','SP de vazão'),('Temp_C','SP de temperatura TQ-01 (°C)'),
 ('Bomba_Man_Pct','Velocidade da bomba FY102 em manual (%)'),('Aquecedor_Man_Pct','Potência do aquecedor em manual (%)'),
 ('Valvula_Man_Pct','Abertura da FV102 em manual (%)'),('Arrefecimento_Pct','Velocidade do ventilador FY105 (%)'),('FV105_Abertura_Pct','Abertura da FV105 (%)')]
for n,c in sp: add('SP_'+n,'DB_IHM.SP.'+n,c)
st=['Emergencia_OK','Permissao_Bomba','Permissao_Aquecedor','Bomba_FY102_Ligada','Arrefecimento_Ligado','Aquecedor_Ligado','Dreno_VY01_Aberto',
 'Valvula_FV102_Ativa','Modo_Auto_Bomba','PID_Nivel_Ativo','PID_Pressao_Ativo','PID_Vazao_Ativo','PID_Temp_Ativo','PID_Valvula_Ativo',
 'Inst_OK_Nivel','Inst_OK_Pressao','Inst_OK_Vazao','Inst_OK_Temp','Inst_OK_Valvula','Rearme_S1_Bomba','Rearme_S2_Aquecedor','Rearme_S3_Dreno',
 'Rearme_S4_Arrefecimento','PV_Nivel_L','PV_Pressao','PV_Vazao','PV_Temp_C','PV_Pos_Valvula_Pct','MV_Bomba_Pct','MV_Aquecedor_Pct',
 'MV_Valvula_Pct','MV_Arrefecimento_Pct']
for n in st: add('St_'+n,'DB_IHM.Status.'+n,'Status: '+n)
for inv in ('FY102','FY105'):
    for n in ['Pronto','Operando','Falha','Alarme','Comunicacao_OK','Falha_Contato','Vel_Pct']:
        add(f'{inv}_{n}',f'DB_IHM.Status.{inv}.{n}',f'Inversor {inv}: {n}')
add('Alarmes_W1','DB_IHM.Alarmes_W1','Alarmes discretos: bits 0..15','500 ms')
add('Alarmes_W2','DB_IHM.Alarmes_W2','Alarmes discretos: bits 0..1','500 ms')
def tag(i,n,p,c,cyc):
    return f'''      <Hmi.Tag.Tag ID="{i}" CompositionName="Tags">
        <AttributeList><AcquisitionTriggerMode>Visible</AcquisitionTriggerMode><AddressAccessMode>Symbolic</AddressAccessMode><Name>{n}</Name></AttributeList>
        <LinkList>
          <AcquisitionCycle TargetID="@OpenLink"><Name>{cyc}</Name></AcquisitionCycle>
          <Connection TargetID="@OpenLink"><Name>{CONN}</Name></Connection>
          <ControllerTag TargetID="@OpenLink"><Name>{p}</Name></ControllerTag>
        </LinkList>
        <ObjectList><MultilingualText ID="{i}A" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="{i}B" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{escape(c)}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText></ObjectList>
      </Hmi.Tag.Tag>'''
body='\n'.join(tag(format(k+1,'X')+'0',*t) for k,t in enumerate(T))
xml=f'''<?xml version="1.0" encoding="utf-8"?>
<Document>
  <Engineering version="V21" />
  <Hmi.Tag.TagTable ID="0">
    <AttributeList><Name>IHM_DB_IHM</Name></AttributeList>
    <ObjectList>
{body}
    </ObjectList>
  </Hmi.Tag.TagTable>
</Document>
'''
open('hmi/IHM_DB_IHM.xml','w',encoding='utf-8').write(xml)
print(len(T),'tags')
