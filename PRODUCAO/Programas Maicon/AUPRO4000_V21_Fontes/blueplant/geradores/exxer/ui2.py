# Helpers de tela (Canvas) do BlueplantX com a identidade visual Exxer (MIV 2023) e boas praticas ISA-101.
# Layout alvo: monitor 24" Full HD (1920 x 1080): cabecalho 1920 x 72 + conteudo 1920 x 1008.
import json
W, H = 1920, 1008          # area de conteudo
HDR_H = 72                 # altura do cabecalho
T = 'Bancada/'

# ---- paleta (origem: docs/tools/manuais/build.mjs e packages/interface/src/estilo.css) ----
PURPLE = '#FF8036C5'       # Purple Robot (MIV 2023) - marca, destaque de navegacao, titulos
PURPLE_D = '#FF5B2491'     # roxo escuro p/ texto sobre fundo claro roxo
PURPLE_L = '#FFF4ECFB'     # fundo roxo claro (botoes de comando)
TEAL = '#FF45C8BB'         # Blue Skill (MIV 2023)
ON = '#FF1E9A8D'           # ligado / OK (teal escuro da paleta Exxer): cor discreta e constante
OFF = '#FFB9B9C4'          # desligado / parado (cinza)
RED = '#FFD92D20'          # alarme / falha (unica cor forte)
ORANGE = '#FFFF5C29'       # Electrical Orange: atencao / sinal ruim (preenchimentos)
ORANGE_T = '#FFC2410C'     # laranja escuro p/ texto (contraste >= 4,5:1 sobre branco)
INK = '#FF1D1D24'          # texto principal
SUB = '#FF55555F'          # rotulos
MUTED = '#FF6B6B78'        # texto auxiliar
BG = '#FFE4E4EA'           # fundo da pagina (cinza neutro)
PANEL = '#FFF5F5F7'        # paineis (Smart Grey)
BORDER = '#FFC6C6CF'       # bordas
WHITE = '#FFFFFFFF'
EQUIP = '#FF55555F'        # contorno de equipamento
VESSEL = '#FFEDEDF1'       # corpo de tanque
LEVEL = '#FF9DBDE2'        # nivel de liquido (azul atenuado)
FLOW = '#FF3F79B5'         # tubulacao com fluxo
PIPE_OFF = '#FFA3A3AE'     # tubulacao parada

FT = 'Altone, Segoe UI'    # fonte de titulos (MIV 2023)
FB = 'Segoe UI'            # fonte de texto/valores (a mesma da Loja/MES: fonte do sistema)

def tag(p): return '@Tag.' + T + p

def text(x, y, w, h, s, size=16, bold=False, color=INK, align=None, font=FB, weight=None):
    d = {"Type": "TextBlock", "Left": x, "Top": y, "Width": w, "Height": h, "LinkedValue": s, "FontSize": size,
         "FontFamily": font, "TextWrapping": "NoWrap", "Foreground": color}
    if bold: d["FontWeight"] = "Bold"
    if weight: d["FontWeight"] = weight
    if align: d["TextAlignment"] = align
    return d

def okcolor(e, okexpr, good=INK, bad=ORANGE_T):
    e["Dynamics"] = [{"Type": "TextColorDynamic", "LinkedValue": okexpr, "ChangeColorItems": [
        {"Type": "ChangeColorItem", "ChangeLimit": 0, "LimitColor": bad},
        {"Type": "ChangeColorItem", "ChangeLimit": 1, "LimitColor": good}]}]
    return e

def colorby(e, expr, items, kind="TextColorDynamic"):
    e.setdefault("Dynamics", []).append({"Type": kind, "LinkedValue": expr, "ChangeColorItems": [
        {"Type": "ChangeColorItem", "ChangeLimit": l, "LimitColor": c} for l, c in items]})
    return e

def rect(x, y, w, h, fill=PANEL, stroke=BORDER, th=1, r=0, **k):
    d = {"Type": "Rectangle", "Left": x, "Top": y, "Width": w, "Height": h, "Fill": fill, "Stroke": stroke, "StrokeThickness": th}
    if r: d.update({"RadiusX": r, "RadiusY": r})
    d.update(k)
    return d

def panel(x, y, w, h, title=None, right=None):
    e = [rect(x, y, w, h, PANEL, BORDER, 1, 6)]
    if title:
        e.append(rect(x + 16, y + 17, 4, 22, PURPLE, PURPLE, 0))
        e.append(text(x + 28, y + 12, w - 44, 30, title, 20, bold=True, font=FT))
    return e

def vbox(x, y, w, h, s, size=20, ok=None, align='Right', bold=True):
    """Campo de valor (fundo branco). ok: expressao 1=sinal bom; 0 = texto laranja (sinal ruim)."""
    e = [rect(x, y, w, h, WHITE, BORDER, 1, 3)]
    t = text(x + 8, y + (h - size * 1.36) / 2, w - 16, size * 1.36 + 2, s, size, bold=bold, align=align)
    if ok: okcolor(t, ok)
    e.append(t)
    return e

def lv(x, y, label, lw, s, vw, h=36, size=20, lsize=16, ok=None):
    """Rotulo + campo de valor na mesma linha."""
    return [text(x, y + (h - lsize * 1.36) / 2, lw, lsize * 1.36 + 2, label, lsize, color=SUB)] + vbox(x + lw, y, vw, h, s, size, ok)

def lt(x, y, label, lw, s, vw, h=30, size=18, lsize=16, color=INK):
    """Rotulo + valor em texto simples (paineis de estado)."""
    return [text(x, y + (h - lsize * 1.36) / 2, lw, lsize * 1.36 + 2, label, lsize, color=SUB),
            text(x + lw, y + (h - size * 1.36) / 2, vw, size * 1.36 + 2, s, size, bold=True, color=color)]

def led(x, y, expr, on=ON, off=OFF, d=18):
    return {"Type": "Ellipse", "Left": x, "Top": y, "Width": d, "Height": d, "Stroke": EQUIP, "StrokeThickness": 1, "Fill": off,
            "Dynamics": [{"Type": "FillColorDynamic", "LinkedValue": expr, "ChangeColorItems": [
                {"Type": "ChangeColorItem", "ChangeLimit": 0, "LimitColor": off},
                {"Type": "ChangeColorItem", "ChangeLimit": 1, "LimitColor": on}]}]}

def ledlabel(x, y, w, tagp, label, on=ON, off=OFF, size=16, rowh=28, expr=None):
    ex = expr if expr else tag(tagp)
    return [led(x, y + (rowh - 18) / 2, ex, on, off), text(x + 28, y + (rowh - size * 1.36) / 2, w - 28, size * 1.36 + 2, label, size)]

def dot(x, y, c, d=18):
    return {"Type": "Ellipse", "Left": x, "Top": y, "Width": d, "Height": d, "Fill": c, "Stroke": EQUIP, "StrokeThickness": 1}

def _btn(x, y, w, h, label, size, bg, fg, bd, dyn, weight="SemiBold"):
    return {"Type": "Button", "Left": x, "Top": y, "Width": w, "Height": h, "LabelLink": label, "FontSize": size, "FontFamily": FB,
            "FontWeight": weight, "HorizontalContentAlignment": "Center", "VerticalContentAlignment": "Center",
            "Background": bg, "Foreground": fg, "BorderBrush": bd, "BorderThickness": "1,1,1,1", "Dynamics": dyn}

STYLES = {'primary': (PURPLE_L, PURPLE_D, PURPLE), 'neutral': (WHITE, INK, '#FF9A9AA5'), 'danger': ('#FFFDE7E4', '#FFB42318', '#FFB42318')}

def nav(x, y, w, h, label, display, size=17, style='neutral'):
    bg, fg, bd = STYLES[style]
    return _btn(x, y, w, h, label, size, bg, fg, bd,
                [{"Type": "ActionDynamic", "MouseLeftButtonDown": {"Type": "DynamicActionInfo", "ActionType": "OpenDisplay", "ObjectLink": display}}])

def cmd(x, y, w, h, label, cmdtag, confirm=None, size=17, style='primary'):
    """Comando: pulso 1 no tag Cmd/<cmdtag> (ForceChange), com confirmacao opcional. Mesmas ligacoes das telas anteriores."""
    dyn = [{"Type": "ActionDynamic", "ForceChange": True, "MouseLeftButtonDown": {"Type": "DynamicActionInfo", "ActionType": "SetValue",
            "ObjectLink": tag('Cmd/' + cmdtag), "ObjectValueLink": "1"}}]
    if confirm: dyn.append({"Type": "SecurityDynamic", "ConfirmRequired": True, "ConfirmMessage": confirm})
    bg, fg, bd = STYLES[style]
    return _btn(x, y, w, h, label, size, bg, fg, bd, dyn)

def entry(x, y, w, h, sptag, mn, mx, fmt='N1', step='1', unit='', size=18):
    d = {"Type": "NumericTextBox", "Left": x, "Top": y, "Width": w, "Height": h, "LinkedValue": tag('SP/' + sptag), "MinValueLink": str(mn),
         "MaxValueLink": str(mx), "StepLink": step, "FormatLink": fmt, "LabelPosition": "None", "FontSize": size, "FontFamily": FB,
         "HorizontalContentAlignment": "Center", "VerticalContentAlignment": "Center", "Background": WHITE, "Foreground": INK, "BorderBrush": '#FF9A9AA5'}
    if unit: d["CustomUnits"] = ' ' + unit
    return d

def trend(x, y, w, h, pens, ymin, ymax, dur='10m', navc=False, ylabels=5, legend='BottomPanel', size=14):
    """Um eixo por grafico: todas as penas na mesma unidade e na mesma faixa do eixo."""
    ch = []
    for tg, label, color in pens:
        ch.append({"Type": "TrendPen", "LinkedValue": tag(tg), "PenLabel": label, "Stroke": color, "StrokeThickness": 2.5, "Auto": False,
                   "LimitMinMaxValue": True, "MinValue": ymin, "MaxValue": ymax})
    return {"Type": "TrendChart", "Left": x, "Top": y, "Width": w, "Height": h, "Duration": dur, "YMinValue": ymin, "YMaxValue": ymax,
            "YLabels": ylabels, "XLabels": 4, "XGridLines": 6, "YGridLines": ylabels, "LegendPlacement": legend, "VerticalCursor": True,
            "NavigationControls": navc, "Background": WHITE, "Foreground": INK, "BorderBrush": BORDER, "FontSize": size, "FontFamily": FB,
            "Pens": {"Type": "TrendPenList", "Children": ch}}

def pipe(points, flowexpr=None, th=7):
    xs = [p[0] for p in points]; ys = [p[1] for p in points]; L = min(xs); Tp = min(ys)
    pts = ' '.join(f'{p[0]-L},{p[1]-Tp}' for p in points)
    d = {"Type": "Gridline", "Left": L, "Top": Tp, "Width": max(xs) - L or th, "Height": max(ys) - Tp or th, "Points": pts,
         "Stroke": PIPE_OFF, "StrokeThickness": th, "StrokeLineJoin": "Round", "StrokeLineCap": "Round"}
    if flowexpr:
        d["Dynamics"] = [{"Type": "LineColorDynamic", "LinkedValue": flowexpr, "ChangeColorItems": [
            {"Type": "ChangeColorItem", "ChangeLimit": 0, "LimitColor": PIPE_OFF}, {"Type": "ChangeColorItem", "ChangeLimit": 1, "LimitColor": FLOW}]}]
    return d

def equip_fill(e, expr, fault=None):
    """Equipamento: cinza parado, teal ligado, vermelho em falha."""
    if fault:
        items = [(0, OFF), (1, ON), (2, RED)]; ex = expr + ' + 2*' + fault
    else:
        items = [(0, OFF), (1, ON)]; ex = expr
    e["Fill"] = OFF
    return colorby(e, ex, items, "FillColorDynamic")

def page(name, elements, desc, cur, w=W, h=H):
    """cur: display atual (lido do Designer) para manter o code-behind (Contents/NamespaceDeclarations)."""
    d = {"Name": name, "PanelType": "Canvas", "DisplayMode": "Page", "Navigate": True, "Size": f"{w} x {h}", "OnResize": "StretchUniform",
         "Width": w, "Height": h, "Background": BG, "Description": desc, "Elements": elements}
    for k in ("Contents", "NamespaceDeclarations", "IsOpenInterval"):
        if cur and k in cur: d[k] = cur[k]
    # números e datas em pt-BR (1,50 bar; dd/mm/aaaa) também na primeira tela aberta
    c = d.get("Contents") or CB_DEFAULT
    if CULTURE_MARK not in c:
        c = c.replace("public void DisplayOpening() {", "public void DisplayOpening() {" + CULTURE_CODE, 1)
    d["Contents"] = c
    return d

CULTURE_MARK = '// cultura pt-BR'
CULTURE_CODE = ('\r\n\t// cultura pt-BR: números e datas no formato brasileiro (1,50 bar; dd/mm/aaaa)\r\n'
                '\tSystem.Globalization.CultureInfo ci = new System.Globalization.CultureInfo("pt-BR");\r\n'
                '\tSystem.Globalization.CultureInfo.DefaultThreadCurrentCulture = ci;\r\n'
                '\tSystem.Threading.Thread.CurrentThread.CurrentCulture = ci;\r\n'
                '\t@Client.CultureInfo = "pt-BR";')
CB_DEFAULT = ('CSharp\r\npublic void DisplayOpening() {\r\n}\r\npublic void DisplayIsOpen() {\r\n}\r\npublic void DisplayClosing() {\r\n}\r\n'
              '//This method is only called on Dialog displays\r\npublic bool DialogOnOK() {\r\n\treturn true;\r\n}')

def load_cur(name):
    try:
        return json.load(open(f'cur/{name}.json', encoding='utf-8'))['data']['Data'][0]
    except Exception:
        return None
