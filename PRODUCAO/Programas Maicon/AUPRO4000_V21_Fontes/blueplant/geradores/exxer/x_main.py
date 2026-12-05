# Visão geral (sinóptico) 1920 x 1008
from ui2 import *
cur = load_cur('MainPage')
E = []
PX, PY, PW, PH = 16, 16, 1376, 976
E += panel(PX, PY, PW, PH, 'Sinóptico do processo')
B1 = tag('Status/Bomba_FY102_Ligada'); FV2 = tag('Status/Valvula_FV102_Ativa'); DR = tag('Status/Dreno_VY01_Aberto'); AR = tag('Status/Arrefecimento_Ligado')
# ---------- tubulações (atrás dos equipamentos) ----------
E.append(pipe([(440, 830), (530, 830)], B1))                      # reservatório -> B1
E.append(pipe([(606, 830), (785, 830), (785, 640)], B1))          # B1 -> TQ-01 (fundo)
E.append(pipe([(870, 560), (990, 560)], FV2))                     # TQ-01 -> FV-102
E.append(pipe([(1050, 560), (1100, 560), (1100, 330), (1170, 330)], FV2))  # FV-102 -> TQ-02
E.append(pipe([(1265, 610), (1265, 650)], DR))                    # TQ-02 -> VY-01
E.append(pipe([(1265, 696), (1265, 950), (250, 950), (250, 910)], DR))     # VY-01 -> reservatório
E.append(pipe([(700, 335), (618, 335)], AR))                      # TQ-01 -> FV-105
E.append(pipe([(560, 335), (470, 335)], AR))                      # FV-105 -> trocador
E.append(pipe([(330, 335), (250, 335), (250, 700)], AR))          # trocador -> reservatório
# ---------- reservatório TQ-00 ----------
E.append({**rect(60, 700, 380, 210, VESSEL, EQUIP, 2),
          "Dynamics": [{"Type": "BargraphDynamic", "LinkedValue": tag('IOLink/LT105_Nivel'), "MinValueLink": "0", "MaxValueLink": "400", "BarColor": LEVEL, "Orientation": "VerticalUp"}]})
E.append(text(60, 708, 380, 28, 'Reservatório TQ-00', 19, bold=True, align='Center', font=FT))
E += ledlabel(84, 742, 330, 'Alarmes/LSL105_Nivel_Baixo_Reserv', 'LSL-105 nível baixo', on=RED)
E += lv(84, 790, 'LT-105', 100, '{' + tag('IOLink/LT105_Nivel') + '} mm', 230, ok=tag('Status/LT105_OK'))
E += lv(84, 842, 'TE reserv.', 100, '{' + tag('Processo/TE_Reservatorio') + '} °C', 230, ok=tag('Status/TT105_OK'))
# ---------- bomba B1 / FY102 ----------
E.append(equip_fill({"Type": "Ellipse", "Left": 530, "Top": 792, "Width": 76, "Height": 76, "Stroke": EQUIP, "StrokeThickness": 2}, B1, tag('FY102/Falha')))
E.append({"Type": "Polygon", "Left": 552, "Top": 812, "Width": 36, "Height": 36, "Points": "0,0 36,18 0,36", "Stretch": "None", "Fill": WHITE})
E.append(text(480, 872, 176, 26, 'B1 / FY102', 17, bold=True, align='Center'))
E += lv(486, 902, 'Vel.', 44, '{' + tag('FY102/Vel') + '} %', 120, h=34, size=18)
# ---------- TQ-01 ----------
E.append(rect(700, 240, 170, 400, VESSEL, EQUIP, 2, 26))
E.append(text(700, 252, 170, 30, 'TQ-01', 21, bold=True, align='Center', font=FT))
E += ledlabel(722, 520, 140, 'Status/Aquecedor_Ligado', 'Aquecedor', on=ON)
E.append({"Type": "Path", "Left": 725, "Top": 560, "Width": 120, "Height": 40, "Data": "M0,0 L12,20 L24,0 L36,20 L48,0 L60,20 L72,0 L84,20 L96,0 L108,20 L120,0",
          "Stroke": ORANGE_T, "StrokeThickness": 3, "Fill": "#00000000", "Dynamics": [{"Type": "VisibilityDynamic", "VisibleLink": tag('Status/Aquecedor_Ligado')}]})
# instrumentos do TQ-01
E.append(rect(900, 64, 250, 236, WHITE, BORDER, 1, 4))
E.append(text(914, 72, 220, 24, 'Instrumentos TQ-01', 15, bold=True, color=SUB))
E += lv(914, 102, 'PIT-103', 84, '{' + tag('Processo/PV_Pressao_TQ01') + '} bar', 138, ok=tag('Status/Inst_OK_Pressao'))
E += lv(914, 146, 'TIT-104', 84, '{' + tag('Processo/PV_Temp_TQ01') + '} °C', 138, ok=tag('Status/Inst_OK_Temp'))
E += ledlabel(914, 190, 220, 'Alarmes/PSH103_Pressao_Alta_TQ01', 'PSH-103 pressão alta', on=RED)
E += ledlabel(914, 222, 220, 'Alarmes/TSH104_Temp_Alta_TQ01', 'TSH-104 temp. alta', on=RED)
E += ledlabel(914, 254, 220, 'Alarmes/LSL104_Nivel_Baixo_TQ01', 'LSL-104 nível baixo', on=ORANGE)
# ---------- FV-102 ----------
E.append(equip_fill({"Type": "Polygon", "Left": 990, "Top": 540, "Width": 60, "Height": 40, "Points": "0,0 60,40 60,0 0,40", "Stretch": "None", "Stroke": EQUIP, "StrokeThickness": 2}, FV2))
E.append(rect(1016, 508, 8, 32, EQUIP, EQUIP, 0))
E.append(rect(1001, 494, 38, 16, EQUIP, EQUIP, 0))
E.append(text(960, 586, 120, 26, 'FV-102', 17, bold=True, align='Center'))
E += lv(930, 618, 'Posição', 74, '{' + tag('Processo/PV_Pos_Valvula') + '} %', 140, h=34, size=18, ok=tag('Status/Inst_OK_Valvula'))
E += lv(930, 658, 'FIT-102', 74, '{' + tag('Processo/PV_Vazao') + '}', 140, h=34, size=18, ok=tag('Status/Inst_OK_Vazao'))
# ---------- TQ-02 ----------
E.append({**rect(1170, 250, 190, 360, VESSEL, EQUIP, 2),
          "Dynamics": [{"Type": "BargraphDynamic", "LinkedValue": tag('Processo/PV_Nivel_TQ02'), "MinValueLink": "0", "MaxValueLink": "22", "BarColor": LEVEL, "Orientation": "VerticalUp"}]})
E.append(text(1170, 260, 190, 30, 'TQ-02', 21, bold=True, align='Center', font=FT))
E.append(rect(1166, 56, 210, 180, WHITE, BORDER, 1, 4))
E.append(text(1180, 62, 190, 24, 'Instrumentos TQ-02', 15, bold=True, color=SUB))
E += lv(1180, 92, 'LIT-101', 76, '{' + tag('Processo/PV_Nivel_TQ02') + '} L', 106, ok=tag('Status/Inst_OK_Nivel'))
E += lv(1180, 134, 'TE TQ-02', 76, '{' + tag('Processo/TE_TQ02') + '} °C', 106, ok=tag('Status/TT105_OK'))
E += ledlabel(1180, 176, 90, 'Alarmes/LSH101_Nivel_Alto_TQ02', 'LSH-101', on=RED)
E += ledlabel(1278, 176, 94, 'Status/LSL101_TQ02', 'LSL-101', on=ORANGE)
E.append(text(1180, 204, 190, 22, 'LSH alto · LSL baixo', 13, color=MUTED))
# ---------- VY-01 (dreno) ----------
E.append(equip_fill({"Type": "Polygon", "Left": 1250, "Top": 652, "Width": 30, "Height": 44, "Points": "0,0 30,0 0,44 30,44", "Stretch": "None", "Stroke": EQUIP, "StrokeThickness": 2}, DR))
E.append(text(1290, 662, 90, 26, 'VY-01', 17, bold=True))
# ---------- FV-105, trocador e M1 / FY105 ----------
E.append(equip_fill({"Type": "Polygon", "Left": 560, "Top": 317, "Width": 58, "Height": 36, "Points": "0,0 58,36 58,0 0,36", "Stretch": "None", "Stroke": EQUIP, "StrokeThickness": 2}, AR))
E.append(text(529, 358, 120, 26, 'FV-105', 17, bold=True, align='Center'))
E.append(rect(330, 300, 140, 70, VESSEL, EQUIP, 2))
E.append({"Type": "Path", "Left": 342, "Top": 318, "Width": 116, "Height": 34, "Data": "M0,17 L16,0 L32,34 L48,0 L64,34 L80,0 L96,34 L116,17",
          "Stroke": FLOW, "StrokeThickness": 2.5, "Fill": "#00000000"})
E.append(text(330, 374, 140, 24, 'Trocador', 16, align='Center', color=SUB))
E.append(text(300, 92, 200, 26, 'M1 / FY105', 17, bold=True, align='Center'))
E.append(equip_fill({"Type": "Ellipse", "Left": 368, "Top": 124, "Width": 64, "Height": 64, "Stroke": EQUIP, "StrokeThickness": 2}, AR, tag('FY105/Falha')))
E.append({"Type": "Path", "Left": 381, "Top": 137, "Width": 38, "Height": 38, "Data": "M19,19 L19,0 M19,19 L36,29 M19,19 L2,29", "Stroke": WHITE, "StrokeThickness": 4, "Fill": "#00000000"})
E += lv(446, 138, 'Vel.', 44, '{' + tag('FY105/Vel') + '} %', 120, h=34, size=18)
E += lv(40, 450, 'FTIT-105', 86, '{' + tag('IOLink/FTIT105_Vazao') + '} L/h', 120, h=34, size=18, ok=tag('Status/FTIT105_OK'))
E += lv(40, 492, 'PTT-105', 86, '{' + tag('IOLink/PTT105_Pressao') + '} bar', 120, h=34, size=18, ok=tag('Status/PTT105_OK'))
# ---------- legenda ----------
LX, LY = 830, 724
E.append(rect(LX, LY, 380, 170, WHITE, BORDER, 1, 4))
E.append(text(LX + 14, LY + 8, 340, 24, 'Legenda', 15, bold=True, color=SUB))
E += [rect(LX + 16, LY + 46, 36, 7, FLOW, FLOW, 0), text(LX + 62, LY + 37, 300, 24, 'Tubulação com fluxo', 15)]
E += [rect(LX + 16, LY + 76, 36, 7, PIPE_OFF, PIPE_OFF, 0), text(LX + 62, LY + 67, 300, 24, 'Tubulação parada', 15)]
E += [dot(LX + 24, LY + 102, ON), text(LX + 50, LY + 99, 140, 24, 'Ligado / OK', 15), dot(LX + 196, LY + 102, RED), text(LX + 222, LY + 99, 150, 24, 'Alarme / falha', 15)]
E += [dot(LX + 24, LY + 134, OFF), text(LX + 50, LY + 131, 140, 24, 'Desligado', 15), dot(LX + 196, LY + 134, ORANGE), text(LX + 222, LY + 131, 156, 24, 'Atenção / sinal ruim', 15)]
# ---------- coluna da direita ----------
X, CW = 1408, 496
E += panel(X, 16, CW, 250, 'Comunicação')
E += ledlabel(X + 20, 56, CW - 40, 'Com/ComunicacaoOK', 'CLP 10.0.100.20 (DB30)', on=ON, off=RED)
E += lt(X + 20, 86, 'Vida do CLP', 200, '{' + tag('Com/VidaClp') + '}', 250)
E += lt(X + 20, 116, 'Sem vida há', 200, '{' + tag('Com/SegundosSemVida') + '} s', 250)
E += ledlabel(X + 20, 148, CW - 40, 'Com/AssinaturaOK', 'Assinatura e versão do DB30', on=ON, off=ORANGE)
E += ledlabel(X + 20, 178, CW - 40, 'Status/BP_Comunicacao_OK', 'CLP recebe a vida do supervisório', on=ON, off=ORANGE)
E += ledlabel(X + 20, 208, CW - 40, 'Status/MES_Comunicacao_OK', 'MES comunicando com o CLP', on=ON, off=ORANGE)
Y = 282
E += panel(X, Y, CW, 318, 'Modo e ordem de produção')
E.append(text(X + 20, Y + 60, 170, 24, 'Modo', 16, color=SUB))
E.append(colorby(text(X + 190, Y + 54, 286, 34, '{' + tag('Status/ModoTexto') + '}', 24, bold=True), tag('Status/Modo_Automatico'), [(0, INK), (1, ON)]))
E += lt(X + 20, Y + 94, 'OP em execução', 170, '{' + tag('OP/Numero') + '}', 286)
E += lt(X + 20, Y + 124, 'Estado', 170, '{' + tag('OP/EstadoTexto') + '}', 286)
E += lt(X + 20, Y + 154, 'Etapa', 170, '{' + tag('OP/EtapaTexto') + '}', 286)
E += lt(X + 20, Y + 184, 'Rodada', 170, '{' + tag('OP/Rodada') + '} de {' + tag('OP/Rodadas') + '}', 286)
E += lt(X + 20, Y + 214, 'Motivo da parada', 170, '{' + tag('OP/MotivoTexto') + '}', 286)
E += ledlabel(X + 20, Y + 250, 220, 'Status/Producao_Habilitada', 'Produção habilitada')
E += ledlabel(X + 250, Y + 250, 226, 'Status/OP_Pausada', 'OP em pausa', on=ORANGE)
E += ledlabel(X + 20, Y + 280, 220, 'Status/Pedido_Disponivel', 'Pedido disponível')
E += ledlabel(X + 250, Y + 280, 226, 'Status/Somente_Local', 'Somente local', on=ORANGE)
Y = 616
E += panel(X, Y, CW, 150, 'Malhas PID ligadas')
for i, (t, l) in enumerate([('PID_Pressao_Ativo', 'Pressão (B1)'), ('PID_Temp_Ativo', 'Temperatura'), ('PID_Valvula_Ativo', 'Vazão (FV-102)'),
                            ('PID_Vazao_Ativo', 'Vazão (B1)'), ('PID_Nivel_Ativo', 'Nível (B1)')]):
    E += ledlabel(X + 20 + (i % 2) * 230, Y + 54 + (i // 2) * 30, 226, 'Status/' + t, l)
Y = 782
E += panel(X, Y, CW, 210, 'Alarmes e segurança')
E += ledlabel(X + 20, Y + 54, CW - 40, 'Status/Emergencia_OK', 'Emergência liberada', on=ON, off=RED)
E.append(text(X + 20, Y + 94, 140, 24, 'Alarmes ativos', 16, color=SUB))
E.append(colorby(text(X + 160, Y + 86, 80, 36, '{@Alarm.TotalCount}', 28, bold=True), '@Alarm.TotalCount', [(0, INK), (1, RED)]))
E.append(text(X + 250, Y + 94, 170, 24, 'Não reconhecidos', 16, color=SUB))
E.append(text(X + 420, Y + 88, 56, 32, '{@Alarm.UnAckCount}', 24, bold=True))
E.append(nav(X + 20, Y + 142, 220, 48, 'Ver alarmes', 'Alarmes', 17))
E.append(cmd(X + 256, Y + 142, 220, 48, 'Rearme de falhas', 'Reset_Falhas', 'Enviar rearme de falhas ao CLP?'))
json.dump([page('MainPage', E, 'Visão geral / sinóptico do processo AUPRO4000', cur)], open('o_MainPage.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('MainPage', len(E))
