import io, sys
p = sys.argv[1]
t = io.open(p, encoding='utf-8-sig').read()
items = [
 ('Energia_V','DB_IHM.Energia.V','PM5340: tensão fase A-neutro (V)'),
 ('Energia_A','DB_IHM.Energia.A','PM5340: corrente da fase A (A)'),
 ('Energia_kW','DB_IHM.Energia.kW','PM5340: potência ativa total (kW)'),
 ('Energia_kVAR','DB_IHM.Energia.kVAR','PM5340: potência reativa total (kVAR)'),
 ('Energia_kVA','DB_IHM.Energia.kVA','PM5340: potência aparente total (kVA)'),
 ('Energia_FP','DB_IHM.Energia.FP','PM5340: fator de potência (-1..+1)'),
 ('Energia_Hz','DB_IHM.Energia.Hz','PM5340: frequência (Hz)'),
 ('Energia_kWh','DB_IHM.Energia.kWh','PM5340: energia ativa entregue (kWh)'),
 ('Energia_Comunicacao_OK','DB_IHM.Energia.Comunicacao_OK','PM5340: 1 = comunicação Modbus TCP OK'),
 ('IOL_LT105_Nivel_mm','DB_IHM.IOLink.LT105_Nivel_mm','LT105 nível do reservatório TQ-00 (mm), escala provisória'),
 ('IOL_FTIT105_Vazao_Lh','DB_IHM.IOLink.FTIT105_Vazao_Lh','FTIT105 vazão do retorno (L/h), escala provisória'),
 ('IOL_PTT105_Pressao_bar','DB_IHM.IOLink.PTT105_Pressao_bar','PTT105 pressão do TQ-01 (bar), escala provisória'),
 ('IOL_TT105a_Temp_C','DB_IHM.IOLink.TT105a_Temp_C','TT105a temperatura do reservatório (°C), escala provisória'),
 ('IOL_TT105b_Temp_C','DB_IHM.IOLink.TT105b_Temp_C','TT105b temperatura do TQ2 (°C), escala provisória'),
 ('IOL_LT105_OK','DB_IHM.IOLink.LT105_OK','LT105: 1 = dados de processo válidos'),
 ('IOL_FTIT105_OK','DB_IHM.IOLink.FTIT105_OK','FTIT105: 1 = dados de processo válidos'),
 ('IOL_PTT105_OK','DB_IHM.IOLink.PTT105_OK','PTT105: 1 = dados de processo válidos'),
 ('IOL_TT105_OK','DB_IHM.IOLink.TT105_OK','Conversor X0.4 (TT105a/b): 1 = dados de processo válidos'),
]
assert 'DB_IHM.Energia' not in t
blk = ''
idn = 450
for name, ctag, cm in items:
    i = str(idn)
    assert ('ID="%s"' % i) not in t
    blk += f'''      <Hmi.Tag.Tag ID="{i}" CompositionName="Tags">
        <AttributeList><AcquisitionTriggerMode>Visible</AcquisitionTriggerMode><AddressAccessMode>Symbolic</AddressAccessMode><Name>{name}</Name></AttributeList>
        <LinkList>
          <AcquisitionCycle TargetID="@OpenLink"><Name>500 ms</Name></AcquisitionCycle>
          <Connection TargetID="@OpenLink"><Name>HMI_Connection_1</Name></Connection>
          <ControllerTag TargetID="@OpenLink"><Name>{ctag}</Name></ControllerTag>
        </LinkList>
        <ObjectList><MultilingualText ID="{i}A" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="{i}B" CompositionName="Items"><AttributeList><Culture>en-US</Culture><Text>{cm}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText></ObjectList>
      </Hmi.Tag.Tag>
'''
    idn += 10
end = '    </ObjectList>\n  </Hmi.Tag.TagTable>'
t = t.replace('\r\n', '\n')
assert t.count(end) == 1
t = t.replace(end, blk + end)
io.open(p, 'w', encoding='utf-8', newline='\r\n').write(t)
print('added', len(items))
