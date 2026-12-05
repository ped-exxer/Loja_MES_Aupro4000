import io, os, sys
S = sys.argv[1]
src = os.path.join(S, 'export_lote_antes', 'sources')
out = os.path.join(S, 'prog', 'lote')
os.makedirs(out, exist_ok=True)
def rd(p): return io.open(p, encoding='utf-8-sig').read().replace('\r\n', '\n')
def wr(name, t): io.open(os.path.join(out, name), 'w', encoding='utf-8-sig', newline='\r\n').write(t)
def rep(t, a, b):
    assert a in t, a
    return t.replace(a, b)

# ---------------- DB_IHM
t = rd(os.path.join(src, 'GlobalDB_20_DB_IHM.db'))
t = rep(t, '//  Param   : ajustes da bancada (sentido das chaves, escala do nível, escala da FV105).',
        '//  Param   : ajustes da bancada (sentido das chaves, escala do nível, escala da FV105, escala provisória dos instrumentos IO-Link).\n'
        '//  Energia : o CLP escreve (medidor PM5340 por Modbus TCP).\n'
        '//  IOLink  : o CLP escreve (instrumentos IO-Link escalados pelo FC_IOLINK_ESCALA).\n'
        '//Membros novos sempre no FIM do DB, para não mudar os endereços dos que já existem.')
t = rep(t, 'Inst_OK_Nivel : Bool;   // Status PA do VPT11 nível bom (>= 16#80)', 'Inst_OK_Nivel : Bool;   // Status PA do VPT10 nível (LIT-101) bom (>= 16#80)')
t = rep(t, 'Inst_Nivel_Ruim : Bool;   // W1.11 VPT11 nível com status ruim', 'Inst_Nivel_Ruim : Bool;   // W1.11 VPT10 nível (LIT-101) com status ruim')
t = rep(t, 'offset do nível (unidade do VPT11)', 'offset do nível (unidade do VPT10_NIVEL)')
param_add = '''         FV105_Raw_100 : Int;   // TODO: valor bruto IO-Link para FV105 aberta (20 mA). Com 0 e 0 a FV105 não recebe comando
         LT105_Raw_Min : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto (1ª palavra do PD) no início da faixa do LT105
         LT105_Raw_Max : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto no fim da faixa do LT105
         LT105_Min_mm : Real;   // Nível LT105 no início da faixa (mm)
         LT105_Max_mm : Real;   // Nível LT105 no fim da faixa (mm)
         FTIT105_Raw_Min : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto (1ª palavra do PD) no início da faixa do FTIT105
         FTIT105_Raw_Max : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto no fim da faixa do FTIT105
         FTIT105_Min_Lh : Real;   // Vazão FTIT105 no início da faixa (L/h)
         FTIT105_Max_Lh : Real;   // Vazão FTIT105 no fim da faixa (L/h)
         PTT105_Raw_Min : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto (1ª palavra do PD) no início da faixa do PTT105
         PTT105_Raw_Max : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto no fim da faixa do PTT105
         PTT105_Min_bar : Real;   // Pressão PTT105 no início da faixa (bar)
         PTT105_Max_bar : Real;   // Pressão PTT105 no fim da faixa (bar)
         TT105_Raw_Min : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto do conversor X0.4 (canais 1 e 2) no início da faixa
         TT105_Raw_Max : Int;   // PROVISÓRIO - TODO confirmar modelo ifm/IODD: valor bruto do conversor X0.4 no fim da faixa
         TT105_Min_C : Real;   // Temperatura TT105a/b no início da faixa (°C)
         TT105_Max_C : Real;   // Temperatura TT105a/b no fim da faixa (°C)
      END_STRUCT;
      Energia : Struct   // Medidor de energia PM5340 (Modbus TCP, FB_PM5340_MODBUS / DB_PM5340). O CLP escreve
         V : Real;   // Tensão fase A-neutro (V) - reg. 3028
         A : Real;   // Corrente da fase A (A) - reg. 3000
         kW : Real;   // Potência ativa total (kW) - reg. 3060
         kVAR : Real;   // Potência reativa total (kVAR) - reg. 3068
         kVA : Real;   // Potência aparente total (kVA) - reg. 3076
         FP : Real;   // Fator de potência total (-1..+1) - reg. 3084 decodificado
         Hz : Real;   // Frequência (Hz) - reg. 3110
         kWh : Real;   // Energia ativa entregue (kWh) - reg. 2700
         Comunicacao_OK : Bool;   // 1 = último ciclo de leitura do PM5340 sem erro
      END_STRUCT;
      IOLink : Struct   // Instrumentos IO-Link no AL1306 (FC_IOLINK_ESCALA). Escala PROVISÓRIA: TODO confirmar modelo ifm/IODD
         LT105_Nivel_mm : Real;   // Nível do reservatório TQ-00 (mm), IO-Link X0.1
         FTIT105_Vazao_Lh : Real;   // Vazão do retorno (L/h), IO-Link X0.2
         PTT105_Pressao_bar : Real;   // Pressão do TQ-01 (bar), IO-Link X0.3
         TT105a_Temp_C : Real;   // Temperatura do reservatório (°C), conversor IO-Link X0.4 canal 1
         TT105b_Temp_C : Real;   // Temperatura do TQ2 (°C), conversor IO-Link X0.4 canal 2
         LT105_OK : Bool;   // 1 = PD do LT105 válido (PQI bit 7)
         FTIT105_OK : Bool;   // 1 = PD do FTIT105 válido (PQI bit 7)
         PTT105_OK : Bool;   // 1 = PD do PTT105 válido (PQI bit 7)
         TT105_OK : Bool;   // 1 = PD do conversor X0.4 válido (PQI bit 7)
      END_STRUCT;
   END_STRUCT;'''
t = rep(t, '''         FV105_Raw_100 : Int;   // TODO: valor bruto IO-Link para FV105 aberta (20 mA). Com 0 e 0 a FV105 não recebe comando
      END_STRUCT;
   END_STRUCT;''', param_add)
t = rep(t, '   Param.FV105_Raw_100 := 0;\n', '''   Param.FV105_Raw_100 := 0;
   Param.LT105_Raw_Min := 0;
   Param.LT105_Raw_Max := 27648;
   Param.LT105_Min_mm := 150.0;
   Param.LT105_Max_mm := 1600.0;
   Param.FTIT105_Raw_Min := 0;
   Param.FTIT105_Raw_Max := 27648;
   Param.FTIT105_Min_Lh := 120.0;
   Param.FTIT105_Max_Lh := 6000.0;
   Param.PTT105_Raw_Min := 0;
   Param.PTT105_Raw_Max := 27648;
   Param.PTT105_Min_bar := -1.0;
   Param.PTT105_Max_bar := 6.0;
   Param.TT105_Raw_Min := 0;
   Param.TT105_Raw_Max := 27648;
   Param.TT105_Min_C := 0.0;
   Param.TT105_Max_C := 100.0;
''')
wr('DB_IHM.db', t)

# ---------------- FC2 (comments only)
t = rd(os.path.join(src, 'FC_2_FC CONV ENT.scl'))
t = rep(t, '//Nível: VPT11_NIVEL (%ID79)', '//Nível: VPT10_NIVEL (LIT-101, Vivace VPT10-PS-D2, %ID79)')
t = rep(t, '(faixa do VPT11 e volume do tanque)', '(faixa do VPT10_NIVEL e volume do tanque)')
wr('FC2_CONV_ENT.scl', t)

# ---------------- PM5340 (copied as is) + DB
for n in ('FB_PM5340_MODBUS.scl', 'DB_PM5340.db'):
    wr(n, rd(os.path.join(S, 'pm5340', n)))

# ---------------- FC_ENERGIA_PM5340
wr('FC_ENERGIA_PM5340.scl', '''FUNCTION "FC_ENERGIA_PM5340" : Void
TITLE = Medidor de energia PM5340 (Modbus TCP)
{ S7_Optimized_Access := 'TRUE' }
AUTHOR : Exxer
FAMILY : AUPRO
VERSION : 0.1
//Chama o FB_PM5340_MODBUS (instância DB_PM5340) em todo ciclo e copia as medidas para o DB_IHM.Energia.
//Medidor: Schneider PM5340, IP 10.0.100.22, porta 502, unit ID 255 (ver PM5340_LEIA-ME.md).
//Interface_HW: constante do sistema "Local~PROFINET_interface_1" (ID de hardware 64 neste projeto).
//ID_Conexao 22: único na CPU entre as conexões Open User Communication (não há outro MB_CLIENT/TSEND_C/TRCV_C no programa).

BEGIN
	REGION 1. Leitura do medidor (o MB_CLIENT precisa ser chamado em todo ciclo, fora de IF)
	    "DB_PM5340"(Habilita := TRUE,
	                Periodo_ms := 1000,
	                Interface_HW := "Local~PROFINET_interface_1",
	                ID_Conexao := 22,
	                Porta := 502);
	END_REGION

	REGION 2. Medidas para a IHM (DB_IHM.Energia)
	    // Ligação monofásica F-N: V = tensão fase A-neutro, A = corrente da fase A
	    "DB_IHM".Energia.V := "DB_PM5340".V_AN_V;
	    "DB_IHM".Energia.A := "DB_PM5340".I1_A;
	    "DB_IHM".Energia.kW := "DB_PM5340".P_kW;
	    "DB_IHM".Energia.kVAR := "DB_PM5340".Q_kVAR;
	    "DB_IHM".Energia.kVA := "DB_PM5340".S_kVA;
	    "DB_IHM".Energia.FP := "DB_PM5340".FP;
	    "DB_IHM".Energia.Hz := "DB_PM5340".Freq_Hz;
	    "DB_IHM".Energia.kWh := "DB_PM5340".Energia_kWh;
	    "DB_IHM".Energia.Comunicacao_OK := "DB_PM5340".Comunicacao_OK;
	END_REGION

END_FUNCTION
''')

# ---------------- FC_IOLINK_ESCALA
wr('FC_IOLINK_ESCALA.scl', '''FUNCTION "FC_IOLINK_ESCALA" : Void
TITLE = Escala provisória dos instrumentos IO-Link (AL1306)
{ S7_Optimized_Access := 'TRUE' }
AUTHOR : Exxer
FAMILY : AUPRO
VERSION : 0.1
//PROVISÓRIO - TODO confirmar modelo ifm/IODD de cada instrumento.
//Premissa (formato comum ifm): o valor de processo é um inteiro de 16 bits com sinal na 1ª palavra do PD
//(bytes 0-1, big-endian = palavra alta do DWord %ID). A escala é linear entre Param.<inst>_Raw_Min/Max e Min/Max
//do DB_IHM.Param (valores brutos padrão 0..27648 escolhidos só para ter um ponto de partida).
//Validade: bit 7 do PQI do mestre AL1306 (1 = dados de processo válidos) -> DB_IHM.IOLink.*_OK.
//Saídas em DB_IHM.IOLink. Com o PD inválido, o valor escalado continua sendo calculado: conferir o *_OK.

VAR_TEMP
	Raw : Int;   // valor bruto (16 bits com sinal)
END_VAR

BEGIN
	REGION 1. LT105 - nível do reservatório TQ-00 (X0.1), mm
	    // TODO confirmar modelo ifm/IODD: posição e resolução do valor no PD
	    #Raw := WORD_TO_INT(DWORD_TO_WORD(SHR(IN := "IOL_LT105_PD0", N := 16)));
	    "DB_IHM".IOLink.LT105_Nivel_mm := SCALE_X(MIN := "DB_IHM".Param.LT105_Min_mm,
	                                              VALUE := NORM_X(MIN := "DB_IHM".Param.LT105_Raw_Min, VALUE := #Raw, MAX := "DB_IHM".Param.LT105_Raw_Max),
	                                              MAX := "DB_IHM".Param.LT105_Max_mm);
	    "DB_IHM".IOLink.LT105_OK := "IOL_LT105_PQI".%X7;
	END_REGION

	REGION 2. FTIT105 - vazão do retorno (X0.2), L/h
	    // TODO confirmar modelo ifm/IODD: o FTIT105 também mede temperatura (PD1..PD3, ainda sem uso)
	    #Raw := WORD_TO_INT(DWORD_TO_WORD(SHR(IN := "IOL_FTIT105_PD0", N := 16)));
	    "DB_IHM".IOLink.FTIT105_Vazao_Lh := SCALE_X(MIN := "DB_IHM".Param.FTIT105_Min_Lh,
	                                                VALUE := NORM_X(MIN := "DB_IHM".Param.FTIT105_Raw_Min, VALUE := #Raw, MAX := "DB_IHM".Param.FTIT105_Raw_Max),
	                                                MAX := "DB_IHM".Param.FTIT105_Max_Lh);
	    "DB_IHM".IOLink.FTIT105_OK := "IOL_FTIT105_PQI".%X7;
	END_REGION

	REGION 3. PTT105 - pressão do TQ-01 (X0.3), bar
	    // TODO confirmar modelo ifm/IODD
	    #Raw := WORD_TO_INT(DWORD_TO_WORD(SHR(IN := "IOL_PTT105_PD0", N := 16)));
	    "DB_IHM".IOLink.PTT105_Pressao_bar := SCALE_X(MIN := "DB_IHM".Param.PTT105_Min_bar,
	                                                  VALUE := NORM_X(MIN := "DB_IHM".Param.PTT105_Raw_Min, VALUE := #Raw, MAX := "DB_IHM".Param.PTT105_Raw_Max),
	                                                  MAX := "DB_IHM".Param.PTT105_Max_bar);
	    "DB_IHM".IOLink.PTT105_OK := "IOL_PTT105_PQI".%X7;
	END_REGION

	REGION 4. TT105a / TT105b - temperaturas pelo conversor IO-Link (X0.4), °C
	    // TODO confirmar modelo ifm/IODD do conversor e a escala dos conversores PT100 (U1, U2)
	    #Raw := WORD_TO_INT("IOL_TT105A_CH1");
	    "DB_IHM".IOLink.TT105a_Temp_C := SCALE_X(MIN := "DB_IHM".Param.TT105_Min_C,
	                                             VALUE := NORM_X(MIN := "DB_IHM".Param.TT105_Raw_Min, VALUE := #Raw, MAX := "DB_IHM".Param.TT105_Raw_Max),
	                                             MAX := "DB_IHM".Param.TT105_Max_C);
	    #Raw := WORD_TO_INT("IOL_TT105B_CH2");
	    "DB_IHM".IOLink.TT105b_Temp_C := SCALE_X(MIN := "DB_IHM".Param.TT105_Min_C,
	                                             VALUE := NORM_X(MIN := "DB_IHM".Param.TT105_Raw_Min, VALUE := #Raw, MAX := "DB_IHM".Param.TT105_Raw_Max),
	                                             MAX := "DB_IHM".Param.TT105_Max_C);
	    "DB_IHM".IOLink.TT105_OK := "IOL_TT105_PQI".%X7;
	END_REGION

END_FUNCTION
''')

# ---------------- OB1: two new LAD networks (FC calls)
ob = rd(os.path.join(S, 'export_lote_antes', 'blocks', 'OB_1_Main.xml'))
def net(idh, call, comment, title):
    i = int(idh, 16)
    h = lambda k: format(i + k, 'X')
    return f'''      <SW.Blocks.CompileUnit ID="{h(0)}" CompositionName="CompileUnits">
        <AttributeList>
          <NetworkSource>
            <FlgNet xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v5">
              <Parts>
                <Call UId="21">
                  <CallInfo Name="{call}" BlockType="FC" />
                </Call>
              </Parts>
              <Wires>
                <Wire UId="22">
                  <Powerrail />
                  <NameCon UId="21" Name="en" />
                </Wire>
              </Wires>
            </FlgNet>
          </NetworkSource>
          <ProgrammingLanguage>LAD</ProgrammingLanguage>
        </AttributeList>
        <ObjectList>
          <MultilingualText ID="{h(1)}" CompositionName="Comment">
            <ObjectList>
              <MultilingualTextItem ID="{h(2)}" CompositionName="Items">
                <AttributeList>
                  <Culture>en-US</Culture>
                  <Text>{comment}</Text>
                </AttributeList>
              </MultilingualTextItem>
            </ObjectList>
          </MultilingualText>
          <MultilingualText ID="{h(3)}" CompositionName="Title">
            <ObjectList>
              <MultilingualTextItem ID="{h(4)}" CompositionName="Items">
                <AttributeList>
                  <Culture>en-US</Culture>
                  <Text>{title}</Text>
                </AttributeList>
              </MultilingualTextItem>
            </ObjectList>
          </MultilingualText>
        </ObjectList>
      </SW.Blocks.CompileUnit>
'''
assert 'ID="40"' not in ob and 'ID="50"' not in ob
n_iol = net('40', 'FC_IOLINK_ESCALA', 'Escala provisória do LT105, FTIT105, PTT105 e TT105a/b (mestre AL1306) para o DB_IHM.IOLink. TODO confirmar modelo ifm/IODD.', 'Instrumentos IO-Link')
n_pm = net('50', 'FC_ENERGIA_PM5340', 'Leitura do PM5340 por Modbus TCP (FB_PM5340_MODBUS / DB_PM5340) e cópia para o DB_IHM.Energia.', 'Medidor de energia PM5340')
# after network calling FC CONV ENT
k = ob.index('<CallInfo Name="FC CONV ENT"')
k = ob.index('</SW.Blocks.CompileUnit>\n', k) + len('</SW.Blocks.CompileUnit>\n')
ob = ob[:k] + n_iol + ob[k:]
# after the last network
k = ob.rindex('</SW.Blocks.CompileUnit>\n') + len('</SW.Blocks.CompileUnit>\n')
ob = ob[:k] + n_pm + ob[k:]
wr('OB1_Main.xml', ob)
print('ok')
