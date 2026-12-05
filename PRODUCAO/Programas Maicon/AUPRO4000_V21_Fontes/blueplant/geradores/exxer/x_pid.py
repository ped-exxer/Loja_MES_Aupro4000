# Malhas PID 1920 x 1008: 4 malhas; cada uma com PV/SP num gráfico (unidade da malha) e MV num gráfico próprio (0–100 %)
from ui2 import *
cur = load_cur('Malhas_PID')
E = []
PW, PH = 936, 480
C_PV, C_SP, C_MV, C_MV2 = PURPLE, '#FF44444D', ON, '#FF2563EB'

def loop(x, y, title, pv, sp, mv, unit, fmt_hint, okt, leds, buttons, entries, yr, pvlabel, mvpens, sp_sub=''):
    e = panel(x, y, PW, PH, title)
    u = (' ' + unit) if unit else ''
    e.append(text(x + 20, y + 62, 80, 26, 'PV', 18, color=SUB))
    e += vbox(x + 116, y + 54, 224, 44, '{' + tag(pv) + '}' + u, 28, ok=tag(okt))
    e += lv(x + 20, y + 106, 'SP em uso', 96, '{' + tag(sp) + '}' + u, 224, h=34, size=20)
    e += lv(x + 20, y + 146, 'MV', 96, '{' + tag(mv) + '} %', 224, h=34, size=20)
    yy = y + 188
    for (t, l, on, off) in leds:
        e += ledlabel(x + 20, yy, 320, t, l, on=on, off=off); yy += 28
    yy += 8
    for row in buttons:
        bx = x + 20
        for (lab, c, conf, st) in row:
            e.append(cmd(bx, yy, 158, 44, lab, c, conf, 16, st)); bx += 166
        yy += 52
    for (lab, sptag, mn, mx, fmt, un, faixa) in entries:
        e.append(text(x + 20, yy + 9, 100, 24, lab, 16, color=SUB))
        e.append(entry(x + 120, yy, 170, 40, sptag, mn, mx, fmt, unit=un))
        e.append(text(x + 296, yy + 10, 66, 22, faixa, 14, color=MUTED))
        yy += 48
    # gráficos
    gx, gw = x + 364, PW - 380
    e.append(text(gx, y + 50, gw, 22, f'PV e SP ({pvlabel})', 15, bold=True, color=SUB))
    e.append(trend(gx, y + 72, gw, 236, [(pv, 'PV', C_PV), (sp, 'SP', C_SP)], yr[0], yr[1], ylabels=7 if yr[1] == 24 else 5))
    e.append(text(gx, y + 314, gw, 22, 'Saída (%)', 15, bold=True, color=SUB))
    e.append(trend(gx, y + 336, gw, 132, mvpens, 0, 100, ylabels=3))
    return e

ON2 = (ON, OFF)
E += loop(16, 16, 'Pressão do TQ-01  (PIC-103 → B1 / FY102)', 'Processo/PV_Pressao_TQ01', 'Processo/SP_Ativo_Pressao', 'Processo/MV_Bomba', 'bar', '', 'Status/Inst_OK_Pressao',
          [('Status/PID_Pressao_Ativo', 'Malha em automático (PID ligado)', ON, OFF), ('Status/Inst_OK_Pressao', 'Instrumento OK', ON, RED)],
          [[('Ligar malha', 'Liga_PID_Pressao', 'Ligar o PID de pressão (bomba B1)?', 'primary'), ('Desligar malha', 'Desliga_PID_Pressao', None, 'neutral')]],
          [('Novo SP', 'SP_Pressao', 0, 3.5, 'N2', 'bar', '0 a 3,5'), ('B1 manual', 'SP_Bomba_Man', 0, 100, 'N1', '%', '0 a 100')],
          (0, 4), 'bar', [('Processo/MV_Bomba', 'MV B1', C_MV)])
E += loop(968, 16, 'Temperatura do TQ-01  (TIC-104 → aquecedor)', 'Processo/PV_Temp_TQ01', 'Processo/SP_Ativo_Temp', 'Processo/MV_Aquecedor', '°C', '', 'Status/Inst_OK_Temp',
          [('Status/PID_Temp_Ativo', 'Malha em automático (PID ligado)', ON, OFF), ('Status/Inst_OK_Temp', 'Instrumento OK', ON, RED)],
          [[('Ligar malha', 'Liga_PID_Temp', 'Ligar o PID de temperatura (aquecedor)?', 'primary'), ('Desligar malha', 'Desliga_PID_Temp', None, 'neutral')]],
          [('Novo SP', 'SP_Temp', 0, 68, 'N1', '°C', '0 a 68'), ('Aquec. man.', 'SP_Aquecedor_Man', 0, 100, 'N1', '%', '0 a 100')],
          (0, 80), '°C', [('Processo/MV_Aquecedor', 'MV aquecedor', C_MV)])
E += loop(968, 512, 'Vazão  (FIC-102 → FV-102  /  FIC-102 → B1)', 'Processo/PV_Vazao', 'Processo/SP_Ativo_Vazao', 'Processo/MV_Valvula', '', '', 'Status/Inst_OK_Vazao',
          [('Status/PID_Valvula_Ativo', 'PID da válvula FV-102 ligado', ON, OFF), ('Status/PID_Vazao_Ativo', 'PID de vazão na bomba B1 ligado', ON, OFF),
           ('Status/Inst_OK_Vazao', 'Instrumento OK', ON, RED)],
          [[('Ligar PID FV-102', 'Liga_PID_Valvula', 'Ligar o PID de vazão na válvula FV-102?', 'primary'), ('Desligar PID FV-102', 'Desliga_PID_Valvula', None, 'neutral')],
           [('Ligar PID B1', 'Liga_PID_Vazao', 'Ligar o PID de vazão na bomba B1?', 'primary'), ('Desligar PID B1', 'Desliga_PID_Vazao', None, 'neutral')]],
          [('Novo SP', 'SP_Vazao', 0, 6000, 'N1', '', '0 a 6000'), ('FV-102 man.', 'SP_Valvula_Man', 0, 100, 'N1', '%', '0 a 100')],
          (0, 6000), 'unid. do VPT10', [('Processo/MV_Valvula', 'MV FV-102', C_MV), ('Processo/PV_Pos_Valvula', 'Posição FV-102', C_MV2)])
E += loop(16, 512, 'Nível do TQ-02  (LIC-101 → B1 / FY102)', 'Processo/PV_Nivel_TQ02', 'Processo/SP_Ativo_Nivel', 'Processo/MV_Bomba', 'L', '', 'Status/Inst_OK_Nivel',
          [('Status/PID_Nivel_Ativo', 'Malha em automático (PID ligado)', ON, OFF), ('Status/Inst_OK_Nivel', 'Instrumento OK', ON, RED)],
          [[('Ligar malha', 'Liga_PID_Nivel', 'Ligar o PID de nível (bomba B1)?', 'primary'), ('Desligar malha', 'Desliga_PID_Nivel', None, 'neutral')]],
          [('Novo SP', 'SP_Nivel', 0, 22, 'N1', 'L', '0 a 22'), ('B1 manual', 'SP_Bomba_Man', 0, 100, 'N1', '%', '0 a 100')],
          (0, 24), 'L', [('Processo/MV_Bomba', 'MV B1', C_MV)])
json.dump([page('Malhas_PID', E, 'Malhas PID: pressão, temperatura, vazão e nível', cur)], open('o_Malhas_PID.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Malhas_PID', len(E))
