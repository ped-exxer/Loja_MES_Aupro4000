# Modelo de mesa (Python) do FB3 FB_Sequencia_OP + FC11 FC_Comunicacao_MES + partes do FC6, transcrito linha a linha
# das fontes SCL de op_fontes, com uma planta simples. Ciclo do OB1 = 50 ms (Clock_10Hz alterna a cada ciclo).
# Não substitui o PLCSIM: serve para percorrer os casos e conferir transições, aperto de mão e bloco de fim.
import math

class S: pass

def novo_estado():
    g = S()
    # entradas (1 = como as chaves NA: com água fechadas)
    g.I = dict(EMERG=True, LSL101=False, LSH101=False, PSH103=True, TSH104=False, LSL104=True, LSL105=True, FSL102=True)
    g.inst_ok = dict(Pressao=True, Temp=True, Vazao=True, Nivel=True)
    g.fy102_falha = False; g.fy105_falha = False
    g.clock = False; g.first = True
    # DB_IHM
    g.cmd = dict(Modo_Automatico=False, Iniciar_Retomar=False, Parar_Apos_Batelada=False, Abortar_OP=False)
    g.st = dict(Permissao_Bomba=False, Permissao_Aquecedor=False)
    g.al = dict(Emergencia=False, PSH103=False, TSH104=False, LSL104=False, FSL102=False, LSL105=False, LSH101=False,
                FY102=False, FY105=False, Conflito=False, Rearme=False)
    # DB_OP
    g.op = S()
    g.op.cmd_confirma = False
    g.op.ped = dict(Novo=False, NumeroOp=0, SpVolume=0., SpTemperatura=0., SpVazao=0., SpPressao=0.)
    g.op.req = dict(PID_Pressao=False, PID_Temp=False, PID_Valvula=False, Arrefecimento=False, Dreno=False, Usar_SP=False,
                    SP_Pressao=0., SP_Temp=0., SP_Vazao=0.)
    g.op.status = dict(Producao_Habilitada=False, Pronto_Para_Pedido=False, Pedido_Disponivel=False, MES_OK=False,
                       OP_Ativa=False, OP_Pausada=False, TQ01_Exige_Nivel=False, Passo=0, Etapa=0, Motivo_Parada=0,
                       OpExecucao=0, Rodada=0, Rodadas=0, Ultimo_Resultado_Pedido=0)
    g.op.alarme = dict(Timeout_Etapa=False, OP_Pausada=False, Instrumento_Ruim=False, LSL101_Sem_Produto=False)
    g.op.fim = dict(Publicar=False, NumeroOp=0, ResultadoOp=0, VolumeProduzido=0., TemperaturaProduto=0.,
                    TempoPressurizar=0, TempoAquecer=0, TempoTransferir=0, TempoDevolver=0, TempoResfriar=0)
    g.op.param = dict(Volume_TQ01_L=10., Banda_Pressao_bar=.1, Banda_Temp_C=.5, Banda_Reaquecer_C=2., Tempo_Estavel_s=5,
                      Tempo_Aguardar_s=10, Tempo_Escorrer_s=20, Limite_Pressurizar_s=300, Limite_Aquecer_s=3600,
                      Limite_Resfriar_s=3600, Limite_Transferir_Fator=2., Limite_Transferir_Extra_s=120,
                      Limite_Devolver_s=600, LSL101_Volume_Min_L=2., Devolver_Com_Confirmacao=False, Fator_Vazao=1.,
                      Tempo_Vida_MES_ms=5000, Faixa_Volume_Min=2., Faixa_Volume_Max=20., Faixa_Temp_Min=40.,
                      Faixa_Temp_Max=65., Faixa_Vazao_Min=1., Faixa_Vazao_Max=6., Faixa_Pressao_Min=1.5, Faixa_Pressao_Max=3.)
    g.op.vidaMesAnt = 0; g.op.semVidaMes = 5000
    # DB MES
    g.mes = dict(VidaMes=0, SeqPedido=0, NumeroOp=0, SpVolume=0., SpTemperatura=0., SpVazao=0., SpPressao=0.,
                 VidaClp=0, EcoSeq=0, Resultado=0, Estado=0, Etapa=0, OpExecucao=0, Alarme=0, OpConcluida=0, ResultadoOp=0,
                 VolumeProduzido=0., TemperaturaProduto=0., TempoPressurizar=0, TempoAquecer=0, TempoTransferir=0,
                 TempoDevolver=0, TempoResfriar=0, TemperaturaTq02=0., TemperaturaReservatorio=0.)
    g.mes_log = []   # ordem das escritas do bloco de fim
    g.clkAntFC11 = False
    # FB3 static
    f = S()
    f.passo = 0; f.passoPausado = 0; f.motivo = 0; f.etapa = 0; f.clockAnt = False; f.tEtapa = 0; f.tTotal = 0
    f.estavel = 0; f.rodada = 0; f.rodadas = 0; f.alvo = 0.; f.spV = 0.; f.spT = 0.; f.spQ = 0.; f.spP = 0.
    # retain
    f.retOp = 0; f.retTempo = [0] * 7; f.retFinal = False; f.retVolF = 0.; f.retTempF = 0.; f.retVolM = 0.; f.retTempM = 0.
    g.fb = f
    # planta
    g.p = S(); g.p.pressao = 0.; g.p.temp = 25.; g.p.nivel = 0.; g.p.te105a = 25.; g.p.vazao = 0.
    g.hab = dict(Pressao=False, Temp=False, Valvula=False, Arref=False, Dreno=False)
    g.t_ms = 0
    g.sensor_travado = False
    return g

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
    g.cmd['Iniciar_Retomar'] = g.cmd['Parar_Apos_Batelada'] = g.cmd['Abortar_OP'] = False; op.cmd_confirma = False
    # 4
    falhaBomba = (not g.st['Permissao_Bomba']) or g.al['FY102']
    falhaAquec = not g.st['Permissao_Aquecedor']
    falhaArref = g.al['FY105']
    ok = g.inst_ok
    instOK = ok['Pressao'] and ok['Temp'] and ok['Vazao'] and ok['Nivel']
    ref = f.passoPausado if f.passo == 90 else f.passo
    if ref == 10: inter = falhaBomba; ruim = not ok['Pressao']
    elif ref in (20, 30): inter = falhaBomba or falhaAquec; ruim = not ok['Pressao'] or not ok['Temp']
    elif ref == 40: inter = falhaBomba or g.al['LSL104'] or falhaArref; ruim = not ok['Pressao'] or not ok['Temp']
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
                f.retTempo = [0] * 7; f.tTotal = 0; f.retFinal = False; f.retVolF = 0.; f.retTempF = 0.; f.motivo = 0
                f.rodadas = max(1, math.ceil(f.spV / P['Volume_TQ01_L'] - 0.0001)); f.rodada = 1; prox = 10
        elif p == 10:
            if est(g.p.pressao >= f.spP - P['Banda_Pressao_bar']): prox = 20
            lim = P['Limite_Pressurizar_s'] * 1000
        elif p == 20:
            if g.p.temp < f.spT - P['Banda_Temp_C']: prox = 30
            elif g.p.temp > f.spT + P['Banda_Temp_C']: prox = 40
            else: prox = 50
        elif p == 30:
            if est(g.p.temp >= f.spT - P['Banda_Temp_C']): prox = 50
            lim = P['Limite_Aquecer_s'] * 1000
        elif p == 40:
            if est(g.p.temp <= f.spT + P['Banda_Temp_C']): prox = 50
            lim = P['Limite_Resfriar_s'] * 1000
        elif p == 50:
            if g.p.temp < f.spT - P['Banda_Reaquecer_C']: prox = 30
            elif g.p.nivel >= f.alvo:
                if f.rodada < f.rodadas: f.rodada += 1; prox = 20
                else: f.retVolF = g.p.nivel; f.retTempF = g.p.te105a; f.retFinal = True; prox = 60
            vol = f.alvo - (f.rodada - 1) * P['Volume_TQ01_L']
            if f.spQ > 0: lim = int(P['Limite_Transferir_Fator'] * vol / f.spQ * 60000) + P['Limite_Transferir_Extra_s'] * 1000
        elif p == 60:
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
        elif p == 95: resultadoFim = 2; prox = 0
        else: prox = 0
        if rodando and prox == f.passo and lim > 0 and f.tEtapa >= lim:
            f.passoPausado = f.passo; f.motivo = 4; prox = 90
    if prox != f.passo:
        f.passo = prox; f.estavel = 0
        if f.passo != 90: f.tEtapa = 0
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
        f.retOp = 0; f.rodada = 0; f.rodadas = 0; f.motivo = 0
    # 9
    s = op.status
    s['Passo'] = f.passo; s['Etapa'] = f.etapa; s['OpExecucao'] = f.retOp; s['OP_Ativa'] = f.passo != 0
    s['OP_Pausada'] = f.passo == 90; s['Motivo_Parada'] = f.motivo if f.passo == 90 else 0
    s['Rodada'] = f.rodada; s['Rodadas'] = f.rodadas
    ref = f.passoPausado if f.passo == 90 else f.passo
    s['TQ01_Exige_Nivel'] = 20 <= ref <= 50
    a = op.alarme
    a['Timeout_Etapa'] = f.passo == 90 and f.motivo == 4
    a['OP_Pausada'] = f.passo == 90
    a['Instrumento_Ruim'] = (f.passo != 0 and ruim) or (f.passo == 0 and s['Producao_Habilitada'] and not instOK)
    a['LSL101_Sem_Produto'] = ref == 60 and f.passo != 0 and not tq02ComAgua and f.retVolF >= P['LSL101_Volume_Min_L']
    s['Pronto_Para_Pedido'] = (f.passo == 0 and modoAuto and s['Producao_Habilitada'] and not op.ped['Novo']
                               and not op.fim['Publicar'] and instOK and not tq02ComAgua and not g.al['Rearme'] and not g.al['Conflito'])

def fc6(g):
    I = g.I
    emerg = I['EMERG']; lsl104A = not I['LSL104']; psh = not I['PSH103']; lsl105A = not I['LSL105']; fsl = not I['FSL102']
    permB = emerg and not I['LSH101'] and not lsl105A and not fsl and not psh
    permA = emerg and not I['TSH104'] and not lsl104A
    g.st['Permissao_Bomba'] = permB; g.st['Permissao_Aquecedor'] = permA
    al = g.al
    al['Emergencia'] = not emerg; al['LSH101'] = I['LSH101']; al['LSL105'] = lsl105A; al['FSL102'] = fsl; al['PSH103'] = psh
    al['TSH104'] = I['TSH104']; al['LSL104'] = lsl104A; al['FY102'] = g.fy102_falha; al['FY105'] = g.fy105_falha
    r = g.op.req; ok = g.inst_ok
    g.hab['Pressao'] = r['PID_Pressao'] and permB and ok['Pressao']
    g.hab['Temp'] = r['PID_Temp'] and permA and ok['Temp']
    g.hab['Valvula'] = r['PID_Valvula'] and permB and ok['Vazao']
    g.hab['Arref'] = r['Arrefecimento'] and emerg
    g.hab['Dreno'] = r['Dreno'] and emerg and not g.hab['Valvula']

def planta(g, dt=0.05):
    p, h, r = g.p, g.hab, g.op.req
    if h['Pressao'] and not g.fy102_falha:
        p.pressao = min(r['SP_Pressao'], p.pressao + 0.05 * dt)   # 0,05 bar/s
    elif p.pressao > 0: p.pressao = max(0., p.pressao - 0.01 * dt)
    if h['Temp']: p.temp += 0.2 * dt if p.temp < r['SP_Temp'] + 0.3 else 0
    if h['Arref']: p.temp -= 0.1 * dt
    if h['Valvula']:
        q = r['SP_Vazao']; p.nivel += q / 60 * dt; p.vazao = q
        p.temp -= 0.01 * dt   # água fria entra no TQ-01 (B1 repondo)
        p.te105a = p.temp - 1
    else: p.vazao = 0
    if h['Dreno']: p.nivel = max(0., p.nivel - 0.1 * dt)
    if not g.sensor_travado: g.I['LSL101'] = p.nivel > 0.8   # chave NA coberta a partir de 0,8 L

def fc11(g):
    m, op = g.mes, g.op
    P = op.param
    borda = g.clock and not g.clkAntFC11; g.clkAntFC11 = g.clock
    if borda: m['VidaClp'] = (m['VidaClp'] + 1) & 0xFFFF
    if m['VidaMes'] != op.vidaMesAnt: op.vidaMesAnt = m['VidaMes']; op.semVidaMes = 0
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
    elif al['FY102']: c = 10
    elif al['FY105']: c = 11
    elif a['Instrumento_Ruim']: c = 12
    elif al['Conflito']: c = 13
    elif a['Timeout_Etapa']: c = 14
    else: c = 0
    m['Alarme'] = c
    op.status['Pedido_Disponivel'] = m['SeqPedido'] != m['EcoSeq'] and m['NumeroOp'] != 0
    if op.fim['Publicar']:
        for k in ('ResultadoOp', 'VolumeProduzido', 'TemperaturaProduto', 'TempoPressurizar', 'TempoAquecer',
                  'TempoTransferir', 'TempoDevolver', 'TempoResfriar'):
            m[k] = op.fim[k]; g.mes_log.append(k)
        m['OpConcluida'] = op.fim['NumeroOp']; g.mes_log.append('OpConcluida'); op.fim['Publicar'] = False
    pegar = op.status['Pedido_Disponivel'] and op.status['Pronto_Para_Pedido'] and op.status['MES_OK'] and c == 0 and not op.ped['Novo']
    if pegar:
        seq = m['SeqPedido']; n = m['NumeroOp']; v, t, q, pr = m['SpVolume'], m['SpTemperatura'], m['SpVazao'], m['SpPressao']
        if m['SeqPedido'] == seq and n != 0:
            fora = 0; res = 0
            def dentro(x, a, b): return x >= a and x <= b
            if not dentro(v, P['Faixa_Volume_Min'], P['Faixa_Volume_Max']): fora += 1; res = 2
            if not dentro(t, P['Faixa_Temp_Min'], P['Faixa_Temp_Max']): fora += 1; res = 3
            if not dentro(q, P['Faixa_Vazao_Min'], P['Faixa_Vazao_Max']): fora += 1; res = 4
            if not dentro(pr, P['Faixa_Pressao_Min'], P['Faixa_Pressao_Max']): fora += 1; res = 5
            if fora > 1: res = 1
            if res == 0:
                op.ped.update(NumeroOp=n, SpVolume=v, SpTemperatura=t, SpVazao=q, SpPressao=pr, Novo=True)
            m['Resultado'] = res; op.status['Ultimo_Resultado_Pedido'] = res; m['EcoSeq'] = seq
    m['OpExecucao'] = op.ped['NumeroOp'] if op.ped['Novo'] else op.status['OpExecucao']
    m['Etapa'] = op.status['Etapa']
    if c != 0: m['Estado'] = 3
    elif op.status['OP_Pausada']: m['Estado'] = 2
    elif op.status['OP_Ativa'] or op.ped['Novo']: m['Estado'] = 1
    else: m['Estado'] = 0
    m['TemperaturaTq02'] = g.p.te105a

def ciclo(g, mes_vivo=True):
    g.t_ms += 50
    g.clock = not g.clock
    if mes_vivo and g.t_ms % 500 == 0: g.mes['VidaMes'] = (g.mes['VidaMes'] + 1) & 0xFFFF
    fb3(g); fc6(g); planta(g); fc11(g)
    g.first = False

def roda(g, s, mes_vivo=True, ate=None, log=None):
    n = int(s * 20)
    for _ in range(n):
        antes = (g.mes['Estado'], g.mes['Etapa'], g.op.status['Passo'])
        ciclo(g, mes_vivo)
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
