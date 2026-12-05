# Tendências, Acionamentos, Energia e Alarmes 1920 x 1008
from ui2 import *
import copy

# ================= Tendências: um eixo por gráfico (penas agrupadas pela unidade) =================
cur = load_cur('Tendencias')
E = []
CW3 = 618; XS = [16, 651, 1286]
def chart_panel(x, y, w, h, title, pens, ymin, ymax, ylabels=5):
    e = panel(x, y, w, h, title)
    e.append(trend(x + 16, y + 52, w - 32, h - 68, pens, ymin, ymax, dur='30m', navc=True, ylabels=ylabels))
    return e
E += chart_panel(XS[0], 16, CW3, 480, 'Pressão do TQ-01 (bar)', [('Processo/PV_Pressao_TQ01', 'PIT-103 PV', PURPLE), ('Processo/SP_Ativo_Pressao', 'SP em uso', '#FF44444D')], 0, 4, 5)
E += chart_panel(XS[1], 16, CW3, 480, 'Temperaturas (°C)', [('Processo/PV_Temp_TQ01', 'TQ-01', PURPLE), ('Processo/TE_TQ02', 'TQ-02', '#FF2563EB'),
                 ('Processo/TE_Reservatorio', 'Reservatório', ON), ('Processo/SP_Ativo_Temp', 'SP TQ-01', '#FF44444D')], 0, 100, 5)
E += chart_panel(XS[2], 16, CW3, 480, 'Nível do TQ-02 (L)', [('Processo/PV_Nivel_TQ02', 'LIT-101 PV', PURPLE), ('Processo/SP_Ativo_Nivel', 'SP em uso', '#FF44444D')], 0, 24, 7)
E += chart_panel(XS[0], 512, CW3, 440, 'Vazão FIT-102 (unid. do VPT10)', [('Processo/PV_Vazao', 'FIT-102 PV', PURPLE), ('Processo/SP_Ativo_Vazao', 'SP em uso', '#FF44444D')], 0, 6000, 5)
E += chart_panel(XS[1], 512, 1904 - XS[1], 480, 'Saídas das malhas e velocidade dos inversores (%)',
                 [('Processo/MV_Bomba', 'MV bomba B1', PURPLE), ('Processo/MV_Aquecedor', 'MV aquecedor', '#FFD84A1B'), ('Processo/MV_Valvula', 'MV FV-102', '#FF2563EB'),
                  ('Processo/MV_Arrefecimento', 'MV arrefecimento', ON), ('FY102/Vel', 'Velocidade FY102', '#FFB07BE0'), ('FY105/Vel', 'Velocidade FY105', '#FF6B6B78')], 0, 100, 5)
json.dump([page('Tendencias', E, 'Tendências do processo (um eixo por gráfico)', cur)], open('o_Tendencias.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Tendencias', len(E))

# ================= Acionamentos =================
cur = load_cur('Acionamentos')
E = []
# --- modo e produção ---
x, y = 16, 16
E += panel(x, y, 600, 470, 'Modo de operação e produção')
E.append(text(x + 20, y + 62, 120, 24, 'Modo atual', 16, color=SUB))
E.append(colorby(text(x + 140, y + 54, 300, 36, '{' + tag('Status/ModoTexto') + '}', 26, bold=True), tag('Status/Modo_Automatico'), [(0, INK), (1, ON)]))
B = [('Modo automático', 'Modo_Automatico', 'Passar a bancada para modo AUTOMÁTICO (sequência da OP)?', 'primary'),
     ('Modo manual', 'Modo_Manual', 'Passar a bancada para modo MANUAL? Uma OP em curso entra em pausa.', 'primary'),
     ('Iniciar / retomar', 'Iniciar_Retomar', 'Iniciar ou retomar a produção?', 'primary'),
     ('Parar após batelada', 'Parar_Apos_Batelada', 'Parar após a batelada atual?', 'primary'),
     ('Confirmar devolução', 'Confirma_Devolver', 'Confirmar a devolução da água do TQ-02 ao reservatório?', 'primary'),
     ('Abortar OP', 'Abortar_OP', 'ABORTAR a OP em curso? A OP será registrada como abortada.', 'danger'),
     ('Rearme de falhas', 'Reset_Falhas', 'Enviar rearme de falhas ao CLP?', 'primary')]
for i, (l, c, conf, st) in enumerate(B):
    E.append(cmd(x + 20 + (i % 2) * 284, y + 104 + (i // 2) * 58, 272, 48, l, c, conf, 17, st))
yy = y + 344
for t, l in [('Retorno_SP_Fora_Da_Faixa', 'Último setpoint recusado (fora da faixa)'), ('Retorno_Cmd_Recusado_Local', 'Comando recusado: IHM em "Somente local"'),
             ('Retorno_Cmd_Recusado_Auto', 'Comando manual recusado: modo automático')]:
    E += ledlabel(x + 20, yy, 560, 'Status/' + t, l, on=ORANGE); yy += 32
# --- equipamentos ---
x, y, w = 632, 16, 1272
E += panel(x, y, w, 470, 'Equipamentos (comando manual)')
for cx, l in [(20, 'Equipamento'), (330, 'Estado'), (410, 'Comando'), (770, 'Ajuste manual'), (990, 'Saída / leitura')]:
    E.append(text(x + cx, y + 52, 200, 22, l, 14, bold=True, color=MUTED))
ROWS = [('Bomba B1 (FY102)', 'Status/Bomba_FY102_Ligada', ('Ligar', 'Liga_Bomba', 'Ligar a bomba B1?'), ('Desligar', 'Desliga_Bomba'), 'SP_Bomba_Man', '{' + tag('Processo/MV_Bomba') + '} %'),
        ('Aquecedor', 'Status/Aquecedor_Ligado', ('Ligar', 'Liga_Aquecedor', 'Ligar o aquecedor?'), ('Desligar', 'Desliga_Aquecedor'), 'SP_Aquecedor_Man', '{' + tag('Processo/MV_Aquecedor') + '} %'),
        ('Arrefecimento M1 (FY105)', 'Status/Arrefecimento_Ligado', ('Ligar', 'Liga_Arrefecimento', 'Ligar o arrefecimento M1?'), ('Desligar', 'Desliga_Arrefecimento'), 'SP_Arrefecimento', '{' + tag('Processo/MV_Arrefecimento') + '} %'),
        ('Válvula FV-102 (manual)', 'Status/Valvula_FV102_Ativa', ('Ligar', 'Liga_Valvula_FV102', 'Ativar a válvula FV-102 em manual?'), ('Desligar', 'Desliga_Valvula_FV102'), 'SP_Valvula_Man', '{' + tag('Processo/PV_Pos_Valvula') + '} %'),
        ('Dreno VY-01', 'Status/Dreno_VY01_Aberto', ('Abrir', 'Abre_Dreno', 'Abrir o dreno VY-01 (TQ-02 → reservatório)?'), ('Fechar', 'Fecha_Dreno'), None, None),
        ('Válvula FV-105 (abertura)', None, None, None, 'SP_FV105_Abertura', '{' + tag('IOLink/FTIT105_Vazao') + '} L/h')]
ry = y + 80
for name, st, on, off, sp, rd in ROWS:
    E.append(text(x + 20, ry + 10, 300, 26, name, 17, bold=True))
    if st: E.append(led(x + 334, ry + 13, tag(st), on=ON, off=OFF))
    if on: E.append(cmd(x + 410, ry, 160, 44, on[0], on[1], on[2], 17, 'primary'))
    if off: E.append(cmd(x + 580, ry, 160, 44, off[0], off[1], None, 17, 'neutral'))
    if sp: E.append(entry(x + 770, ry + 2, 190, 40, sp, 0, 100, 'N1', unit='%'))
    if rd: E += vbox(x + 990, ry + 2, 200, 40, rd, 20)
    ry += 52
E += ledlabel(x + 20, y + 410, 260, 'Status/Emergencia_OK', 'Emergência liberada', on=ON, off=RED)
E += ledlabel(x + 330, y + 410, 260, 'Status/Permissao_Bomba', 'Permissão da bomba')
E += ledlabel(x + 640, y + 410, 300, 'Status/Permissao_Aquecedor', 'Permissão do aquecedor')
# --- setpoints das malhas ---
x, y = 16, 502
E += panel(x, y, 600, 490, 'Setpoints das malhas')
for cx, l in [(20, 'Malha'), (196, 'SP em uso'), (366, 'Novo SP'), (540, 'Faixa')]:
    E.append(text(x + cx, y + 52, 160, 22, l, 14, bold=True, color=MUTED))
SPR = [('Pressão TQ-01', 'Processo/SP_Ativo_Pressao', 'bar', 'SP_Pressao', 3.5, 'N2', '0 a 3,5'),
       ('Temperatura TQ-01', 'Processo/SP_Ativo_Temp', '°C', 'SP_Temp', 68, 'N1', '0 a 68'),
       ('Vazão', 'Processo/SP_Ativo_Vazao', '', 'SP_Vazao', 6000, 'N1', '0 a 6000'),
       ('Nível TQ-02', 'Processo/SP_Ativo_Nivel', 'L', 'SP_Nivel', 22, 'N1', '0 a 22')]
ry = y + 80
for l, a, u, sp, mx, fmt, fx in SPR:
    E.append(text(x + 20, ry + 9, 176, 26, l, 17, bold=True))
    E += vbox(x + 196, ry, 156, 42, '{' + tag(a) + '}' + ((' ' + u) if u else ''), 20)
    E.append(entry(x + 366, ry + 1, 166, 40, sp, 0, mx, fmt, unit=u))
    E.append(text(x + 540, ry + 11, 56, 22, fx, 14, color=MUTED))
    ry += 54
E.append({**text(x + 20, y + 296, 560, 44, 'Em modo automático, com OP em curso, as malhas usam os setpoints da OP;\no CLP devolve aqui o valor aceito.', 14, color=MUTED), "TextWrapping": "Wrap"})
E.append(text(x + 20, y + 342, 400, 26, 'Setpoints da OP (MES)', 17, bold=True, font=FT))
E += lt(x + 20, y + 374, 'Volume', 110, '{' + tag('OP/SpVolume') + '} L', 160)
E += lt(x + 300, y + 374, 'Temperatura', 120, '{' + tag('OP/SpTemperatura') + '} °C', 160)
E += lt(x + 20, y + 406, 'Vazão', 110, '{' + tag('OP/SpVazao') + '} L/min', 160)
E += lt(x + 300, y + 406, 'Pressão', 120, '{' + tag('OP/SpPressao') + '} bar', 160)
# --- inversores e seletoras ---
x, y, w = 632, 502, 1272
E += panel(x, y, w, 490, 'Inversores e seletoras')
for ox, dr, lab in [(20, 'FY102', 'FY102 — bomba B1'), (440, 'FY105', 'FY105 — arrefecimento M1')]:
    E.append(text(x + ox, y + 56, 380, 28, lab, 19, bold=True, font=FT))
    E += lv(x + ox, y + 92, 'Velocidade', 110, '{' + tag(dr + '/Vel') + '} %', 170, h=42, size=24)
    yy = y + 148
    for m, l, on in [('Pronto', 'Pronto', ON), ('Operando', 'Operando', ON), ('Comunicacao_OK', 'Comunicação PROFIBUS OK', ON), ('Falha', 'Falha', RED),
                     ('Alarme', 'Alarme', ORANGE), ('Falha_Contato', 'Falha pelo contato do relé', RED)]:
        E += ledlabel(x + ox, yy, 380, dr + '/' + m, l, on=on); yy += 32
ox = 860
E.append(text(x + ox, y + 56, 390, 28, 'Seletoras e intertravamentos', 19, bold=True, font=FT))
yy = y + 96
for t, l, on in [('Rearme_S1', 'S1 (bomba) pede rearme', ORANGE), ('Rearme_S2', 'S2 (aquecedor) pede rearme', ORANGE), ('Rearme_S3', 'S3 (dreno) pede rearme', ORANGE),
                 ('Rearme_S4', 'S4 (arrefecimento) pede rearme', ORANGE), ('Somente_Local', 'IHM em "Somente local"', ORANGE), ('Modo_Auto_Bomba', 'Alguma malha na bomba B1', ON)]:
    E += ledlabel(x + ox, yy, 390, 'Status/' + t, l, on=on); yy += 32
E.append(cmd(x + ox, y + 410, 272, 48, 'Rearme de falhas', 'Reset_Falhas', 'Enviar rearme de falhas ao CLP?'))
json.dump([page('Acionamentos', E, 'Comandos, modo, setpoints, ajustes manuais e inversores', cur)], open('o_Acionamentos.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Acionamentos', len(E))

# ================= Energia =================
cur = load_cur('Energia')
E = []
E += panel(16, 16, 1888, 384, 'Energia — medidor PM5340')
E += ledlabel(1600, 22, 290, 'Status/PM5340_Comunicacao_OK', 'Comunicação Modbus OK', on=ON, off=RED)
CARDS = [('Tensão', 'Tensao', 'V'), ('Corrente', 'Corrente', 'A'), ('Potência ativa', 'Potencia_Ativa', 'kW'), ('Potência reativa', 'Potencia_Reativa', 'kVAr'),
         ('Potência aparente', 'Potencia_Aparente', 'kVA'), ('Fator de potência', 'Fator_Potencia', ''), ('Frequência', 'Frequencia', 'Hz'), ('Energia ativa', 'Energia_Ativa', 'kWh')]
for i, (l, t, u) in enumerate(CARDS):
    cx = 36 + (i % 4) * 466; cy = 66 + (i // 4) * 160
    E.append(rect(cx, cy, 450, 144, WHITE, BORDER, 1, 4))
    E.append(text(cx + 20, cy + 16, 410, 26, l, 18, color=SUB))
    E.append(text(cx + 20, cy + 58, 410, 60, '{' + tag('Energia/' + t) + '}' + ((' ' + u) if u else ''), 40, bold=True))
E += chart_panel(XS[0], 416, CW3, 536, 'Potência ativa (kW)', [('Energia/Potencia_Ativa', 'Potência ativa', PURPLE)], 0, 5, 6)
E += chart_panel(XS[1], 416, CW3, 576, 'Tensão (V)', [('Energia/Tensao', 'Tensão', PURPLE)], 0, 300, 7)
E += chart_panel(XS[2], 416, CW3, 576, 'Corrente (A)', [('Energia/Corrente', 'Corrente', PURPLE)], 0, 25, 6)
json.dump([page('Energia', E, 'Grandezas elétricas do PM5340', cur)], open('o_Energia.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Energia', len(E))

# ================= Alarmes =================
cur = load_cur('Alarmes')
TIT = {'AckStatus': 'Rec.', 'ActiveTime_Ticks': 'Hora (ativo)', 'TagName': 'Tag', 'Group': 'Grupo', 'Value': 'Valor', 'State': 'Estado', 'Condition': 'Condição',
       'Priority': 'Prioridade', 'NormTime_Ticks': 'Hora (normal)', 'AckTime_Ticks': 'Hora (reconhecido)', 'UserName': 'Usuário', 'Message': 'Mensagem',
       'Duration': 'Duração', 'Area': 'Área', 'AckRequired': 'Requer rec.', 'Category': 'Categoria'}
WID = {'AckStatus': 70, 'ActiveTime_Ticks': 210, 'TagName': 380, 'NormTime_Ticks': 210, 'AckTime_Ticks': 210}
viewers = [e for e in cur['Elements'] if e['Type'] == 'AlarmViewer']
ackbtn = [e for e in cur['Elements'] if e['Type'] == 'Button'][0]
def viewer(src, x, y, w, h):
    v = copy.deepcopy(src)
    for k in ('Uid',): v.pop(k, None)
    v.update({"Left": x, "Top": y, "Width": w, "Height": h, "Background": WHITE, "Foreground": INK, "BorderBrush": BORDER, "FontSize": 15, "FontFamily": FB})
    for c in v.get('Columns', []):
        f = c.get('FieldName')
        if f in TIT: c['Title'] = TIT[f]
        if f in WID: c['Width'] = WID[f]
    return v
E = []
E += panel(16, 16, 1888, 480, 'Alarmes ativos')
E.append(text(760, 28, 820, 26, 'Ativos: {@Alarm.TotalCount}     Não reconhecidos: {@Alarm.UnAckCount}', 18, bold=True, align='Right'))
b = copy.deepcopy(ackbtn); b.pop('Uid', None)
bg, fg, bd = STYLES['primary']
b.update({"Left": 1636, "Top": 22, "Width": 250, "Height": 44, "FontSize": 17, "FontFamily": FB, "FontWeight": "SemiBold", "Background": bg, "Foreground": fg, "BorderBrush": bd})
E.append(b)
E.append(viewer(viewers[0], 32, 76, 1856, 404))
E += panel(16, 512, 1888, 480, 'Histórico de alarmes (últimas 24 h)')
E.append(text(700, 524, 1186, 26, 'Alarmes_W1 = {' + tag('Alarmes/Alarmes_W1') + '}     Alarmes_W2 = {' + tag('Alarmes/Alarmes_W2') + '}     Código MES = {' + tag('Alarmes/Alarme_MES') + '}', 16, color=SUB, align='Right'))
E.append(viewer(viewers[1], 32, 568, 1856, 380))  # termina em y=948: livre da faixa de licença no canto inferior esquerdo
json.dump([page('Alarmes', E, 'Alarmes ativos e histórico', cur)], open('o_Alarmes.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Alarmes', len(E))
