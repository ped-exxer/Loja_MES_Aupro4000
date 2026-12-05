# Gera o modelo (template) e as telas da IHM KTP700 Basic (800x480) em XML Openness (WinCC classic).
# Uso: python gen_screens.py  -> grava em hmi/*.xml
import itertools, os
from xml.sax.saxutils import escape

OUT = 'hmi'
os.makedirs(OUT, exist_ok=True)
_id = itertools.count(1)
def nid(): return format(next(_id), 'X')

# ------------------------------------------------------------------ estilo
AZUL = '0, 51, 102'; AZUL_CLARO = '214, 228, 242'; FUNDO = '236, 236, 236'; BRANCO = '255, 255, 255'; PRETO = '0, 0, 0'
CINZA = '160, 160, 160'; VERDE = '0, 170, 0'; VERMELHO = '220, 0, 0'; AMARELO = '255, 200, 0'; CINZA_ESC = '90, 90, 90'
FONT = 'Tahoma'

# ------------------------------------------------------------------ esquema XML (ajustável conforme os testes)
SCHEMA = {
    'tagdyn': 'agg',        # 'agg' = <Hmi.Dynamic.TagConnectionDynamic AggregationName="ProcessValue">, 'link' = <LinkList><ProcessValue>
    'handler_rel': 'agg',   # FunctionListEventHandler AggregationName/CompositionName "EventHandler"
    'anim_tag_link': 'Tag', # nome do link da tag nas animações
}

def ml(comp, text, html=True):
    t = escape('<body><p>' + text + '</p></body>') if html else escape(text)
    return (f'<MultilingualText ID="{nid()}" CompositionName="{comp}"><ObjectList><MultilingualTextItem ID="{nid()}" CompositionName="Items">'
            f'<AttributeList><Culture>en-US</Culture><Text>{t}</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>')

def font(size=13, style='Regular'):
    return (f'<Hmi.Globalization.MultiLingualFont ID="{nid()}" CompositionName="Font"><ObjectList><Hmi.Globalization.FontItem ID="{nid()}" CompositionName="Items">'
            f'<AttributeList><Culture>en-US</Culture><FontFamily>{FONT}</FontFamily><FontSize>{size}</FontSize><FontStyle>{style}</FontStyle></AttributeList>'
            f'</Hmi.Globalization.FontItem></ObjectList></Hmi.Globalization.MultiLingualFont>')

def attrs(d): return ('<AttributeList>' + ''.join(f'<{k}>{v}</{k}>' for k, v in d.items()) + '</AttributeList>') if d else ''

def obj(typ, rel, d=None, children='', links='', agg=False):
    r = f'AggregationName="{rel}"' if agg else f'CompositionName="{rel}"'
    return (f'<{typ} ID="{nid()}" {r}>{attrs(d)}' + (f'<LinkList>{links}</LinkList>' if links else '')
            + (f'<ObjectList>{children}</ObjectList>' if children else '') + f'</{typ}>')

def link(el, name): return f'<{el} TargetID="@OpenLink"><Name>{escape(name)}</Name></{el}>'

def item(typ, d, objs='', links=''): return obj('Hmi.Screen.' + typ, 'ScreenItems', d, objs, links)

_names = {}
def oname(prefix):
    _names[prefix] = _names.get(prefix, 0) + 1
    return f'{prefix}_{_names[prefix]}'

def geo(l, t, w, h, prefix): return {'ObjectName': oname(prefix), 'Left': l, 'Top': t, 'Width': w, 'Height': h}

# ---- dinâmicas
def tagdyn(prop, tag):
    if SCHEMA['tagdyn'] == 'agg':
        return obj('Hmi.Dynamic.TagConnectionDynamic', prop, {'Indirect': 'false'}, links=link('Tag', tag), agg=True), ''
    return '', link(prop, tag)

def fentry(func, params):
    ps = ''
    for pn, pv in params:
        if isinstance(pv, tuple) and pv[0] == 'tag':
            ps += obj('Hmi.Event.FunctionListEntryParameter', 'Parameters', {'Name': pn}, links=link('Tag', pv[1]))
        else:
            ps += obj('Hmi.Event.FunctionListEntryParameter', 'Parameters', {'Name': pn, 'Value': pv})
    return obj('Hmi.Event.FunctionListEntry', 'FunctionListEntries', {'Name': func}, ps)

def event(name, entries):
    h = obj('Hmi.Event.FunctionListEventHandler', 'EventHandler', None, entries, agg=(SCHEMA['handler_rel'] == 'agg'))
    return obj('Hmi.Event.Event', 'Events', {'Name': name}, h)

def ev_nav(screen): return event('Click', fentry('ActivateScreen', [('Screen name', screen), ('Object number', '0')]))
def ev_invert(tag): return event('Click', fentry('InvertBit', [('Tag', ('tag', tag))]))
def ev_setbit(tag): return event('Press', fentry('SetBit', [('Tag', ('tag', tag))]))

def anim_bit(tag, color0, color1):
    # animação de aparência por bit (lâmpada)
    return obj('Hmi.Dynamic.SingleBitAppearanceAnimation', 'Animations', None, links=link(SCHEMA['anim_tag_link'], tag))

# ---- objetos de tela
def text(l, t, w, h, s, size=13, bold=False, fore=PRETO, back=None, align='Left', border=0):
    d = geo(l, t, w, h, 'Txt')
    d.update({'ForeColor': fore, 'HorizontalAlignment': align, 'VerticalAlignment': 'Middle', 'BorderWidth': border})
    if back: d.update({'BackColor': back, 'BackFillStyle': 'Solid'})
    else: d.update({'BackFillStyle': 'Transparent'})
    return item('TextField', d, font(size, 'Bold' if bold else 'Regular') + ml('Text', s))

def rect(l, t, w, h, back, border=1, bcolor=CINZA):
    d = geo(l, t, w, h, 'Ret'); d.update({'BackColor': back, 'BorderColor': bcolor, 'BorderWidth': border})
    return item('Rectangle', d)

def iofield(l, t, w, h, tag, mode='Output', fmt='s9999.9', size=14):
    d = geo(l, t, w, h, 'IO'); d.update({'Mode': mode, 'FormatPattern': fmt, 'HorizontalAlignment': 'Right'})
    if mode == 'Input' or mode == 'InputOutput': d.update({'BackColor': BRANCO})
    o, lk = tagdyn('ProcessValue', tag)
    return item('IOField', d, font(size, 'Bold') + o, lk)

def button(l, t, w, h, label, ev, size=13, back=None):
    d = geo(l, t, w, h, 'Btn'); d.update({'Mode': 'Text'})
    if back: d.update({'BackColor': back})
    return item('Button', d, font(size, 'Bold') + ml('TextOff', label) + ml('TextOn', label) + ev)

def lamp(l, t, tag, color1=VERDE, color0=CINZA, r=11):
    d = geo(l, t, 2 * r, 2 * r, 'Lamp'); d.update({'Radius': r, 'BackColor': color0, 'BorderColor': CINZA_ESC})
    return item('Circle', d, anim_bit(tag, color0, color1))

def alarmview(l, t, w, h):
    return item('AlarmViewBasic', geo(l, t, w, h, 'Alarmes'))

# ------------------------------------------------------------------ documentos
HDR = '<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
def layer(items): return obj('Hmi.Screen.ScreenLayer', 'Layers', {'Index': 0}, ''.join(items))

def screen_xml(name, number, items, template='Modelo_AUPRO'):
    a = {'BackColor': FUNDO, 'Height': 480, 'Name': name, 'Number': number, 'Width': 800}
    lk = f'<LinkList>{link("Template", template)}</LinkList>' if template else ''
    return HDR + f'<Hmi.Screen.Screen ID="0">{attrs(a)}{lk}<ObjectList>{layer(items)}</ObjectList></Hmi.Screen.Screen>\n</Document>\n'

def template_xml(name, items):
    a = {'BackColor': FUNDO, 'Name': name}
    return HDR + f'<Hmi.Screen.ScreenTemplate ID="0">{attrs(a)}<ObjectList>{layer(items)}</ObjectList></Hmi.Screen.ScreenTemplate>\n</Document>\n'

SCREENS = [('01_Visao_Geral', 'Visão geral'), ('02_Inversores', 'Inversores'), ('03_Malhas_PID', 'Malhas PID'),
           ('04_Instrumentos', 'Instrumentos'), ('05_Energia', 'Energia'), ('06_Alarmes', 'Alarmes')]

def title(s):  # título da tela, sobre a faixa azul do modelo
    return text(250, 4, 400, 36, s, size=18, bold=True, fore=BRANCO, align='Left')

# ---- modelo comum: faixa superior + navegação inferior
def build_template():
    it = [rect(0, 0, 800, 44, AZUL, 0, AZUL),
          text(8, 4, 230, 36, 'AUPRO4000', size=20, bold=True, fore=BRANCO),
          text(640, 4, 120, 36, 'Emergência', size=12, fore=BRANCO, align='Right'),
          lamp(768, 11, 'St_Emergencia_OK', VERDE, VERMELHO),
          rect(0, 424, 800, 56, AZUL, 0, AZUL)]
    for i, (scr, lbl) in enumerate(SCREENS):
        it.append(button(4 + i * 133, 428, 127, 48, lbl, ev_nav(scr), size=13))
    return template_xml('Modelo_AUPRO', it)

# ---- linhas utilitárias
def row_value(y, label, tag, unit, x=20, wl=200, wv=110, fmt='s9999.9', mode='Output'):
    return [text(x, y, wl, 30, label, size=14), iofield(x + wl + 5, y, wv, 30, tag, mode, fmt), text(x + wl + wv + 12, y, 60, 30, unit, size=14)]

def panel(x, y, w, h, caption):
    return [rect(x, y, w, h, BRANCO, 1, CINZA), text(x + 1, y + 1, w - 2, 28, caption, size=14, bold=True, fore=BRANCO, back=AZUL)]

# ---- 01 Visão geral
def build_01():
    it = [title('Visão geral do processo')]
    it += panel(8, 52, 380, 366, 'Processo')
    y = 92
    for lbl, tag, un in [('Nível TQ-02', 'St_PV_Nivel_L', 'L'), ('Vazão', 'St_PV_Vazao', ''), ('Pressão TQ-01', 'St_PV_Pressao', 'bar'),
                         ('Temperatura TQ-01', 'St_PV_Temp_C', '°C'), ('Posição FV102', 'St_PV_Pos_Valvula_Pct', '%')]:
        it += row_value(y, lbl, tag, un, x=18, wl=170, wv=110); y += 42
    it += [text(18, y + 4, 300, 26, 'Permissão bomba', size=13), lamp(330, y + 6, 'St_Permissao_Bomba')]
    it += [text(18, y + 34, 300, 26, 'Permissão aquecedor', size=13), lamp(330, y + 36, 'St_Permissao_Aquecedor')]
    it += panel(396, 52, 396, 366, 'Equipamentos')
    y = 90
    for lbl, st, val, cmd in [('Bomba FY102', 'St_Bomba_FY102_Ligada', 'FY102_Vel_Pct', 'Cmd_Liga_Bomba_FY102'),
                              ('Ventilador FY105', 'St_Arrefecimento_Ligado', 'FY105_Vel_Pct', 'Cmd_Liga_Arrefecimento'),
                              ('Aquecedor TZ104', 'St_Aquecedor_Ligado', 'St_MV_Aquecedor_Pct', 'Cmd_Liga_Aquecedor'),
                              ('Dreno VY01', 'St_Dreno_VY01_Aberto', None, 'Cmd_Abre_Dreno_VY01')]:
        it += [lamp(406, y + 12, st), text(434, y + 4, 160, 40, lbl, size=14, bold=True)]
        if val: it += [iofield(596, y + 9, 70, 30, val, fmt='s999.9'), text(668, y + 9, 22, 30, '%', size=14)]
        it += [button(694, y, 90, 48, 'Liga/Desl.', ev_invert(cmd), size=12)]
        y += 62
    it += [text(406, y + 6, 280, 30, 'Modo automático da bomba (PID)', size=13), lamp(700, y + 10, 'St_Modo_Auto_Bomba')]
    it += [text(406, y + 40, 380, 40, 'Liga/Desl. inverte o comando. Emergência ou intertravamento desligam e exigem novo comando.', size=11, fore=CINZA_ESC)]
    return screen_xml('01_Visao_Geral', 1, it)

# ---- 02 Inversores
def build_02():
    it = [title('Inversores G120 (PROFIBUS)')]
    for k, (inv, nome, cmd, stl, spv, mv, extra) in enumerate([
            ('FY102', 'Bomba B1 - FY102', 'Cmd_Liga_Bomba_FY102', 'St_Bomba_FY102_Ligada', 'SP_Bomba_Man_Pct', 'St_MV_Bomba_Pct', None),
            ('FY105', 'Ventilador M1 - FY105', 'Cmd_Liga_Arrefecimento', 'St_Arrefecimento_Ligado', 'SP_Arrefecimento_Pct', 'St_MV_Arrefecimento_Pct',
             ('Abertura FV105', 'SP_FV105_Abertura_Pct'))]):
        x = 8 + k * 396; w = 388
        it += panel(x, 52, w, 366, nome)
        y = 88
        for lbl, tag, c1 in [('Pronto', f'{inv}_Pronto', VERDE), ('Operando', f'{inv}_Operando', VERDE), ('Falha', f'{inv}_Falha', VERMELHO),
                             ('Alarme', f'{inv}_Alarme', AMARELO), ('Comunicação OK', f'{inv}_Comunicacao_OK', VERDE), ('Falha pelo contato', f'{inv}_Falha_Contato', VERMELHO)]:
            it += [lamp(x + 12, y + 3, tag, c1), text(x + 40, y, 170, 28, lbl, size=13)]
            y += 32
        y2 = 88
        it += [text(x + 205, y2, 175, 24, 'Velocidade real', size=12), iofield(x + 205, y2 + 24, 110, 30, f'{inv}_Vel_Pct', fmt='s999.9'), text(x + 318, y2 + 24, 30, 30, '%', size=14)]
        it += [text(x + 205, y2 + 60, 175, 24, 'Referência enviada', size=12), iofield(x + 205, y2 + 84, 110, 30, mv, fmt='s999.9'), text(x + 318, y2 + 84, 30, 30, '%', size=14)]
        it += [text(x + 205, y2 + 120, 175, 24, 'Velocidade desejada', size=12), iofield(x + 205, y2 + 144, 110, 30, spv, mode='Input', fmt='s999.9'), text(x + 318, y2 + 144, 30, 30, '%', size=14)]
        yb = 290
        if extra:
            it += [text(x + 12, yb, 150, 30, extra[0], size=13), iofield(x + 170, yb, 90, 30, extra[1], mode='Input', fmt='s999.9'), text(x + 263, yb, 30, 30, '%', size=14)]
        it += [lamp(x + 12, 344, stl), text(x + 40, 340, 120, 30, 'Ligado', size=13), button(x + 170, 332, 200, 48, 'Liga / Desliga', ev_invert(cmd))]
    it += [button(300, 372, 200, 44, 'Reset de falhas', ev_setbit('Cmd_Reset_Falhas'), back='255, 220, 120')]
    return screen_xml('02_Inversores', 2, it)

# ---- 03 Malhas PID
def build_03():
    it = [title('Malhas PID')]
    it += [rect(8, 52, 784, 250, BRANCO, 1, CINZA)]
    hx = [(16, 'Malha'), (196, 'Liga'), (300, 'Ativa'), (350, 'Setpoint'), (470, 'Valor (PV)'), (590, 'Saída (MV %)')]
    it += [text(x, 56, 120, 26, h, size=13, bold=True, fore=AZUL) for x, h in hx]
    y = 86
    for nome, cmd, st, sp, pv, mv, un in [('Nível TQ-02 (L)', 'Cmd_PID_Nivel', 'St_PID_Nivel_Ativo', 'SP_Nivel_L', 'St_PV_Nivel_L', 'St_MV_Bomba_Pct', 'L'),
                                          ('Pressão TQ-01 (bar)', 'Cmd_PID_Pressao', 'St_PID_Pressao_Ativo', 'SP_Pressao', 'St_PV_Pressao', 'St_MV_Bomba_Pct', 'bar'),
                                          ('Vazão (bomba)', 'Cmd_PID_Vazao', 'St_PID_Vazao_Ativo', 'SP_Vazao', 'St_PV_Vazao', 'St_MV_Bomba_Pct', ''),
                                          ('Temperatura (°C)', 'Cmd_PID_Temp', 'St_PID_Temp_Ativo', 'SP_Temp_C', 'St_PV_Temp_C', 'St_MV_Aquecedor_Pct', '°C'),
                                          ('Vazão (válvula FV102)', 'Cmd_PID_Valvula', 'St_PID_Valvula_Ativo', 'SP_Vazao', 'St_PV_Vazao', 'St_MV_Valvula_Pct', '')]:
        it += [text(16, y, 175, 36, nome, size=13), button(196, y - 2, 96, 40, 'Liga/Desl.', ev_invert(cmd), size=12), lamp(304, y + 7, st),
               iofield(350, y + 3, 105, 30, sp, mode='Input'), iofield(470, y + 3, 105, 30, pv), iofield(590, y + 3, 105, 30, mv, fmt='s999.9')]
        y += 42
    it += [rect(8, 306, 784, 112, BRANCO, 1, CINZA), text(16, 308, 400, 26, 'Valores em manual', size=13, bold=True, fore=AZUL)]
    it += [text(16, 338, 160, 30, 'Bomba FY102', size=13), iofield(176, 338, 80, 30, 'SP_Bomba_Man_Pct', mode='Input', fmt='s999.9'), text(258, 338, 20, 30, '%', size=13),
           text(290, 338, 150, 30, 'Aquecedor', size=13), iofield(440, 338, 80, 30, 'SP_Aquecedor_Man_Pct', mode='Input', fmt='s999.9'), text(522, 338, 20, 30, '%', size=13),
           text(16, 378, 160, 30, 'Válvula FV102', size=13), iofield(176, 378, 80, 30, 'SP_Valvula_Man_Pct', mode='Input', fmt='s999.9'), text(258, 378, 20, 30, '%', size=13),
           button(290, 372, 150, 40, 'FV102 manual', ev_invert('Cmd_Valvula_FV102_Man'), size=12), lamp(448, 381, 'St_Valvula_FV102_Ativa'),
           text(560, 336, 228, 80, 'Só uma malha (nível, pressão ou vazão) pode comandar a bomba.', size=11, fore=CINZA_ESC)]
    return screen_xml('03_Malhas_PID', 3, it)

# ---- 04 Instrumentos
def build_04():
    it = [title('Instrumentos PROFIBUS PA (Vivace)')]
    it += panel(8, 52, 784, 270, 'Valores e qualidade do sinal (status PA)')
    y = 92
    for nome, pv, un, ok in [('VPT11 - Nível TQ-02', 'St_PV_Nivel_L', 'L', 'St_Inst_OK_Nivel'), ('VPT11 - Pressão TQ-01', 'St_PV_Pressao', 'bar', 'St_Inst_OK_Pressao'),
                             ('VPT10 - Vazão', 'St_PV_Vazao', '', 'St_Inst_OK_Vazao'), ('VTT10 - Temperatura TQ-01', 'St_PV_Temp_C', '°C', 'St_Inst_OK_Temp'),
                             ('VVP10 - Posição FV102', 'St_PV_Pos_Valvula_Pct', '%', 'St_Inst_OK_Valvula')]:
        it += [text(18, y, 280, 32, nome, size=14), iofield(300, y + 1, 120, 30, pv), text(424, y + 1, 50, 30, un, size=14),
               lamp(500, y + 5, ok, VERDE, VERMELHO), text(530, y, 250, 32, 'Status bom (verde) / ruim (vermelho)', size=11, fore=CINZA_ESC)]
        y += 44
    it += panel(8, 328, 784, 90, 'IO-Link (AL1306)')
    it += [text(18, 362, 760, 50, 'Valores IO-Link ainda em unidades brutas: escala a definir (TODO) conforme a IODD de cada sensor.', size=12, fore=CINZA_ESC)]
    return screen_xml('04_Instrumentos', 4, it)

# ---- 05 Energia (PM5340, sem tags ainda)
def build_05():
    it = [title('Energia - medidor PM5340')]
    it += panel(8, 52, 784, 366, 'Grandezas elétricas')
    it += [text(18, 86, 760, 30, 'Aguardando bloco do medidor PM5340: campos ainda sem tag.', size=14, bold=True, fore=VERMELHO)]
    grand = [('Tensão', 'V'), ('Corrente', 'A'), ('Potência ativa', 'kW'), ('Potência reativa', 'kVAR'), ('Potência aparente', 'kVA'),
             ('Fator de potência', ''), ('Frequência', 'Hz'), ('Energia ativa', 'kWh')]
    for i, (g, u) in enumerate(grand):
        col, row = divmod(i, 4)
        x = 18 + col * 390; y = 128 + row * 52
        it += [text(x, y, 180, 36, g, size=14), text(x + 185, y + 2, 120, 32, '----', size=14, bold=True, back=AZUL_CLARO, align='Right', border=1),
               text(x + 310, y + 2, 60, 32, u, size=14)]
    it += [text(18, 345, 200, 36, 'Comunicação', size=14), text(203, 347, 120, 32, '----', size=14, bold=True, back=AZUL_CLARO, align='Center', border=1)]
    return screen_xml('05_Energia', 5, it)

# ---- 06 Alarmes
def build_06():
    it = [title('Alarmes'), alarmview(8, 52, 784, 366)]
    return screen_xml('06_Alarmes', 6, it)

def main():
    files = {'Modelo_AUPRO.xml': build_template(), '01_Visao_Geral.xml': build_01(), '02_Inversores.xml': build_02(),
             '03_Malhas_PID.xml': build_03(), '04_Instrumentos.xml': build_04(), '05_Energia.xml': build_05(), '06_Alarmes.xml': build_06()}
    for fn, x in files.items():
        open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(x)
    print('ok', list(files))

if __name__ == '__main__':
    main()
