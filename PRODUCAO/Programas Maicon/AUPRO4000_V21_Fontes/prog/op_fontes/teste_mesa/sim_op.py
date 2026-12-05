# Modelo de mesa (Python) do FB3 FB_Sequencia_OP + FC11 FC_Comunicacao_MES + FC6 (comandos/intertravamentos) + partes
# do FC12 (vida e origem dos comandos do BluePlant), FC5, FC1 e FC10, transcrito das fontes SCL de
# prog\didatico_depois\sources (versão com as correções da revisão de 2026-12-05 e a rodada 2: N1, N3, N4, M2, M3, M7 e a
# recusa 6 "bancada em falha"), com uma planta simples e um modelo do G120 (DI0/OFF2, bloqueio de ligar, ON pelo STW1).
# Ciclo do OB1 = 50 ms (Clock_10Hz alterna a cada ciclo). Ordem do OB1: FC12, FB3, FC6, FC5, (FC2) planta, FC1, FC10, FC11.
# Não substitui o PLCSIM: serve para percorrer os casos e conferir transições, aperto de mão, intertravamentos e bloco de fim.
# Versões anteriores: v1_antes_revisao\ (antes da revisão), v2_antes_rodada2\ (antes da rodada 2).
import math

class S: pass

# comando manual em DB_IHM.Cmd -> (pulso Liga do BluePlant, pulso Desliga, nome em DB30.Interno.Origem_BP)
CMD_BP = {'Liga_Bomba_FY102': ('Liga_Bomba_FY102', 'Desliga_Bomba_FY102', 'Bomba'),
          'Liga_Arrefecimento': ('Liga_Arrefecimento', 'Desliga_Arrefecimento', 'Arrefecimento'),
          'Liga_Aquecedor': ('Liga_Aquecedor', 'Desliga_Aquecedor', 'Aquecedor'),
          'Abre_Dreno_VY01': ('Abre_Dreno_VY01', 'Fecha_Dreno_VY01', 'Dreno'),
          'Valvula_FV102_Man': ('Liga_Valvula_FV102_Man', 'Desliga_Valvula_FV102_Man', 'Valvula_Man'),
          'PID_Nivel': ('Liga_PID_Nivel', 'Desliga_PID_Nivel', 'PID_Nivel'),
          'PID_Pressao': ('Liga_PID_Pressao', 'Desliga_PID_Pressao', 'PID_Pressao'),
          'PID_Vazao': ('Liga_PID_Vazao', 'Desliga_PID_Vazao', 'PID_Vazao'),
          'PID_Temp': ('Liga_PID_Temp', 'Desliga_PID_Temp', 'PID_Temp'),
          'PID_Valvula': ('Liga_PID_Valvula', 'Desliga_PID_Valvula', 'PID_Valvula')}
CMD_MANUAIS = tuple(CMD_BP)

def novo_estado():
    g = S()
    # entradas (1 = como as chaves NA: com água fechadas). Seletoras S1..S4
    g.I = dict(EMERG=True, LSL101=False, LSH101=False, PSH103=True, TSH104=False, LSL104=True, LSL105=True, FSL102=True,
               S1=False, S2=False, S3=False, S4=False)
    g.inst_ok = dict(Pressao=True, Temp=True, Vazao=True, Nivel=True, Valvula=True)
    # inversores: falha (ZSW1.3), comunicação, e se o motor gira quando comandado (False = "comandado sem girar")
    g.fy102_falha = False; g.fy105_falha = False; g.fy102_com = True; g.fy105_com = True
    g.fy102_gira = True; g.fy105_gira = True
    g.fy102_operando = False; g.fy105_operando = False
    g.clock = False; g.first = True
    # DB_IHM
    g.cmd = dict(Modo_Automatico=False, Iniciar_Retomar=False, Parar_Apos_Batelada=False, Abortar_OP=False,
                 Reset_Falhas=False, Somente_Local=False)
    for k in CMD_MANUAIS: g.cmd[k] = False
    g.sp = dict(Aquecedor_Man_Pct=100., Bomba_Man_Pct=100., Pressao=1.5, Temp_C=28.6)
    g.st = dict(Permissao_Bomba=False, Permissao_Aquecedor=False, Rearme_S1=False, Rearme_S2=False, Rearme_S3=False,
                Rearme_S4=False, MV_Aquecedor_Pct=0.)
    g.al = dict(Emergencia=False, PSH103=False, TSH104=False, LSL104=False, FSL102=False, LSL105=False, LSH101=False,
                FY102=False, FY105=False, FY102_Com=False, FY105_Com=False, Conflito=False, Rearme=False,
                FY102_Sem_Girar=False, FY105_Sem_Girar=False, Aquecedor_Manual_Tempo=False, Temp_Max_Aquecedor=False)
    g.W2 = 0
    # memórias efetivas (Sup_Hab_*, Hab_PID_*, Reset_PID_*, SD_*)
    g.sup = dict(Bomba=False, Aquecedor=False, Solenoide=False, Ventilador=False, Valvula=False)
    g.hab = dict(Nivel=False, Pressao=False, Vazao=False, Temp=False, Valvula=False)
    g.reset_pid = dict(Nivel=True, Pressao=True, Vazao=True, Temp=True, Valvula=True)
    g.sd = dict(FY102=False, FY105=False, TZ104=False, VY01=False)
    g.sp_pressao_malha = 0.
    # DB_OP
    g.op = S()
    g.op.cmd_confirma = False
    g.op.ped = dict(Novo=False, NumeroOp=0, SpVolume=0., SpTemperatura=0., SpVazao=0., SpPressao=0.)
    g.op.req = dict(PID_Pressao=False, PID_Temp=False, PID_Valvula=False, Arrefecimento=False, Dreno=False, Usar_SP=False,
                    SP_Pressao=0., SP_Temp=0., SP_Vazao=0.)
    g.op.status = dict(Producao_Habilitada=False, Pronto_Para_Pedido=False, Pedido_Disponivel=False, MES_OK=False,
                       OP_Ativa=False, OP_Pausada=False, TQ01_Exige_Nivel=False, Passo=0, Etapa=0, Motivo_Parada=0,
                       OpExecucao=0, Rodada=0, Rodadas=0, Ultimo_Resultado_Pedido=0, Aguarda_Leitura_Fim=False,
                       Pedido_Estavel=False, Limite_Etapa_ms=0)
    g.op.alarme = dict(Timeout_Etapa=False, OP_Pausada=False, Instrumento_Ruim=False, LSL101_Sem_Produto=False,
                       Plaus_Aquecimento=False, Tempo_Max_OP=False)
    g.op.fim = dict(Publicar=False, NumeroOp=0, ResultadoOp=0, VolumeProduzido=0., TemperaturaProduto=0.,
                    TempoPressurizar=0, TempoAquecer=0, TempoTransferir=0, TempoDevolver=0, TempoResfriar=0)
    g.op.param = dict(Volume_TQ01_L=10., Banda_Pressao_bar=.1, Banda_Temp_C=.5, Banda_Reaquecer_C=2., Tempo_Estavel_s=5,
                      Tempo_Aguardar_s=10, Tempo_Escorrer_s=20, Limite_Pressurizar_s=300, Limite_Aquecer_s=3600,
                      Limite_Resfriar_s=3600, Limite_Transferir_Fator=2., Limite_Transferir_Extra_s=120,
                      Limite_Devolver_s=600, LSL101_Volume_Min_L=2., Devolver_Com_Confirmacao=False, Fator_Vazao=1.,
                      Tempo_Vida_MES_ms=5000, Faixa_Volume_Min=2., Faixa_Volume_Max=20., Faixa_Temp_Min=40.,
                      Faixa_Temp_Max=65., Faixa_Vazao_Min=1., Faixa_Vazao_Max=6., Faixa_Pressao_Min=1.5, Faixa_Pressao_Max=3.,
                      Temp_Max_Aquecedor_C=68., Tempo_Max_Aquec_Manual_s=600, Tempo_Max_Aquec_Manual_OK_s=1800,
                      Tempo_Motor_Sem_Girar_s=3, Vidas_MES_Apos_Fim=2, Tempo_Leitura_Volume_s=3, Pot_Plaus_Aquec_Pct=50.,
                      Tempo_Plaus_Aquec_s=300, DeltaT_Min_C=1., Limite_Aquecer_Por_C_s=120, Limite_Aquecer_Extra_s=300,
                      Tempo_Max_OP_s=7200, Temp_Max_Histerese_C=2., Atraso_ON_Inversor_ms=300, Espera_Pronto_Inversor_ms=2000)
    g.op.tempMaxAtiva = False
    g.op.vidaMesAnt = 0; g.op.semVidaMes = 5000; g.op.vidasDesdeFim = 2
    g.op.ped_ant = (0, 0, 0., 0., 0., 0.)
    g.op.clkFC6 = False; g.op.aquecMan = 0; g.op.sg102 = 0; g.op.sg105 = 0
    # DB MES (retentivo: casos de queda de energia copiam este dicionário)
    g.mes = dict(VidaMes=0, SeqPedido=0, NumeroOp=0, SpVolume=0., SpTemperatura=0., SpVazao=0., SpPressao=0.,
                 VidaClp=0, EcoSeq=0, Resultado=0, Estado=0, Etapa=0, OpExecucao=0, Alarme=0, OpConcluida=0, ResultadoOp=0,
                 VolumeProduzido=0., TemperaturaProduto=0., TempoPressurizar=0, TempoAquecer=0, TempoTransferir=0,
                 TempoDevolver=0, TempoResfriar=0, TemperaturaTq02=0., TemperaturaReservatorio=0.)
    g.mes_log = []   # ordem das escritas do bloco de fim
    g.clkAntFC11 = False
    # BluePlant (FC12): vida e origem dos comandos manuais
    g.bp = S(); g.bp.vida = 0; g.bp.vidaAnt = 0; g.bp.semVida = 5000; g.bp.clkAnt = False; g.bp.ok = False
    g.bp.origem = {v[2]: False for v in CMD_BP.values()}
    g.bp.pulsos = {}   # nome do pulso -> True (Liga_Aquecedor, Desliga_Aquecedor, Reset_Falhas ...)
    # FB3 static
    f = S()
    f.passo = 0; f.passoPausado = 0; f.motivo = 0; f.etapa = 0; f.clockAnt = False; f.tEtapa = 0; f.tTotal = 0
    f.estavel = 0; f.rodada = 0; f.rodadas = 0; f.alvo = 0.; f.spV = 0.; f.spT = 0.; f.spQ = 0.; f.spP = 0.
    f.tEntAq = 0.; f.plaus = 0; f.plausT0 = 0.; f.falhaPlaus = False; f.tOP = 0; f.pausaTOP = False
    # retain
    f.retOp = 0; f.retTempo = [0] * 7; f.retFinal = False; f.retVolF = 0.; f.retTempF = 0.; f.retVolM = 0.; f.retTempM = 0.
    g.fb = f
    # planta
    g.p = S(); g.p.pressao = 0.; g.p.temp = 25.; g.p.nivel = 0.; g.p.te105a = 25.; g.p.vazao = 0.
    g.aquecedor_funciona = True   # False = aquecedor queimado (plausibilidade)
    g.t_ms = 0
    # G120 (FB1 + inversor): atraso da DI0 pelo relé (ms), estado do inversor e estática do FB1
    g.fb1_antigo = False   # True = FB1 de antes da rodada 2 (manda 047F no mesmo ciclo da marcha)
    g.inv = {}
    for d in ('FY102', 'FY105'):
        v = S(); v.di0_atraso = 50; v.di0_ms = 0; v.bloqueio = True; v.gira_agora = False
        v.tA = 0; v.tE = 0; v.on = False; v.naoPronto = False; v.rp = 0; v.stw = 0x047E
        g.inv[d] = v
    g.torre_vermelho = False
    g.sp_temp_malha = 0.
    g.sensor_travado = False
    return g

# ---------------------------------------------------------------- FC12 (só vida e origem dos comandos manuais)
def fc12(g):
    b = g.bp; c = g.cmd
    borda = g.clock and not b.clkAnt; b.clkAnt = g.clock
    if g.first: b.vidaAnt = b.vida; b.semVida = 5000
    if b.vida != b.vidaAnt: b.vidaAnt = b.vida; b.semVida = 0
    elif borda and b.semVida < 5000: b.semVida += 100
    b.ok = b.semVida < 5000
    # 3.1 comando em 0 não é mais do BluePlant
    for k, (_, _, o) in CMD_BP.items():
        if not c[k]: b.origem[o] = False
    # 3.2 BluePlant fora: desliga o que ele ligou
    if not b.ok:
        for k, (_, _, o) in CMD_BP.items():
            if b.origem[o]: c[k] = False
            b.origem[o] = False
    # 4. pulsos (manuais só em modo manual; Reset_Falhas sempre)
    if b.pulsos:
        if b.ok and not c['Somente_Local']:
            if not c['Modo_Automatico']:
                for k, (lg, dg, o) in CMD_BP.items():
                    if b.pulsos.get(lg): c[k] = True; b.origem[o] = True
                    if b.pulsos.get(dg): c[k] = False; b.origem[o] = False
            if b.pulsos.get('Reset_Falhas'): c['Reset_Falhas'] = True
        b.pulsos = {}

# ---------------------------------------------------------------- FB3
def fb3(g):
    f, op, I = g.fb, g.op, g.I
    P = op.param
    borda = g.clock and not f.clockAnt; f.clockAnt = g.clock
    emergOK = I['EMERG']; modoAuto = g.cmd['Modo_Automatico']; tq02ComAgua = I['LSL101']
    resultadoFim = 0
    # 2
    if g.first:
        f.passo = 0
        if f.retOp != 0: resultadoFim = 2
    # 3
    retomar = g.cmd['Iniciar_Retomar'] and modoAuto and emergOK
    abortar = g.cmd['Abortar_OP']; confirma = op.cmd_confirma
    if retomar and f.passo != 90: op.status['Producao_Habilitada'] = True
    if g.cmd['Parar_Apos_Batelada'] or abortar or not emergOK or not modoAuto: op.status['Producao_Habilitada'] = False
    if retomar and f.passo == 90: f.falhaPlaus = False
    g.cmd['Iniciar_Retomar'] = g.cmd['Parar_Apos_Batelada'] = g.cmd['Abortar_OP'] = False; op.cmd_confirma = False
    # 4
    al = g.al
    falhaBomba = (not g.st['Permissao_Bomba']) or al['FY102'] or al['FY102_Com'] or al['FY102_Sem_Girar']
    falhaAquec = not g.st['Permissao_Aquecedor']
    falhaArref = al['FY105'] or al['FY105_Com'] or al['FY105_Sem_Girar']
    ok = g.inst_ok
    instOK = ok['Pressao'] and ok['Temp'] and ok['Vazao'] and ok['Nivel'] and ok['Valvula']
    # 4.1 plausibilidade
    if f.passo == 30 and g.st['MV_Aquecedor_Pct'] > P['Pot_Plaus_Aquec_Pct']:
        if f.plaus == 0: f.plausT0 = g.p.temp
        if g.p.temp >= f.plausT0 + P['DeltaT_Min_C']: f.plaus = 0
        elif borda: f.plaus += 100
        if f.plaus >= P['Tempo_Plaus_Aquec_s'] * 1000: f.falhaPlaus = True
    else: f.plaus = 0
    ref = f.passoPausado if f.passo == 90 else f.passo
    if ref == 10: inter = falhaBomba; ruim = not ok['Pressao']
    elif ref == 20: inter = falhaBomba; ruim = not ok['Pressao'] or not ok['Temp']
    elif ref == 30: inter = falhaBomba or falhaAquec; ruim = not ok['Pressao'] or not ok['Temp'] or f.falhaPlaus
    elif ref == 40: inter = falhaBomba or al['LSL104'] or falhaArref; ruim = not ok['Pressao'] or not ok['Temp']
    elif ref == 50: inter = falhaBomba or falhaAquec; ruim = not instOK
    else: inter = False; ruim = False
    if not emergOK: causa = 2
    elif not modoAuto: causa = 5
    elif inter: causa = 1
    elif ruim: causa = 3
    else: causa = 0
    # 5
    rodando = 10 <= f.passo <= 70
    if borda and f.passo != 0:
        f.tTotal += 100
        if rodando and f.passo != 20 and 1 <= f.etapa <= 6:
            f.tEtapa += 100; f.retTempo[f.etapa] += 100
        if rodando: f.tOP += 100
    if f.passo != 0:
        f.retVolM = g.p.nivel; f.retTempM = g.p.te105a
    # 6
    prox = f.passo; lim = 0
    if abortar and f.passo not in (0, 80, 95):
        prox = 95
    elif rodando and causa != 0:
        f.passoPausado = f.passo; f.motivo = causa; prox = 90
    else:
        p = f.passo
        def est(cond):
            if cond:
                if borda: f.estavel += 100
            else: f.estavel = 0
            return f.estavel >= P['Tempo_Estavel_s'] * 1000
        if p == 0:
            if op.ped['Novo']:
                op.ped['Novo'] = False
                f.retOp = op.ped['NumeroOp']; f.spV = op.ped['SpVolume']; f.spT = op.ped['SpTemperatura']
                f.spQ = op.ped['SpVazao']; f.spP = op.ped['SpPressao']
                f.retTempo = [0] * 7; f.tTotal = 0; f.tOP = 0; f.retFinal = False; f.retVolF = 0.; f.retTempF = 0.
                f.retVolM = g.p.nivel; f.retTempM = g.p.te105a
                f.motivo = 0; f.falhaPlaus = False; f.pausaTOP = False
                if P['Volume_TQ01_L'] > 0: f.rodadas = math.ceil(f.spV / P['Volume_TQ01_L'] - 0.0001)
                else: f.rodadas = 1
                f.rodadas = max(1, f.rodadas); f.rodada = 1
                prox = 95 if abortar else 10
        elif p == 10:
            if est(g.p.pressao >= f.spP - P['Banda_Pressao_bar']): prox = 20
            lim = P['Limite_Pressurizar_s'] * 1000
        elif p == 20:
            if g.p.temp < f.spT - P['Banda_Temp_C']: prox = 30
            elif g.p.temp > f.spT + P['Banda_Temp_C']: prox = 40
            else: prox = 50
        elif p == 30:
            if est(g.p.temp >= f.spT - P['Banda_Temp_C']): prox = 50
            dT = max(0., f.spT - f.tEntAq)
            ls = min(P['Limite_Aquecer_Por_C_s'] * dT + P['Limite_Aquecer_Extra_s'], P['Limite_Aquecer_s'])
            lim = int(round(ls * 1000))
        elif p == 40:
            if est(g.p.temp <= f.spT + P['Banda_Temp_C']): prox = 50
            lim = P['Limite_Resfriar_s'] * 1000
        elif p == 50:
            if g.p.temp < f.spT - P['Banda_Reaquecer_C']: prox = 30
            elif g.p.nivel >= f.alvo:
                if f.rodada < f.rodadas: f.rodada += 1; prox = 20
                else: prox = 60
            vol = f.alvo - (f.rodada - 1) * P['Volume_TQ01_L']
            if f.spQ > 0: lim = int(P['Limite_Transferir_Fator'] * vol / f.spQ * 60000) + P['Limite_Transferir_Extra_s'] * 1000
        elif p == 60:
            if not f.retFinal and f.tEtapa >= P['Tempo_Leitura_Volume_s'] * 1000:
                f.retVolF = g.p.nivel; f.retTempF = g.p.te105a; f.retFinal = True
            if f.retFinal:
                if P['Devolver_Com_Confirmacao']:
                    if confirma: prox = 70
                elif f.tEtapa >= P['Tempo_Aguardar_s'] * 1000: prox = 70
        elif p == 70:
            if est(not tq02ComAgua): prox = 80
            lim = P['Limite_Devolver_s'] * 1000
        elif p == 80: resultadoFim = 1; prox = 0
        elif p == 90:
            if retomar and causa == 0:
                prox = 20 if f.passoPausado in (30, 40, 50) else f.passoPausado
                f.motivo = 0
                op.status['Producao_Habilitada'] = True
                if f.pausaTOP: f.tOP = 0; f.pausaTOP = False
        elif p == 95: resultadoFim = 2; prox = 0
        else: prox = 0
        if rodando and prox == f.passo and lim > 0 and f.tEtapa >= lim:
            f.passoPausado = f.passo; f.motivo = 4; prox = 90
        if rodando and prox == f.passo and P['Tempo_Max_OP_s'] > 0 and f.tOP >= P['Tempo_Max_OP_s'] * 1000:
            f.passoPausado = f.passo; f.motivo = 4; f.pausaTOP = True; prox = 90
    if prox != f.passo:
        f.passo = prox; f.estavel = 0
        if f.passo != 90: f.tEtapa = 0
        if f.passo == 30: f.tEntAq = g.p.temp
    f.alvo = f.spV if f.rodada >= f.rodadas else f.rodada * P['Volume_TQ01_L']
    # 7
    r = op.req
    for k in ('PID_Pressao', 'PID_Temp', 'PID_Valvula', 'Arrefecimento', 'Dreno'): r[k] = False
    if f.passo in (10, 20): r['PID_Pressao'] = True
    elif f.passo == 30: r['PID_Pressao'] = r['PID_Temp'] = True
    elif f.passo == 40: r['PID_Pressao'] = r['Arrefecimento'] = True
    elif f.passo == 50: r['PID_Pressao'] = r['PID_Temp'] = r['PID_Valvula'] = True
    elif f.passo == 70: r['Dreno'] = True
    et = {0: 0, 80: 0, 95: 0, 10: 1, 30: 2, 40: 6, 50: 3, 60: 4, 70: 5}
    if f.passo in et: f.etapa = et[f.passo]
    r['Usar_SP'] = 10 <= f.passo <= 70
    r['SP_Pressao'] = f.spP; r['SP_Temp'] = f.spT; r['SP_Vazao'] = f.spQ * P['Fator_Vazao']
    # 8
    if resultadoFim != 0:
        fm = op.fim
        fm['NumeroOp'] = f.retOp; fm['ResultadoOp'] = resultadoFim
        if f.retFinal: fm['VolumeProduzido'] = f.retVolF; fm['TemperaturaProduto'] = f.retTempF
        else: fm['VolumeProduzido'] = f.retVolM; fm['TemperaturaProduto'] = f.retTempM
        fm['TempoPressurizar'] = f.retTempo[1]; fm['TempoAquecer'] = f.retTempo[2]; fm['TempoTransferir'] = f.retTempo[3]
        fm['TempoDevolver'] = f.retTempo[5]; fm['TempoResfriar'] = f.retTempo[6]; fm['Publicar'] = True
        f.retOp = 0; f.rodada = 0; f.rodadas = 0; f.motivo = 0; f.falhaPlaus = False; f.pausaTOP = False
    # 9
    s = op.status
    s['Passo'] = f.passo; s['Etapa'] = f.etapa; s['OpExecucao'] = f.retOp; s['OP_Ativa'] = f.passo != 0
    s['OP_Pausada'] = f.passo == 90; s['Motivo_Parada'] = f.motivo if f.passo == 90 else 0
    s['Rodada'] = f.rodada; s['Rodadas'] = f.rodadas; s['Limite_Etapa_ms'] = lim
    ref = f.passoPausado if f.passo == 90 else f.passo
    s['TQ01_Exige_Nivel'] = 20 <= ref <= 50
    a = op.alarme
    a['Timeout_Etapa'] = f.passo == 90 and f.motivo == 4 and not f.pausaTOP
    a['Tempo_Max_OP'] = f.passo == 90 and f.motivo == 4 and f.pausaTOP
    a['OP_Pausada'] = f.passo == 90
    a['Plaus_Aquecimento'] = f.falhaPlaus
    a['Instrumento_Ruim'] = (f.passo != 0 and ruim) or (f.passo == 0 and s['Producao_Habilitada'] and not instOK)
    a['LSL101_Sem_Produto'] = ref == 60 and f.passo != 0 and not tq02ComAgua and f.retVolF >= P['LSL101_Volume_Min_L']
    s['Pronto_Para_Pedido'] = (f.passo == 0 and modoAuto and s['Producao_Habilitada'] and not op.ped['Novo']
                               and not op.fim['Publicar'] and not s['Aguarda_Leitura_Fim'] and instOK
                               and not tq02ComAgua and not g.al['Rearme'] and not g.al['Conflito'])

# ---------------------------------------------------------------- FC6
def fc6(g):
    I, c, st, al, op = g.I, g.cmd, g.st, g.al, g.op
    P = op.param
    emerg = I['EMERG']; lsl104A = not I['LSL104']; psh = not I['PSH103']; lsl105A = not I['LSL105']; fsl = not I['FSL102']
    modoAuto = c['Modo_Automatico']
    tempOK = g.inst_ok['Temp']
    # N4: histerese (corta acima de 68, libera abaixo de 66)
    if not tempOK: op.tempMaxAtiva = False
    elif g.p.temp > P['Temp_Max_Aquecedor_C']: op.tempMaxAtiva = True
    elif g.p.temp < P['Temp_Max_Aquecedor_C'] - P['Temp_Max_Histerese_C']: op.tempMaxAtiva = False
    tempMax = op.tempMaxAtiva
    borda = g.clock and not op.clkFC6; op.clkFC6 = g.clock
    # 1.2 motor sem girar
    if c['Reset_Falhas']:
        al['FY102_Sem_Girar'] = al['FY105_Sem_Girar'] = False; op.sg102 = op.sg105 = 0
    i102, i105 = g.inv['FY102'], g.inv['FY105']
    if g.sd['FY102'] and emerg and g.fy102_com and not g.fy102_falha and not g.fy102_operando and (i102.on or i102.naoPronto):
        if borda: op.sg102 += 100
    else: op.sg102 = 0
    if op.sg102 >= P['Tempo_Motor_Sem_Girar_s'] * 1000: al['FY102_Sem_Girar'] = True
    if g.sd['FY105'] and emerg and g.fy105_com and not g.fy105_falha and not g.fy105_operando and (i105.on or i105.naoPronto):
        if borda: op.sg105 += 100
    else: op.sg105 = 0
    if op.sg105 >= P['Tempo_Motor_Sem_Girar_s'] * 1000: al['FY105_Sem_Girar'] = True
    # 1.3
    falha102 = g.fy102_falha or not g.fy102_com or al['FY102_Sem_Girar']
    falha105 = g.fy105_falha or not g.fy105_com or al['FY105_Sem_Girar']
    # 2
    permB = emerg and not I['LSH101'] and not lsl105A and not fsl and not psh
    permA = emerg and not I['TSH104'] and not lsl104A and not psh
    # 3
    if not emerg or modoAuto:
        for k in CMD_MANUAIS: c[k] = False
    if not permB:
        for k in ('Liga_Bomba_FY102', 'PID_Nivel', 'PID_Pressao', 'PID_Vazao', 'PID_Valvula'): c[k] = False
    if I['LSH101']: c['Valvula_FV102_Man'] = False   # N1: só o LSH-101 fecha a FV-102 manual
    if not permA or tempMax: c['Liga_Aquecedor'] = c['PID_Temp'] = False
    if falha102:
        for k in ('Liga_Bomba_FY102', 'PID_Nivel', 'PID_Pressao', 'PID_Vazao', 'PID_Valvula'): c[k] = False
    if falha105: c['Liga_Arrefecimento'] = False
    # 4
    if g.first:
        for n in '1234': st['Rearme_S' + n] = I['S' + n]
    def rearme(n, corte):
        if corte: st['Rearme_S' + n] = I['S' + n]
        elif not I['S' + n]: st['Rearme_S' + n] = False
    rearme('1', not permB or modoAuto or falha102); rearme('2', not permA or tempMax or modoAuto)
    rearme('3', not emerg or modoAuto); rearme('4', not emerg or modoAuto or falha105)
    # 6
    sv = {n: I['S' + n] and not st['Rearme_S' + n] for n in '1234'}
    r = op.req
    pedB = c['Liga_Bomba_FY102'] or sv['1']; pedA = c['Liga_Aquecedor'] or sv['2']
    pedD = c['Abre_Dreno_VY01'] or sv['3'] or (r['Dreno'] and modoAuto)
    pedR = c['Liga_Arrefecimento'] or sv['4'] or (r['Arrefecimento'] and modoAuto)
    s = g.sup
    s['Bomba'] = pedB and permB and not falha102; s['Aquecedor'] = pedA and permA and not tempMax
    s['Solenoide'] = pedD and emerg; s['Ventilador'] = pedR and emerg and not falha105
    s['Valvula'] = c['Valvula_FV102_Man'] and emerg and not I['LSH101']
    # 6.1 aquecedor manual
    limA = (P['Tempo_Max_Aquec_Manual_OK_s'] if tempOK else P['Tempo_Max_Aquec_Manual_s']) * 1000
    if s['Aquecedor']:
        if borda: op.aquecMan += 100
        al['Aquecedor_Manual_Tempo'] = False
    else: op.aquecMan = 0
    if s['Aquecedor'] and op.aquecMan >= limA:
        c['Liga_Aquecedor'] = False
        if I['S2']: st['Rearme_S2'] = True
        s['Aquecedor'] = False; al['Aquecedor_Manual_Tempo'] = True; op.aquecMan = 0
    if c['Reset_Falhas']: al['Aquecedor_Manual_Tempo'] = False
    ok = g.inst_ok
    pN = c['PID_Nivel']; pP = c['PID_Pressao'] or (r['PID_Pressao'] and modoAuto); pQ = c['PID_Vazao']
    pT = c['PID_Temp'] or (r['PID_Temp'] and modoAuto); pV = c['PID_Valvula'] or (r['PID_Valvula'] and modoAuto)
    conflito = (pN + pP + pQ) > 1
    h = g.hab
    h['Nivel'] = pN and permB and not falha102 and ok['Nivel'] and not conflito
    h['Pressao'] = pP and permB and not falha102 and ok['Pressao'] and not conflito
    h['Vazao'] = pQ and permB and not falha102 and ok['Vazao'] and not conflito
    h['Valvula'] = pV and permB and not falha102 and not I['LSH101'] and ok['Vazao']
    h['Temp'] = pT and permA and tempOK and not tempMax
    for k in h: g.reset_pid[k] = not h[k]
    st['Permissao_Bomba'] = permB; st['Permissao_Aquecedor'] = permA
    # 8
    al['Emergencia'] = not emerg; al['LSH101'] = I['LSH101']; al['LSL105'] = lsl105A; al['FSL102'] = fsl; al['PSH103'] = psh
    al['TSH104'] = I['TSH104']; al['LSL104'] = lsl104A; al['FY102'] = g.fy102_falha; al['FY105'] = g.fy105_falha
    al['FY102_Com'] = not g.fy102_com; al['FY105_Com'] = not g.fy105_com
    al['Conflito'] = conflito; al['Rearme'] = any(st['Rearme_S' + n] for n in '1234'); al['Temp_Max_Aquecedor'] = tempMax
    a = op.alarme
    bits = [al['Conflito'], al['Rearme'], a['Timeout_Etapa'], a['OP_Pausada'], a['Instrumento_Ruim'], a['LSL101_Sem_Produto'],
            al['FY102_Sem_Girar'], al['FY105_Sem_Girar'], al['Aquecedor_Manual_Tempo'], al['Temp_Max_Aquecedor'],
            a['Plaus_Aquecimento'], a['Tempo_Max_OP']]
    g.W2 = sum(1 << i for i, b in enumerate(bits) if b)
    # 10
    spP = r['SP_Pressao'] if (r['Usar_SP'] and modoAuto) else g.sp['Pressao']
    g.sp_pressao_malha = min(spP, P['Faixa_Pressao_Max'])
    spT = r['SP_Temp'] if (r['Usar_SP'] and modoAuto) else g.sp['Temp_C']
    g.sp_temp_malha = min(spT, P['Faixa_Temp_Max'])

# ---------------------------------------------------------------- FC5 / FC1 / FC10
def fc5_fc1_fc10(g):
    h, s, sd, I = g.hab, g.sup, g.sd, g.I
    sd['FY102'] = (s['Bomba'] or h['Nivel'] or h['Pressao'] or h['Vazao'] or h['Valvula']) and I['EMERG']
    sd['FY105'] = s['Ventilador'] and I['EMERG']
    sd['TZ104'] = s['Aquecedor'] or h['Temp']
    sd['VY01'] = s['Solenoide'] and not h['Valvula']
    # FC1: potência do aquecedor (malha: 100 % abaixo do SP, 0 % acima; manual: SP da IHM)
    if not sd['TZ104']: pot = 0.
    elif h['Temp']: pot = 100. if g.p.temp < g.sp_temp_malha + 0.3 else 0.
    else: pot = g.sp['Aquecedor_Man_Pct']
    g.st['MV_Aquecedor_Pct'] = pot
    # FC5 torre: vermelho = emergência, falha de inversor ou motor sem girar (M7)
    al = g.al
    g.torre_vermelho = al['Emergencia'] or al['FY102'] or al['FY105'] or al['FY102_Sem_Girar'] or al['FY105_Sem_Girar']
    # FC10 / FB_Inversor_G120 (lê o ZSW1 do ciclo anterior) e depois o inversor reage ao STW1 (N3)
    P = g.op.param
    for d, falha, com, gira in (('FY102', g.fy102_falha, g.fy102_com, g.fy102_gira), ('FY105', g.fy105_falha, g.fy105_com, g.fy105_gira)):
        v = g.inv[d]
        pronto = com and not falha and not v.bloqueio
        if g.cmd['Reset_Falhas'] and v.rp == 0: v.rp = 500
        elif v.rp > 0: v.rp = max(0, v.rp - 50)
        marcha = sd[d] and g.I['EMERG']
        mv = marcha and not falha and com and v.rp == 0
        if g.fb1_antigo:
            v.on = marcha and not falha; v.naoPronto = True   # antes: ON no mesmo ciclo e contagem desde a marcha
        else:
            v.tA = v.tA + 50 if mv else 0
            pode = v.tA >= P['Atraso_ON_Inversor_ms'] and pronto
            if not mv: v.on = False
            elif pode: v.on = True
            v.tE = v.tE + 50 if (mv and not v.on) else 0
            v.naoPronto = v.tE >= P['Espera_Pronto_Inversor_ms']
        v.stw = 0x04FE if v.rp > 0 else (0x047F if v.on else 0x047E)
        # inversor: DI0 chega depois do relé; sem DI0 = OFF2 (bloqueio de ligar). Sai do bloqueio só com OFF1 (047E)
        v.di0_ms = v.di0_ms + 50 if sd[d] else 0
        di0 = sd[d] and v.di0_ms >= v.di0_atraso
        if not di0 or falha or not com: v.bloqueio = True; v.gira_agora = False
        elif v.bloqueio:
            if not (v.stw & 1): v.bloqueio = False
            v.gira_agora = False
        else: v.gira_agora = bool(v.stw & 1) and gira
    g.fy102_operando = g.inv['FY102'].gira_agora
    g.fy105_operando = g.inv['FY105'].gira_agora
    g.cmd['Reset_Falhas'] = False

# ---------------------------------------------------------------- planta
def planta(g, dt=0.05):
    p, h, r, sd = g.p, g.hab, g.op.req, g.sd
    if g.fy102_operando and (h['Pressao'] or g.sup['Bomba']):
        p.pressao = min(max(g.sp_pressao_malha, 0.), p.pressao + 0.05 * dt)   # 0,05 bar/s
    elif p.pressao > 0: p.pressao = max(0., p.pressao - 0.01 * dt)
    if sd['TZ104'] and g.aquecedor_funciona: p.temp += 0.2 * dt * g.st['MV_Aquecedor_Pct'] / 100.
    if g.fy105_operando: p.temp -= 0.1 * dt
    if h['Valvula'] or g.sup['Valvula']:
        q = r['SP_Vazao'] if h['Valvula'] else 3.
        p.nivel += q / 60 * dt; p.vazao = q
        p.temp -= 0.01 * dt   # água fria entra no TQ-01 (B1 repondo)
        p.te105a = p.temp - 1
    else: p.vazao = 0
    if sd['VY01']: p.nivel = max(0., p.nivel - 0.1 * dt)
    if not g.sensor_travado: g.I['LSL101'] = p.nivel > 0.8   # chave NA coberta a partir de 0,8 L

# ---------------------------------------------------------------- FC11
def fc11(g):
    m, op = g.mes, g.op
    P = op.param
    borda = g.clock and not g.clkAntFC11; g.clkAntFC11 = g.clock
    if borda: m['VidaClp'] = (m['VidaClp'] + 1) & 0xFFFF
    if g.first: op.vidaMesAnt = m['VidaMes']; op.semVidaMes = P['Tempo_Vida_MES_ms']   # M3
    if m['VidaMes'] != op.vidaMesAnt:
        op.vidaMesAnt = m['VidaMes']; op.semVidaMes = 0
        if op.vidasDesdeFim < 1000: op.vidasDesdeFim += 1
    elif borda and op.semVidaMes < P['Tempo_Vida_MES_ms']: op.semVidaMes += 100
    op.status['MES_OK'] = op.semVidaMes < P['Tempo_Vida_MES_ms']
    al = g.al; a = op.alarme
    if al['Emergencia']: c = 1
    elif al['PSH103']: c = 2
    elif al['TSH104']: c = 3
    elif al['LSL104'] and op.status['TQ01_Exige_Nivel']: c = 4
    elif al['FSL102']: c = 5
    elif al['LSL105']: c = 6
    elif al['LSH101']: c = 7
    elif a['LSL101_Sem_Produto']: c = 8
    elif al['FY102'] or al['FY102_Com'] or al['FY102_Sem_Girar']: c = 10
    elif al['FY105'] or al['FY105_Com'] or al['FY105_Sem_Girar']: c = 11
    elif a['Instrumento_Ruim']: c = 12
    elif al['Conflito']: c = 13
    elif a['Timeout_Etapa'] or a['Tempo_Max_OP']: c = 14
    else: c = 0
    m['Alarme'] = c
    op.status['Pedido_Disponivel'] = m['SeqPedido'] != m['EcoSeq'] and m['NumeroOp'] != 0
    # 4.1 / 4.2 cópia e pedido estável
    cur = (m['SeqPedido'], m['NumeroOp'], m['SpVolume'], m['SpTemperatura'], m['SpVazao'], m['SpPressao'])
    def igual(x, y):
        if isinstance(x, float) and isinstance(y, float): return x == y or (x != x and y != y)
        return x == y
    estavel = all(igual(x, y) for x, y in zip(cur, op.ped_ant))
    op.ped_ant = cur; op.status['Pedido_Estavel'] = estavel
    # 5
    if op.fim['Publicar']:
        for k in ('ResultadoOp', 'VolumeProduzido', 'TemperaturaProduto', 'TempoPressurizar', 'TempoAquecer',
                  'TempoTransferir', 'TempoDevolver', 'TempoResfriar'):
            m[k] = op.fim[k]; g.mes_log.append(k)
        m['OpConcluida'] = op.fim['NumeroOp']; g.mes_log.append('OpConcluida'); op.fim['Publicar'] = False
        op.vidasDesdeFim = 0
    op.status['Aguarda_Leitura_Fim'] = op.vidasDesdeFim < P['Vidas_MES_Apos_Fim']
    # 6
    pegar = op.status['Pedido_Disponivel'] and estavel and op.status['Pronto_Para_Pedido'] and op.status['MES_OK'] and c == 0 and not op.ped['Novo']
    recusar = (op.status['Pedido_Disponivel'] and estavel and op.status['MES_OK'] and op.status['Producao_Habilitada']
               and g.cmd['Modo_Automatico'] and not op.status['OP_Ativa'] and not op.ped['Novo'] and not op.fim['Publicar']
               and not op.status['Aguarda_Leitura_Fim'] and c != 0)
    g.recusou6 = False
    if pegar or recusar:
        seq, n, v, t, q, pr = cur
        if m['SeqPedido'] == seq and n != 0:
            fora = 0; res = 0
            def dentro(x, a, b): return x >= a and x <= b
            if not dentro(v, P['Faixa_Volume_Min'], P['Faixa_Volume_Max']): fora += 1; res = 2
            if not dentro(t, P['Faixa_Temp_Min'], P['Faixa_Temp_Max']): fora += 1; res = 3
            if not dentro(q, P['Faixa_Vazao_Min'], P['Faixa_Vazao_Max']): fora += 1; res = 4
            if not dentro(pr, P['Faixa_Pressao_Min'], P['Faixa_Pressao_Max']): fora += 1; res = 5
            if fora > 1: res = 1
            if res == 0 and recusar: res = 6; g.recusou6 = True
            if res == 0 and pegar:
                op.ped.update(NumeroOp=n, SpVolume=v, SpTemperatura=t, SpVazao=q, SpPressao=pr, Novo=True)
            m['Resultado'] = res; op.status['Ultimo_Resultado_Pedido'] = res; m['EcoSeq'] = seq
    m['OpExecucao'] = op.ped['NumeroOp'] if op.ped['Novo'] else op.status['OpExecucao']
    m['Etapa'] = op.status['Etapa']
    if c != 0: m['Estado'] = 3
    elif op.status['OP_Pausada']: m['Estado'] = 2
    elif op.status['OP_Ativa'] or op.ped['Novo']: m['Estado'] = 1
    elif not op.status['Pronto_Para_Pedido'] and not op.status['Aguarda_Leitura_Fim']: m['Estado'] = 2
    else: m['Estado'] = 0
    m['TemperaturaTq02'] = g.p.te105a

def ciclo(g, mes_vivo=True, bp_vivo=True):
    g.t_ms += 50
    g.clock = not g.clock
    if mes_vivo and g.t_ms % 500 == 0: g.mes['VidaMes'] = (g.mes['VidaMes'] + 1) & 0xFFFF
    if bp_vivo and g.t_ms % 1000 == 0: g.bp.vida = (g.bp.vida + 1) & 0xFFFF
    fc12(g); fb3(g); fc6(g); fc5_fc1_fc10(g); planta(g); fc11(g)
    g.first = False

def roda(g, s, mes_vivo=True, ate=None, log=None, bp_vivo=True):
    n = int(round(s * 20))
    for _ in range(n):
        antes = (g.mes['Estado'], g.mes['Etapa'], g.op.status['Passo'])
        ciclo(g, mes_vivo, bp_vivo)
        depois = (g.mes['Estado'], g.mes['Etapa'], g.op.status['Passo'])
        if log is not None and depois != antes:
            log.append('%7.1fs passo %2d etapa %d estado %d alarme %d motivo %d' % (g.t_ms / 1000, depois[2], depois[1], depois[0],
                       g.mes['Alarme'], g.op.status['Motivo_Parada']))
        if ate and ate(g): return True
    return False

def pedido(g, n, v=5., t=45., q=3., p=2.):
    m = g.mes
    m['SeqPedido'] = (m['SeqPedido'] + 1) & 0xFFFF
    m.update(NumeroOp=n, SpVolume=v, SpTemperatura=t, SpVazao=q, SpPressao=p)
