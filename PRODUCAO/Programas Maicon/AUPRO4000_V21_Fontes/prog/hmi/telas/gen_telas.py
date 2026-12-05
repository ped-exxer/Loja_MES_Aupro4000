# -*- coding: utf-8 -*-
"""Gera as telas da IHM KTP700 Basic (HMI_1) do AUPRO4000 em SimaticML V21 (Openness).

Usa SOMENTE construções verificadas no V21 (importação + compilação em projeto descartável):
  Screen/ScreenTemplate + ScreenLayer(Index 0), TextField (MultilingualText "Text"), Rectangle, Circle,
  IOField (Property ProcessValue -> TagConnectionDynamic), Button (TextOff + Events Click/Press/Release
  com FunctionListEntry SetBit/ResetBit/ActivateScreen; parâmetros de tela/tag em LinkList @OpenLink),
  RangeAppearanceAnimation (faixas 0/0 e 1/1) nas lâmpadas.
  05/12/2026 (tela Produção, compilada no projeto): SymbolicIOField (saída, LinkList TextList), listas de texto
  (ListRange Decimal, entradas From/To), várias funções no mesmo evento (SetBit + ActivateScreen), tags com
  LinearScaling (ms -> s). NÃO usar SingleBitVisibilityAnimation com tag Bool: importa, mas a compilação do
  KTP700 Basic dá "invalid properties".

Estilo plano: retângulos com RoundCornerHeight/Width = 0 (o padrão do TIA é 20, que arredondava os cantos dos
painéis), botões com CornerStyle Pointed e IOFields/botões com UseDesignColorSchema = false (cores próprias,
fundo sólido, borda sólida de 1 px, sem gradiente).

Identidade visual (04/12/2026): cores da empresa (roxo #8036C5, Blue Skill #45C8BB, laranja #FF5C29) e logo no
cabeçalho do modelo: Hmi.Screen.GraphicView com Picture -> gráfico "Logo_Cabecalho" da coleção de gráficos do
projeto (Logo_Cabecalho.xml + "Logo_Cabecalho files\\DefaultImageStream.png", importados ANTES do modelo).

Revisão 05/12/2026 (tarde): tela Produção simplificada (seletor Automático | Manual com o modo ativo destacado por
RangeAppearanceAnimation no botão, só 3 indicações de estado, etapa em letra grande e a receita numa linha);
"Somente local" saiu da Produção e virou um botão alternado (InvertBit + cor pela animação) no painel
Equipamentos da 01; rótulos sem borda (TextField BorderWidth 0) e campos de valor num padrão único
(leitura = cinza-claro sem borda; editável = branco com borda cinza clara), sem zeros à esquerda
(ShowLeadingZeros false) e com a unidade separada por espaço.

Uso: python gen_telas.py <arquivo IHM_DB_IHM.xml de origem> <pasta de saída> [--fonts]
"""
import os
import re
import shutil
import sys
from xml.sax.saxutils import escape

CULT = "en-US"   # idioma do projeto (as exportações do projeto do usuário usam en-US)

# ---------------------------------------------------------------- cores
# Paleta da empresa (04/12/2026): PURPLE ROBOT #8036C5, BLUE SKILL #45C8BB, ELECTRICAL ORANGE #FF5C29.
P_PURPLE = (128, 54, 197)     # #8036C5
P_BLUE = (69, 200, 187)       # #45C8BB
P_ORANGE = (255, 92, 41)      # #FF5C29
C_HDR = P_PURPLE              # cabeçalho
C_NAV = (72, 28, 116)         # barra de navegação (roxo escuro, derivado do #8036C5)
C_NAV_ACTIVE = P_BLUE         # marca do botão da tela atual
C_BG = (240, 240, 244)        # fundo das telas
C_PANEL = (255, 255, 255)
C_PBORDER = (196, 196, 206)
C_PTITLE = P_PURPLE           # faixa de título dos painéis (texto branco)
C_ALARM = P_ORANGE            # destaque de alarme/aviso
C_TXT = (30, 30, 30)
C_WHITE = (255, 255, 255)
# lâmpadas: semântica ISA-101 mantida (verde = ligado/OK, vermelho = falha/emergência, cinza = desligado)
C_OFF = (190, 190, 190)
C_GREEN = (0, 176, 80)
C_RED = (220, 0, 0)
C_YELLOW = (255, 192, 0)
# estilo plano (cantos retos, borda sólida de 1 px, sem gradiente/3D)
C_BTN = (255, 255, 255)       # fundo dos botões (branco)
C_BTN_BORDER = P_PURPLE       # borda roxa
C_BTN_TXT = P_PURPLE          # texto roxo
C_NAV_BTN_BORDER = (200, 180, 228)
# Campos de valor (05/12/2026, revisão das bordas): padrão único em todas as telas.
#   valor só de leitura (Output) = fundo cinza-claro, SEM borda;
#   valor editável (InOutput)    = fundo branco com borda cinza clara de 1 px (o operador vê onde pode tocar).
# Rótulos (TextField) sem borda: o TextField do WinCC vem com BorderWidth 1 e BorderColor preto quando o XML
# não informa, e era isso a "moldura preta fina" em volta dos textos.
C_IO = (238, 238, 243)        # fundo dos valores de leitura
C_IO_BORDER = C_IO            # (sem borda: BorderWidth 0)
C_IO_IN = (255, 255, 255)     # fundo dos valores editáveis
C_IO_IN_BORDER = (196, 196, 208)
UNIT_SEP = " "                # unidade separada do número por um espaço ("12.5 L", não "12.5L")
# logo (gráfico do projeto) no cabeçalho do modelo
LOGO_GRAPHIC = "Logo_Cabecalho"
LOGO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logo", "logo_ihm_cabecalho_59x40.png")
LOGO_RECT = (8, 4, 59, 40)    # x, y, w, h (cabeçalho de 48 px)
TITLE_X = 76                  # título da tela à direita do logo

def rgb(c):
    return "%d, %d, %d" % c

SCREENS = [
    ("01_Visao_Geral", 11, "Visão geral"),
    ("02_Inversores", 12, "Inversores"),
    ("03_Malhas_PID", 13, "Malhas PID"),
    ("04_Instrumentos", 14, "Instrumentos"),
    ("05_Energia", 15, "Energia"),
    ("06_Alarmes", 16, "Alarmes"),
    ("07_Producao", 17, "Produção"),     # 05/12/2026: sequência da OP com o MES
    ("08_Confirma_Abortar", 18, "Abortar OP"),   # confirmação do Abortar OP (fora da barra de navegação)
]
# Ordem dos botões da barra de navegação (a Produção logo depois da Visão geral, por ser a tela de operação).
NAV = ["01_Visao_Geral", "07_Producao", "02_Inversores", "03_Malhas_PID", "04_Instrumentos", "05_Energia", "06_Alarmes"]
NAV_X0, NAV_STEP, NAV_W = 4, 114, 110   # 7 botões de 110 px (antes 6 de 127 px, passo 133)
TEMPLATE = "Modelo_AUPRO"
TAGS_PROD = "Tags_Producao"            # tabela de tags nova (DB_IHM.Cmd 1.3..1.7, DB_OP.Status/Pedido/Alarme, alarmes novos)
TL_ETAPA = "TL_Etapa_OP"               # listas de texto da tela Produção
TL_MOTIVO = "TL_Motivo_Pausa"
USE_FONTS = False


class Doc:
    """Monta um documento com IDs hexadecimais únicos."""

    def __init__(self):
        self.n = 0
        self.items = []

    def id(self):
        self.n += 1
        return "%X" % self.n

    def mltext(self, comp, txt):
        body = "<body><p>%s</p></body>" % escape(txt)
        return ('<MultilingualText ID="%s" CompositionName="%s"><ObjectList>'
                '<MultilingualTextItem ID="%s" CompositionName="Items"><AttributeList><Culture>%s</Culture>'
                '<Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText>'
                % (self.id(), comp, self.id(), CULT, escape(body)))

    def font(self, size, bold):
        if not USE_FONTS:
            return ""
        return ('<Hmi.Globalization.MultiLingualFont ID="%s" CompositionName="Font"><ObjectList>'
                '<Hmi.Globalization.FontItem ID="%s" CompositionName="Items"><AttributeList><Culture>%s</Culture>'
                '<FontFamily>Tahoma</FontFamily><FontSize>%d</FontSize><FontStyle>%s</FontStyle></AttributeList>'
                '</Hmi.Globalization.FontItem></ObjectList></Hmi.Globalization.MultiLingualFont>'
                % (self.id(), self.id(), CULT, size, "Bold" if bold else "Regular"))

    # ------------------------------------------------------------ objetos
    def rect(self, name, x, y, w, h, back, border=None, bw=1):
        border = border or back
        self.items.append(
            '<Hmi.Screen.Rectangle ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle><BorderColor>%s</BorderColor><BorderWidth>%d</BorderWidth>'
            '<EdgeStyle>Solid</EdgeStyle><Height>%d</Height><Left>%d</Left><ObjectName>%s</ObjectName>'
            '<RoundCornerHeight>0</RoundCornerHeight><RoundCornerWidth>0</RoundCornerWidth><Top>%d</Top>'
            '<UseDesignColorSchema>false</UseDesignColorSchema><Width>%d</Width>'
            '</AttributeList></Hmi.Screen.Rectangle>'
            % (self.id(), rgb(back), rgb(border), bw, h, x, name, y, w))

    def text(self, name, x, y, w, h, txt, fore=C_TXT, align="Left", size=None, bold=False):
        fnt = self.font(size or 16, bold) if (size or bold) else ""
        self.items.append(
            '<Hmi.Screen.TextField ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<BackFillStyle>Transparent</BackFillStyle><BorderWidth>0</BorderWidth><FitToLargest>false</FitToLargest>'
            '<ForeColor>%s</ForeColor><Height>%d</Height><HorizontalAlignment>%s</HorizontalAlignment>'
            '<Left>%d</Left><ObjectName>%s</ObjectName><Top>%d</Top>'
            '<UseDesignColorSchema>false</UseDesignColorSchema><VerticalAlignment>Middle</VerticalAlignment>'
            '<Width>%d</Width></AttributeList><ObjectList>%s%s</ObjectList></Hmi.Screen.TextField>'
            % (self.id(), rgb(fore), h, align, x, name, y, w, fnt, self.mltext("Text", txt)))

    def _valstyle(self, inout):
        """Padrão único dos campos de valor: (fundo, borda, largura da borda)."""
        return (C_IO_IN, C_IO_IN_BORDER, 1) if inout else (C_IO, C_IO_BORDER, 0)

    def symio(self, name, x, y, w, tag, textlist, h=30, size=None, bold=False, back=None):
        """Campo de E/S simbólico (só saída): mostra o texto da lista de texto para o valor da tag."""
        bk, bc, bw = self._valstyle(False)
        bk = back or bk
        bc = back or bc
        fnt = self.font(size or 16, bold) if (size or bold) else ""
        self.items.append(
            '<Hmi.Screen.SymbolicIOField ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle><BorderColor>%s</BorderColor><BorderWidth>%d</BorderWidth>'
            '<CornerRadius>0</CornerRadius><EdgeStyle>Solid</EdgeStyle><ForeColor>%s</ForeColor>'
            '<Height>%d</Height><HorizontalAlignment>Left</HorizontalAlignment><Left>%d</Left><Mode>Output</Mode>'
            '<ObjectName>%s</ObjectName><Top>%d</Top><UseDesignColorSchema>false</UseDesignColorSchema>'
            '<VerticalAlignment>Middle</VerticalAlignment><Width>%d</Width></AttributeList>'
            '<LinkList><TextList TargetID="@OpenLink"><Name>%s</Name></TextList></LinkList><ObjectList>%s'
            '<Hmi.Screen.Property ID="%s" CompositionName="Properties"><AttributeList><Name>ProcessValue</Name></AttributeList><ObjectList>'
            '<Hmi.Dynamic.TagConnectionDynamic ID="%s" CompositionName="Dynamic"><AttributeList><Indirect>false</Indirect></AttributeList>'
            '<LinkList><Tag TargetID="@OpenLink"><Name>%s</Name></Tag></LinkList></Hmi.Dynamic.TagConnectionDynamic>'
            '</ObjectList></Hmi.Screen.Property></ObjectList></Hmi.Screen.SymbolicIOField>'
            % (self.id(), rgb(bk), rgb(bc), bw, rgb(C_TXT), h, x, name, y, w, textlist, fnt, self.id(), self.id(), tag))

    def io(self, name, x, y, w, tag, fmt, unit="", inout=False, h=30, align="Right", size=None, bold=False):
        """Campo de valor: sem zeros à esquerda e unidade separada do número por um espaço."""
        bk, bc, bw = self._valstyle(inout)
        fnt = self.font(size or 16, bold) if (size or bold) else ""
        un = (UNIT_SEP + unit) if unit else ""
        self.items.append(
            '<Hmi.Screen.IOField ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle><BorderColor>%s</BorderColor><BorderWidth>%d</BorderWidth>'
            '<CornerRadius>0</CornerRadius><EdgeStyle>Solid</EdgeStyle><ForeColor>%s</ForeColor>'
            '<FormatPattern>%s</FormatPattern><Height>%d</Height><HorizontalAlignment>%s</HorizontalAlignment>'
            '<Left>%d</Left><Mode>%s</Mode><ObjectName>%s</ObjectName><ShowLeadingZeros>false</ShowLeadingZeros>'
            '<Top>%d</Top><Unit>%s</Unit>'
            '<UseDesignColorSchema>false</UseDesignColorSchema><VerticalAlignment>Middle</VerticalAlignment>'
            '<Width>%d</Width></AttributeList><ObjectList>%s'
            '<Hmi.Screen.Property ID="%s" CompositionName="Properties"><AttributeList><Name>ProcessValue</Name></AttributeList><ObjectList>'
            '<Hmi.Dynamic.TagConnectionDynamic ID="%s" CompositionName="Dynamic"><AttributeList><Indirect>false</Indirect></AttributeList>'
            '<LinkList><Tag TargetID="@OpenLink"><Name>%s</Name></Tag></LinkList></Hmi.Dynamic.TagConnectionDynamic>'
            '</ObjectList></Hmi.Screen.Property></ObjectList></Hmi.Screen.IOField>'
            % (self.id(), rgb(bk), rgb(bc), bw, rgb(C_TXT), fmt, h, align, x, "InOutput" if inout else "Output", name, y,
               escape(un), w, fnt, self.id(), self.id(), tag))

    def _anim(self, tag, ranges):
        """RangeAppearanceAnimation: ranges = [(valor, cor de fundo, cor do texto), ...] (faixa valor..valor)."""
        rs = "".join(
            '<Hmi.Dynamic.Range ID="%s" CompositionName="RangeValues"><AttributeList><BackColor>%s</BackColor><FlashingType>No</FlashingType>'
            '<ForeColor>%s</ForeColor><LowerLimit>%d</LowerLimit><UpperLimit>%d</UpperLimit></AttributeList></Hmi.Dynamic.Range>'
            % (self.id(), rgb(bk), rgb(fg), v, v) for v, bk, fg in ranges)
        return ('<Hmi.Dynamic.RangeAppearanceAnimation ID="%s" CompositionName="Animations"><AttributeList><Name>RangeAppearanceAnimation</Name></AttributeList><ObjectList>'
                '<Hmi.Dynamic.TagElementTrigger ID="%s" CompositionName="RangeTag"><LinkList><Tag TargetID="@OpenLink"><Name>%s</Name></Tag></LinkList></Hmi.Dynamic.TagElementTrigger>'
                '%s</ObjectList></Hmi.Dynamic.RangeAppearanceAnimation>' % (self.id(), self.id(), tag, rs))

    def lamp(self, name, x, y, tag, on=C_GREEN, off=C_OFF, d=22):
        cid = self.id()
        self.items.append(
            '<Hmi.Screen.Circle ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<Height>%d</Height><Left>%d</Left><ObjectName>%s</ObjectName><Radius>%d</Radius><Top>%d</Top><Width>%d</Width>'
            '</AttributeList><ObjectList>%s</ObjectList></Hmi.Screen.Circle>'
            % (cid, d, x, name, d // 2, y, d, self._anim(tag, [(0, off, (0, 0, 0)), (1, on, (0, 0, 0))])))

    def _fentry(self, func, params):
        ps = ""
        for pname, kind, val in params:
            if kind == "link":
                ps += ('<Hmi.Event.FunctionListEntryParameter ID="%s" CompositionName="Parameters"><AttributeList><Name>%s</Name></AttributeList>'
                       '<LinkList><Value TargetID="@OpenLink"><Name>%s</Name></Value></LinkList></Hmi.Event.FunctionListEntryParameter>'
                       % (self.id(), pname, val))
            else:  # int32
                ps += ('<Hmi.Event.FunctionListEntryParameter ID="%s" CompositionName="Parameters"><AttributeList><Name>%s</Name>'
                       '<Value Type="System.Int32">%d</Value></AttributeList></Hmi.Event.FunctionListEntryParameter>'
                       % (self.id(), pname, val))
        return ('<Hmi.Event.FunctionListEntry ID="%s" CompositionName="FunctionListEntries"><AttributeList><Name>%s</Name><Type>SystemFunction</Type></AttributeList>'
                '<ObjectList>%s</ObjectList></Hmi.Event.FunctionListEntry>' % (self.id(), func, ps))

    def _event(self, evname, entry):
        return ('<Hmi.Event.Event ID="%s" CompositionName="Events"><AttributeList><Name>%s</Name></AttributeList><ObjectList>'
                '<Hmi.Event.FunctionListEventHandler ID="%s" CompositionName="EventHandler"><ObjectList>%s</ObjectList>'
                '</Hmi.Event.FunctionListEventHandler></ObjectList></Hmi.Event.Event>' % (self.id(), evname, self.id(), entry))

    def graphic(self, name, x, y, w, h, picture):
        """Graphic view com um gráfico da coleção de gráficos do projeto (Picture -> @OpenLink pelo nome)."""
        self.items.append(
            '<Hmi.Screen.GraphicView ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<AutoSizing>StretchPicture</AutoSizing><BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle>'
            '<BorderColor>%s</BorderColor><BorderWidth>0</BorderWidth><EdgeStyle>Solid</EdgeStyle>'
            '<Height>%d</Height><Left>%d</Left><ObjectName>%s</ObjectName><Top>%d</Top>'
            '<UseTransparentColor>false</UseTransparentColor><Width>%d</Width>'
            '</AttributeList><LinkList><Picture TargetID="@OpenLink"><Name>%s</Name></Picture></LinkList>'
            '</Hmi.Screen.GraphicView>'
            % (self.id(), rgb(C_HDR), rgb(C_HDR), h, x, name, y, w, picture))

    def button(self, name, x, y, w, h, txt, events, back=C_BTN, border=C_BTN_BORDER, fore=C_BTN_TXT,
               size=None, bold=False, anim=None):
        """events: lista de (evento, função, parâmetro) com função SetBit/ResetBit/InvertBit (tag) ou ActivateScreen (tela).
        Várias funções no mesmo evento viram uma lista de funções, na ordem dada.
        anim = (tag, [(valor, fundo, texto), ...]): cores do botão conforme a tag (botão de estado / seletor)."""
        bid = self.id()
        order, entries = [], {}
        for ev, func, arg in events:
            if func == "ActivateScreen":
                entry = self._fentry(func, [("Screen name", "link", arg), ("Object number", "int", 0)])
            else:
                entry = self._fentry(func, [("Tag", "link", arg)])
            if ev not in entries:
                order.append(ev)
                entries[ev] = ""
            entries[ev] += entry
        evx = "".join(self._event(ev, entries[ev]) for ev in order)
        if anim:
            evx = self._anim(anim[0], anim[1]) + evx
        if size or bold:
            evx = self.font(size or 16, bold) + evx
        self.items.append(
            '<Hmi.Screen.Button ID="%s" CompositionName="ScreenItems"><AttributeList>'
            '<BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle><BorderColor>%s</BorderColor><BorderWidth>1</BorderWidth>'
            '<CornerRadius>0</CornerRadius><CornerStyle>Pointed</CornerStyle><EdgeStyle>Solid</EdgeStyle><ForeColor>%s</ForeColor>'
            '<Height>%d</Height><Left>%d</Left><Mode>Text</Mode><ObjectName>%s</ObjectName><Top>%d</Top>'
            '<UseDesignColorSchema>false</UseDesignColorSchema><UseFirstGradient>false</UseFirstGradient><UseSecondGradient>false</UseSecondGradient>'
            '<Width>%d</Width>'
            '</AttributeList><ObjectList>%s%s</ObjectList></Hmi.Screen.Button>'
            % (bid, rgb(back), rgb(border), rgb(fore), h, x, name, y, w, evx, self.mltext("TextOff", txt)))

    # ------------------------------------------------------------ composições
    def panel(self, name, x, y, w, h, title, strip=C_PTITLE):
        self.rect(name + "_Fundo", x, y, w, h, C_PANEL, C_PBORDER)
        self.rect(name + "_Faixa", x + 1, y + 1, w - 2, 28, strip)
        self.text(name + "_Titulo", x + 8, y + 1, w - 16, 28, title, C_WHITE, bold=True)

    def lamp_label(self, name, x, y, tag, label, on=C_GREEN, off=C_OFF, w=160):
        self.lamp("Lamp_" + name, x, y + 4, tag, on, off)
        self.text("Txt_" + name, x + 28, y, w, 30, label)

    def row_io(self, name, x, y, label, tag, fmt, unit="", inout=False, lw=220, iw=140):
        self.text("Txt_" + name, x, y, lw, 30, label)
        self.io("IO_" + name, x + lw + 6, y, iw, tag, fmt, unit, inout)

    def onoff(self, name, x, y, cmd, on_txt="Liga", off_txt="Desliga", w1=90, w2=100, h=36):
        self.button("Btn_" + name + "_Liga", x, y, w1, h, on_txt, [("Click", "SetBit", cmd)])
        self.button("Btn_" + name + "_Desliga", x + w1 + 8, y, w2, h, off_txt, [("Click", "ResetBit", cmd)])

    def pulse(self, name, x, y, w, h, txt, cmd):
        self.button(name, x, y, w, h, txt, [("Press", "SetBit", cmd), ("Release", "ResetBit", cmd)])


def nav_mark(name):
    """Faixa Blue Skill logo acima do botão de navegação da tela atual (y 424..429, sem sobrepor o botão do modelo)."""
    i = NAV.index(name if name in NAV else "07_Producao")   # a confirmação marca a Produção
    return ('<Hmi.Screen.Rectangle ID="FFF0" CompositionName="ScreenItems"><AttributeList>'
            '<BackColor>%s</BackColor><BackFillStyle>Solid</BackFillStyle><BorderColor>%s</BorderColor><BorderWidth>1</BorderWidth>'
            '<EdgeStyle>Solid</EdgeStyle><Height>6</Height><Left>%d</Left><ObjectName>Nav_Tela_Atual</ObjectName>'
            '<RoundCornerHeight>0</RoundCornerHeight><RoundCornerWidth>0</RoundCornerWidth><Top>424</Top>'
            '<UseDesignColorSchema>false</UseDesignColorSchema><Width>%d</Width>'
            '</AttributeList></Hmi.Screen.Rectangle>' % (rgb(C_NAV_ACTIVE), rgb(C_NAV_ACTIVE), NAV_X0 + i * NAV_STEP, NAV_W))


def wrap_screen(name, number, items, template=True):
    tl = '<LinkList><Template TargetID="@OpenLink"><Name>%s</Name></Template></LinkList>' % TEMPLATE if template else ""
    if template:
        items = list(items) + [nav_mark(name)]
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.Screen.Screen ID="0">\n    <AttributeList><BackColor>%s</BackColor><Height>480</Height><Name>%s</Name><Number>%d</Number><Width>800</Width></AttributeList>\n'
            '    %s\n    <ObjectList>\n      <Hmi.Screen.ScreenLayer ID="FFFF" CompositionName="Layers">\n        <AttributeList><Index>0</Index></AttributeList>\n'
            '        <ObjectList>\n%s\n        </ObjectList>\n      </Hmi.Screen.ScreenLayer>\n    </ObjectList>\n  </Hmi.Screen.Screen>\n</Document>\n'
            % (rgb(C_BG), name, number, tl, "\n".join("          " + i for i in items)))


def stub_screen(name, number):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.Screen.Screen ID="0">\n    <AttributeList><Name>%s</Name><Number>%d</Number></AttributeList>\n'
            '    <ObjectList>\n      <Hmi.Screen.ScreenLayer ID="1" CompositionName="Layers">\n        <AttributeList><Index>0</Index></AttributeList>\n'
            '      </Hmi.Screen.ScreenLayer>\n    </ObjectList>\n  </Hmi.Screen.Screen>\n</Document>\n' % (name, number))


# ---------------------------------------------------------------- modelo (cabeçalho + navegação)
def gen_template():
    d = Doc()
    d.rect("Cabecalho", 0, 0, 800, 48, C_HDR)
    d.graphic("Logo", LOGO_RECT[0], LOGO_RECT[1], LOGO_RECT[2], LOGO_RECT[3], LOGO_GRAPHIC)
    d.lamp("Lamp_Emergencia", 640, 13, "St_Emergencia_OK", C_GREEN, C_RED)
    d.text("Txt_Emergencia", 668, 9, 126, 30, "Emergência", C_WHITE)
    d.rect("Barra_Navegacao", 0, 424, 800, 56, C_NAV)
    labels = {s[0]: s[2] for s in SCREENS}
    for i, scr in enumerate(NAV):
        d.button("Btn_Nav_%d" % (i + 1), NAV_X0 + i * NAV_STEP, 430, NAV_W, 44, labels[scr], [("Click", "ActivateScreen", scr)],
                 back=C_WHITE, border=C_NAV_BTN_BORDER, fore=P_PURPLE)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.Screen.ScreenTemplate ID="0">\n    <AttributeList><BackColor>%s</BackColor><Name>%s</Name></AttributeList>\n'
            '    <ObjectList>\n      <Hmi.Screen.ScreenLayer ID="FFFF" CompositionName="Layers">\n        <AttributeList><Index>0</Index></AttributeList>\n'
            '        <ObjectList>\n%s\n        </ObjectList>\n      </Hmi.Screen.ScreenLayer>\n    </ObjectList>\n  </Hmi.Screen.ScreenTemplate>\n</Document>\n'
            % (rgb(C_BG), TEMPLATE, "\n".join("          " + i for i in d.items)))


def title(d, txt):
    d.text("Txt_Titulo_Tela", TITLE_X, 8, 632 - TITLE_X - 4, 32, "AUPRO 4000  |  " + txt, C_WHITE, size=18, bold=True)


# ---------------------------------------------------------------- 01 Visão geral
def gen_01():
    d = Doc()
    title(d, "Visão geral do processo")
    px, py = 8, 56
    d.panel("Pnl_Processo", px, py, 388, 236, "Processo (instrumentos PROFIBUS PA)")
    rows = [("Nivel", "Nível TQ-02", "St_PV_Nivel_L", "9999.9", "L"),
            ("Pressao", "Pressão TQ-01", "St_PV_Pressao", "s99.99", "bar"),
            ("Vazao", "Vazão (VPT10)", "St_PV_Vazao", "99999.9", ""),
            ("Temp", "Temperatura TQ-01", "St_PV_Temp_C", "s999.9", "°C"),
            ("Valvula", "Posição válvula FV102", "St_PV_Pos_Valvula_Pct", "999.9", "%")]
    for i, (n, lab, tag, fmt, un) in enumerate(rows):
        d.row_io(n, px + 10, py + 38 + i * 38, lab, tag, fmt, un, lw=200, iw=160)
    px = 404
    d.panel("Pnl_Equip", px, py, 388, 236, "Equipamentos")
    eq = [("Bomba", "Bomba FY102", "St_Bomba_FY102_Ligada", "FY102_Falha", "FY102_Vel_Pct"),
          ("Ventilador", "Ventilador FY105", "St_Arrefecimento_Ligado", "FY105_Falha", "FY105_Vel_Pct"),
          ("Aquecedor", "Aquecedor TZ104", "St_Aquecedor_Ligado", None, "St_MV_Aquecedor_Pct"),
          ("Dreno", "Dreno VY01", "St_Dreno_VY01_Aberto", None, None),
          ("Auto", "Bomba em malha", "St_Modo_Auto_Bomba", None, None)]
    for i, (n, lab, st, fl, vel) in enumerate(eq):
        y = py + 34 + i * 34
        d.text("Txt_" + n, px + 10, y, 150, 30, lab)
        d.lamp("Lamp_" + n, px + 166, y + 4, st, C_GREEN)
        if fl:
            d.lamp("Lamp_" + n + "_Falha", px + 196, y + 4, fl, C_RED)
        if vel:
            d.io("IO_" + n, px + 230, y, 146, vel, "999.9", "%")
    d.text("Txt_Legenda", px + 10, py + 204, 368, 28, "Verde = ligado/aberto   Vermelho = falha")
    # "Somente local" (saiu da tela Produção em 05/12/2026): botão alternado na sobra à direita da linha "Bomba em malha";
    # laranja = ligado (o BluePlant só lê), branco = desligado
    d.button("Btn_Somente_Local", px + 230, py + 34 + 4 * 34, 146, 30, "Somente local", [("Click", "InvertBit", "Cmd_Somente_Local")],
             anim=("Cmd_Somente_Local", [(0, C_BTN, C_BTN_TXT), (1, C_ALARM, C_WHITE)]))
    px, py = 8, 300
    d.panel("Pnl_IOLink", px, py, 784, 116, "IO-Link (AL1306)")
    iol = [("LT105", "LT105 nível", "IOL_LT105_Nivel_mm", "9999", "mm"),
           ("FTIT105", "FTIT105 vazão", "IOL_FTIT105_Vazao_Lh", "99999", "L/h"),
           ("PTT105", "PTT105 pressão", "IOL_PTT105_Pressao_bar", "s99.99", "bar"),
           ("TE105b", "TE-105b reserv.", "IOL_TE105b_Temp_C", "s999.9", "°C"),
           ("TE105a", "TE-105a TQ-02", "IOL_TE105a_Temp_C", "s999.9", "°C")]
    for i, (n, lab, tag, fmt, un) in enumerate(iol):
        x = px + 8 + i * 155
        d.text("Txt_" + n, x, py + 36, 148, 28, lab)
        d.io("IO_" + n, x, py + 68, 145, tag, fmt, un)
    return wrap_screen("01_Visao_Geral", 11, d.items)


# ---------------------------------------------------------------- 02 Inversores
def gen_02():
    d = Doc()
    title(d, "Inversores G120")
    inv = [
        ("FY102", 8, "FY102 – Bomba B1", "Cmd_Liga_Bomba_FY102", "St_Bomba_FY102_Ligada",
         [("SP", "Velocidade manual (SP)", "SP_Bomba_Man_Pct", True),
          ("Ref", "Referência enviada", "St_MV_Bomba_Pct", False),
          ("Vel", "Velocidade real", "FY102_Vel_Pct", False)]),
        ("FY105", 404, "FY105 – Ventilador M1 (arrefec.)", "Cmd_Liga_Arrefecimento", "St_Arrefecimento_Ligado",
         [("SP", "Velocidade (SP)", "SP_Arrefecimento_Pct", True),
          ("FV105", "Abertura FV105 (SP)", "SP_FV105_Abertura_Pct", True),
          ("Ref", "Referência enviada", "St_MV_Arrefecimento_Pct", False),
          ("Vel", "Velocidade real", "FY105_Vel_Pct", False)]),
    ]
    py = 56
    for inv_name, px, ptitle, cmd, st, ios in inv:
        p = inv_name
        d.panel("Pnl_" + p, px, py, 388, 316, ptitle)
        d.onoff(p, px + 10, py + 36, cmd)
        d.lamp_label(p + "_Ligado", px + 220, py + 39, st, "Ligado", w=120)
        for i, (n, lab, tag, inout) in enumerate(ios):
            d.row_io(p + "_" + n, px + 10, py + 82 + i * 34, lab, tag, "999.9", "%", inout, lw=210, iw=150)
        lamps = [("Pronto", "Pronto", C_GREEN, C_OFF), ("Operando", "Operando", C_GREEN, C_OFF),
                 ("Falha", "Falha", C_RED, C_OFF), ("Alarme", "Alarme", C_YELLOW, C_OFF),
                 ("Comunicacao_OK", "Comunicação OK", C_GREEN, C_RED), ("Falha_Contato", "Falha (contato)", C_RED, C_OFF)]
        for i, (m, lab, on, off) in enumerate(lamps):
            x = px + 10 + (i % 2) * 190
            y = py + 222 + (i // 2) * 30
            d.lamp_label(p + "_" + m, x, y, p + "_" + m, lab, on, off, w=160)
    d.pulse("Btn_Reset_Falhas", 8, 378, 200, 40, "Reset falhas", "Cmd_Reset_Falhas")
    d.text("Txt_Reset", 216, 378, 576, 40, "Segure para reconhecer as falhas dos inversores FY102/FY105")
    return wrap_screen("02_Inversores", 12, d.items)


# ---------------------------------------------------------------- 03 Malhas PID
def gen_03():
    d = Doc()
    title(d, "Malhas PID e manual")
    px, py = 8, 56
    d.panel("Pnl_PID", px, py, 784, 214, "Malhas PID")
    hdr = [("Malha", 18, 150), ("Liga / Desliga", 180, 190), ("Ativa", 378, 50), ("SP", 432, 110), ("PV", 552, 110), ("MV", 672, 110)]
    for lab, x, w in hdr:
        d.text("Txt_Hdr_" + re.sub(r"\W", "", lab), x, py + 30, w, 26, lab, align="Left" if lab in ("Malha", "Liga / Desliga") else "Center")
    loops = [("Nivel", "Nível (bomba)", "Cmd_PID_Nivel", "St_PID_Nivel_Ativo", "SP_Nivel_L", "St_PV_Nivel_L", "St_MV_Bomba_Pct", "9999.9", "L"),
             ("Pressao", "Pressão (bomba)", "Cmd_PID_Pressao", "St_PID_Pressao_Ativo", "SP_Pressao", "St_PV_Pressao", "St_MV_Bomba_Pct", "s99.99", "bar"),
             ("Vazao", "Vazão (bomba)", "Cmd_PID_Vazao", "St_PID_Vazao_Ativo", "SP_Vazao", "St_PV_Vazao", "St_MV_Bomba_Pct", "99999.9", ""),
             ("Temp", "Temperatura", "Cmd_PID_Temp", "St_PID_Temp_Ativo", "SP_Temp_C", "St_PV_Temp_C", "St_MV_Aquecedor_Pct", "s999.9", "°C"),
             ("Valvula", "Vazão (FV102)", "Cmd_PID_Valvula", "St_PID_Valvula_Ativo", "SP_Vazao", "St_PV_Vazao", "St_MV_Valvula_Pct", "99999.9", "")]
    for i, (n, lab, cmd, st, sp, pv, mv, fmt, un) in enumerate(loops):
        y = py + 58 + i * 31
        d.text("Txt_PID_" + n, 18, y, 160, 28, lab)
        d.onoff("PID_" + n, 180, y, cmd, w1=90, w2=96, h=28)
        d.lamp("Lamp_PID_" + n, 392, y + 3, st, C_GREEN)
        d.io("IO_SP_" + n, 432, y, 112, sp, fmt, un, True, h=28)
        d.io("IO_PV_" + n, 552, y, 112, pv, fmt, un, False, h=28)
        d.io("IO_MV_" + n, 672, y, 112, mv, "999.9", "%", False, h=28)
    py = 276
    d.panel("Pnl_Manual", px, py, 784, 140, "Manual (sem malha)")
    man = [("Bomba", "Bomba FY102", "Cmd_Liga_Bomba_FY102", "St_Bomba_FY102_Ligada", "SP_Bomba_Man_Pct", "Liga", "Desl."),
           ("Aquecedor", "Aquecedor", "Cmd_Liga_Aquecedor", "St_Aquecedor_Ligado", "SP_Aquecedor_Man_Pct", "Liga", "Desl."),
           ("Valvula", "Válvula FV102", "Cmd_Valvula_FV102_Man", "St_Valvula_FV102_Ativa", "SP_Valvula_Man_Pct", "Liga", "Desl."),
           ("Dreno", "Dreno VY01", "Cmd_Abre_Dreno_VY01", "St_Dreno_VY01_Aberto", None, "Abre", "Fecha")]
    for i, (n, lab, cmd, st, sp, t1, t2) in enumerate(man):
        x = px + 8 + (i % 2) * 392
        y = py + 36 + (i // 2) * 50
        d.text("Txt_Man_" + n, x, y, 110, 34, lab)
        d.onoff("Man_" + n, x + 112, y, cmd, t1, t2, w1=62, w2=70, h=34)
        d.lamp("Lamp_Man_" + n, x + 256, y + 6, st, C_GREEN)
        if sp:
            d.io("IO_Man_" + n, x + 284, y + 2, 92, sp, "999.9", "%", True)
    return wrap_screen("03_Malhas_PID", 13, d.items)


# ---------------------------------------------------------------- 04 Instrumentos
def gen_04():
    d = Doc()
    title(d, "Instrumentos")
    px, py = 8, 56
    d.panel("Pnl_PA", px, py, 388, 300, "Vivace PROFIBUS PA")
    pa = [("Nivel", "VPT10 nível LIT-101", "St_PV_Nivel_L", "9999.9", "L", "St_Inst_OK_Nivel"),
          ("Pressao", "VPT11 pressão", "St_PV_Pressao", "s99.99", "bar", "St_Inst_OK_Pressao"),
          ("Vazao", "VPT10 vazão", "St_PV_Vazao", "99999.9", "", "St_Inst_OK_Vazao"),
          ("Temp", "VTT10 temperatura", "St_PV_Temp_C", "s999.9", "°C", "St_Inst_OK_Temp"),
          ("Valvula", "VVP10 posição", "St_PV_Pos_Valvula_Pct", "999.9", "%", "St_Inst_OK_Valvula")]
    for i, (n, lab, tag, fmt, un, ok) in enumerate(pa):
        y = py + 40 + i * 40
        d.lamp("Lamp_PA_" + n, px + 10, y + 4, ok, C_GREEN, C_RED)
        d.text("Txt_PA_" + n, px + 38, y, 190, 30, lab)
        d.io("IO_PA_" + n, px + 232, y, 146, tag, fmt, un)
    d.text("Txt_PA_Legenda", px + 10, py + 244, 368, 28, "Verde = status PA bom; vermelho = ruim")
    px = 404
    d.panel("Pnl_IOL", px, py, 388, 300, "IO-Link (AL1306)")
    iol = [("LT105", "LT105 nível", "IOL_LT105_Nivel_mm", "9999", "mm", "IOL_LT105_OK"),
           ("FTIT105", "FTIT105 vazão", "IOL_FTIT105_Vazao_Lh", "99999", "L/h", "IOL_FTIT105_OK"),
           ("PTT105", "PTT105 pressão", "IOL_PTT105_Pressao_bar", "s99.99", "bar", "IOL_PTT105_OK"),
           ("TE105b", "TE-105b reserv.", "IOL_TE105b_Temp_C", "s999.9", "°C", "IOL_TT105_OK"),
           ("TE105a", "TE-105a TQ-02", "IOL_TE105a_Temp_C", "s999.9", "°C", "IOL_TT105_OK")]
    for i, (n, lab, tag, fmt, un, ok) in enumerate(iol):
        y = py + 40 + i * 40
        d.lamp("Lamp_IOL_" + n, px + 10, y + 4, ok, C_GREEN, C_RED)
        d.text("Txt_IOL_" + n, px + 38, y, 190, 30, lab)
        d.io("IO_IOL_" + n, px + 232, y, 146, tag, fmt, un)
    d.text("Txt_IOL_Legenda", px + 10, py + 244, 368, 28, "Verde = dado de processo válido")
    return wrap_screen("04_Instrumentos", 14, d.items)


# ---------------------------------------------------------------- 05 Energia
def gen_05():
    d = Doc()
    title(d, "Energia (PM5340)")
    px, py = 8, 56
    d.panel("Pnl_Energia", px, py, 784, 300, "Medidor de energia PM5340")
    left = [("V", "Tensão fase A-N", "Energia_V", "9999.9", "V"),
            ("A", "Corrente fase A", "Energia_A", "9999.99", "A"),
            ("Hz", "Frequência", "Energia_Hz", "99.99", "Hz"),
            ("FP", "Fator de potência", "Energia_FP", "s9.999", "")]
    right = [("kW", "Potência ativa", "Energia_kW", "s9999.99", "kW"),
             ("kVAR", "Potência reativa", "Energia_kVAR", "s9999.99", "kVAR"),
             ("kVA", "Potência aparente", "Energia_kVA", "9999.99", "kVA"),
             ("kWh", "Energia ativa", "Energia_kWh", "99999999.9", "kWh")]
    for col, rows in enumerate((left, right)):
        for i, (n, lab, tag, fmt, un) in enumerate(rows):
            d.row_io("En_" + n, px + 14 + col * 390, py + 44 + i * 52, lab, tag, fmt, un, lw=170, iw=190)
    d.lamp_label("En_Com", px + 14, py + 256, "Energia_Comunicacao_OK", "Comunicação com o PM5340 (Modbus TCP) OK", C_GREEN, C_RED, w=600)
    return wrap_screen("05_Energia", 15, d.items)


# ---------------------------------------------------------------- 06 Alarmes
ALARMS = [
    ("Emergencia", "Emergência acionada"),
    ("LSH101_Nivel_Alto_TQ02", "Nível alto TQ-02 (LSH101)"),
    ("LSL105_Nivel_Baixo_TQ00", "Nível baixo TQ-00 (LSL105)"),
    ("FSL102_Contraseco", "Contraseco bomba B1 (FSL102)"),
    ("PSH103_Pressao_Alta_TQ01", "Pressão alta TQ-01 (PSH103)"),
    ("TSH104_Temp_Alta_TQ01", "Temperatura alta TQ-01 (TSH104)"),
    ("LSL104_Nivel_Baixo_TQ01", "Nível baixo TQ-01 (LSL104)"),
    ("FY102_Falha", "Falha do inversor FY102"),
    ("FY105_Falha", "Falha do inversor FY105"),
    ("FY102_Sem_Comunicacao", "FY102 sem comunicação"),
    ("FY105_Sem_Comunicacao", "FY105 sem comunicação"),
    ("Inst_Nivel_Ruim", "VPT10 nível: status ruim"),
    ("Inst_Pressao_Ruim", "VPT11 pressão: status ruim"),
    ("Inst_Vazao_Ruim", "VPT10 vazão: status ruim"),
    ("Inst_Temp_Ruim", "VTT10 temperatura: status ruim"),
    ("Inst_Valvula_Ruim", "VVP10 válvula: status ruim"),
    ("Conflito_PID_Bomba", "Conflito de malhas na bomba"),
    ("Rearme_Seletora", "Seletora S1..S4: voltar a 0"),
]


# Alarmes novos (05/12/2026), bits 2..11 de DB_IHM.Alarmes_W2: tags em Tags_Producao.
# (nome da lâmpada/tag sem "Al_", tag do CLP, texto da lâmpada, cor acesa)
ALARMS_NEW = [
    ("OP_Timeout_Etapa", "DB_OP.Alarme.Timeout_Etapa", "OP: tempo-limite da etapa", C_RED),
    ("OP_Pausada", "DB_OP.Alarme.OP_Pausada", "OP em pausa (ver Produção)", C_YELLOW),
    ("OP_Instrumento_Ruim", "DB_OP.Alarme.Instrumento_Ruim", "OP: instrumento PA ruim", C_RED),
    ("OP_LSL101_Sem_Produto", "DB_OP.Alarme.LSL101_Sem_Produto", "TQ-02 sem produto (LSL101)", C_RED),
    ("FY102_Sem_Girar", "DB_IHM.Alarme.FY102_Sem_Girar", "Bomba B1 (FY102) não gira", C_RED),
    ("FY105_Sem_Girar", "DB_IHM.Alarme.FY105_Sem_Girar", "Ventilador M1 (FY105) não gira", C_RED),
    ("Aquecedor_Manual_Tempo", "DB_IHM.Alarme.Aquecedor_Manual_Tempo", "Aquecedor manual: tempo máx.", C_YELLOW),
    ("Temp_Max_Aquecedor", "DB_IHM.Alarme.Temp_Max_Aquecedor", "Aquecedor: temperatura máx.", C_RED),
    ("OP_Plaus_Aquecimento", "DB_OP.Alarme.Plaus_Aquecimento", "Aquecimento implausível", C_RED),
    ("OP_Tempo_Max", "DB_OP.Alarme.Tempo_Max_OP", "OP: tempo máximo excedido", C_RED),
]


def gen_06():
    """28 lâmpadas (18 de DB_IHM.Alarme + 10 de Alarmes_W2 bits 2..11) em 2 colunas de 14 linhas de 22 px."""
    d = Doc()
    title(d, "Alarmes")
    px, py = 8, 56
    d.panel("Pnl_Alarmes", px, py, 784, 360, "Alarmes ativos", strip=C_ALARM)
    allal = [(m, lab, C_RED) for m, lab in ALARMS] + [(m, lab, on) for m, _, lab, on in ALARMS_NEW]
    for i, (m, lab, on) in enumerate(allal):
        x = px + 10 + (i // 14) * 312
        y = py + 34 + (i % 14) * 22
        d.lamp("Lamp_Al_" + m, x + 2, y + 2, "Al_" + m, on, C_OFF, d=18)
        d.text("Txt_Al_" + m, x + 26, y, 274, 22, lab)
    d.pulse("Btn_Reset_Falhas", 636, 352, 148, 56, "Reset falhas", "Cmd_Reset_Falhas")
    d.text("Txt_Al_Legenda_1", 636, 92, 148, 24, "Vermelho = alarme")
    d.text("Txt_Al_Legenda_2", 636, 116, 148, 24, "Amarelo = aviso")
    return wrap_screen("06_Alarmes", 16, d.items)


# ---------------------------------------------------------------- 07 Produção
ETAPAS = [(0, "Nenhuma"), (1, "Pressurizar"), (2, "Aquecer"), (3, "Transferir"), (4, "Aguardar"), (5, "Devolver"), (6, "Resfriar")]
# 0 = sem pausa: espaço não separável (em branco na tela), para o motivo só aparecer ao lado de "OP em pausa" quando a
# OP está pausada (o FB3 zera DB_OP.Status.Motivo_Parada fora do passo 90). Texto vazio dá aviso na compilação
# ("No en-US language text defined"), por isso o U+00A0.
MOTIVOS = [(0, " "), (1, "Intertravamento"), (2, "Emergência"), (3, "Instrumento ruim"), (4, "Tempo-limite"), (5, "Modo manual")]


def gen_07():
    """Produção simplificada (05/12/2026, pedido do usuário: tela "poluída").
    Comandos: seletor Automático | Manual (o ativo em roxo), Iniciar / Retomar (grande, verde), Parar após a batelada,
    Abortar OP... (vermelho, abre a 08). Estado: Produção ligada, MES conectado, OP em pausa + motivo.
    OP: número, etapa em letra grande e a receita numa linha. "Somente local" foi para a 01 (painel Equipamentos)."""
    d = Doc()
    title(d, "Produção (OP do MES)")
    # --- comandos (DB_IHM.Cmd 1.4..1.7)
    px, py = 8, 56
    d.panel("Pnl_Comandos", px, py, 300, 360, "Comandos")
    x = px + 10
    d.text("Txt_Modo", x, py + 34, 280, 26, "Modo de operação")
    sel_on, sel_off = (P_PURPLE, C_WHITE), (C_BTN, C_BTN_TXT)
    d.button("Btn_Modo_Auto", x, py + 62, 140, 48, "Automático", [("Click", "SetBit", "Cmd_Modo_Automatico")], bold=True,
             anim=("Cmd_Modo_Automatico", [(0,) + sel_off, (1,) + sel_on]))
    d.button("Btn_Modo_Manual", x + 140, py + 62, 140, 48, "Manual", [("Click", "ResetBit", "Cmd_Modo_Automatico")], bold=True,
             anim=("Cmd_Modo_Automatico", [(0,) + sel_on, (1,) + sel_off]))
    d.button("Btn_Iniciar_Retomar", x, py + 130, 280, 72, "Iniciar / Retomar", [("Click", "SetBit", "Cmd_Iniciar_Retomar")],
             back=C_GREEN, border=C_GREEN, fore=C_WHITE, size=20, bold=True)
    d.button("Btn_Parar_Apos_Batelada", x, py + 214, 280, 56, "Parar após a batelada", [("Click", "SetBit", "Cmd_Parar_Apos_Batelada")])
    # Abortar em duas etapas: este botão só abre a tela de confirmação 08_Confirma_Abortar
    d.button("Btn_Abortar_OP", x, py + 282, 280, 56, "Abortar OP...", [("Click", "ActivateScreen", "08_Confirma_Abortar")],
             back=C_RED, border=C_RED, fore=C_WHITE, bold=True)
    # --- estado (DB_OP.Status): só 3 indicações
    px = 316
    d.panel("Pnl_Estado", px, py, 476, 108, "Estado")
    d.lamp_label("Est_Producao", px + 10, py + 36, "Op_Producao_Habilitada", "Produção ligada", C_GREEN, C_OFF, w=190)
    d.lamp_label("Est_MES_OK", px + 246, py + 36, "Op_MES_OK", "MES conectado", C_GREEN, C_RED, w=190)
    d.lamp_label("Est_OP_Pausada", px + 10, py + 70, "Op_OP_Pausada", "OP em pausa", C_YELLOW, C_OFF, w=110)
    d.symio("Sym_OP_Motivo", px + 150, py + 70, 316, "Op_Motivo_Parada", TL_MOTIVO, h=30, bold=True, back=C_PANEL)
    # --- OP (DB_OP.Status / DB_OP.Pedido)
    py2 = 172
    d.panel("Pnl_OP", px, py2, 476, 244, "Ordem de produção")
    x1 = px + 10
    d.text("Txt_OP_Numero", x1, py2 + 36, 60, 32, "OP")
    d.io("IO_OP_Numero", x1 + 64, py2 + 36, 170, "Op_OpExecucao", "99999999", h=32, align="Left", size=18, bold=True)
    d.text("Txt_OP_Etapa", x1, py2 + 76, 200, 24, "Etapa")
    d.symio("Sym_OP_Etapa", x1, py2 + 100, 456, "Op_Etapa", TL_ETAPA, h=48, size=26, bold=True)
    # receita da OP (setpoints do pedido aceito) numa linha: "10 L · 45 °C · 4.0 L/min · 2.0 bar"
    d.text("Txt_Receita", x1, py2 + 156, 200, 24, "Receita")
    yr, hr = py2 + 180, 40
    d.rect("Rect_Receita", x1, yr, 456, hr, C_IO)
    sps = [("Volume", "Op_SpVolume", "9999", "L", 84),
           ("Temp", "Op_SpTemperatura", "999", "°C", 84),
           ("Vazao", "Op_SpVazao", "99.9", "L/min", 118),
           ("Pressao", "Op_SpPressao", "9.9", "bar", 92)]
    xr = x1 + 6
    for i, (n, tag, fmt, un, w) in enumerate(sps):
        if i:
            d.text("Txt_Receita_Sep_%d" % i, xr, yr, 22, hr, "·", align="Center", size=18, bold=True)
            xr += 22
        d.io("IO_SP_" + n, xr, yr, w, tag, fmt, un, h=hr, align="Center", size=18)
        xr += w
    return wrap_screen("07_Producao", 17, d.items)


def gen_08():
    """Confirmação do Abortar OP (2ª etapa): Sim = pulso Cmd_Abortar_OP e volta à Produção; Não = só volta."""
    d = Doc()
    title(d, "Abortar a OP")
    px, py = 150, 110
    d.panel("Pnl_Confirma", px, py, 500, 250, "Confirmar: abortar a OP em curso", strip=C_ALARM)
    d.text("Txt_OP", px + 20, py + 44, 200, 30, "OP em curso:")
    d.io("IO_OP_Numero", px + 230, py + 44, 160, "Op_OpExecucao", "99999999")
    d.text("Txt_Aviso_1", px + 20, py + 84, 460, 30, "A OP para e vai para o MES como abortada.")
    d.text("Txt_Aviso_2", px + 20, py + 112, 460, 30, "Essa ação não pode ser desfeita.")
    d.button("Btn_Abortar_Sim", px + 20, py + 168, 220, 60, "Sim, abortar a OP",
             [("Click", "SetBit", "Cmd_Abortar_OP"), ("Click", "ActivateScreen", "07_Producao")],
             back=C_RED, border=C_RED, fore=C_WHITE)
    d.button("Btn_Abortar_Nao", px + 260, py + 168, 220, 60, "Não, voltar", [("Click", "ActivateScreen", "07_Producao")])
    return wrap_screen("08_Confirma_Abortar", 18, d.items)


# ---------------------------------------------------------------- tags
def gen_tags(src):
    t = open(src, encoding="utf-8").read()
    t = t.replace("<AttributeList><Name>IHM_DB_IHM</Name></AttributeList>", "<AttributeList><Name>Tags_DB_IHM</Name></AttributeList>", 1)
    # 05/12/2026: IOLink.TT105a/b renomeados no DB_IHM (e as tags no projeto) para TE105b/TE105a, como no P&ID
    # (canal 1 = reservatório = TE-105b, canal 2 = TQ-02 = TE-105a). O IHM_DB_IHM.xml de origem é anterior.
    t = t.replace("TT105a_Temp_C", "@@B@@").replace("TT105b_Temp_C", "TE105a_Temp_C").replace("@@B@@", "TE105b_Temp_C")
    t = t.replace("TT105a temperatura", "TE-105b temperatura").replace("TT105b temperatura", "TE-105a temperatura")
    add = []
    for i, (m, lab) in enumerate(ALARMS):
        tid = "%X" % (0x1000 + i * 0x10)
        add.append(
            '      <Hmi.Tag.Tag ID="%s" CompositionName="Tags">\n'
            '        <AttributeList><AcquisitionTriggerMode>Visible</AcquisitionTriggerMode><AddressAccessMode>Symbolic</AddressAccessMode><Name>Al_%s</Name></AttributeList>\n'
            '        <LinkList>\n'
            '          <AcquisitionCycle TargetID="@OpenLink"><Name>500 ms</Name></AcquisitionCycle>\n'
            '          <Connection TargetID="@OpenLink"><Name>HMI_Connection_1</Name></Connection>\n'
            '          <ControllerTag TargetID="@OpenLink"><Name>DB_IHM.Alarme.%s</Name></ControllerTag>\n'
            '        </LinkList>\n'
            '        <ObjectList><MultilingualText ID="%sA" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="%sB" CompositionName="Items"><AttributeList><Culture>%s</Culture><Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText></ObjectList>\n'
            '      </Hmi.Tag.Tag>\n' % (tid, m, m, tid, tid, CULT, escape("Alarme: " + lab)))
    idx = t.rfind("    </ObjectList>\n  </Hmi.Tag.TagTable>")
    if idx < 0:
        raise SystemExit("fim da tabela de tags não encontrado")
    return t[:idx] + "".join(add) + t[idx:]


# Tags da tela Produção e dos alarmes novos (tabela própria: Tags_DB_IHM não é reimportada).
# (nome, tag do CLP ou None = interna, tipo HMI, escala ms -> s, comentário)
TAGS_PROD_LIST = [
    ("Cmd_Somente_Local", "DB_IHM.Cmd.Somente_Local", None, False, "1.3 MANTIDO: 1 = somente local (o BluePlant só lê)"),
    ("Cmd_Modo_Automatico", "DB_IHM.Cmd.Modo_Automatico", None, False, "1.4 MANTIDO: 1 = automático (sequência da OP), 0 = manual"),
    ("Cmd_Iniciar_Retomar", "DB_IHM.Cmd.Iniciar_Retomar", None, False, "1.5 PULSO: inicia a produção / retoma a OP em pausa (o CLP zera)"),
    ("Cmd_Parar_Apos_Batelada", "DB_IHM.Cmd.Parar_Apos_Batelada", None, False, "1.6 PULSO: desliga a produção; a OP em curso termina (o CLP zera)"),
    ("Cmd_Abortar_OP", "DB_IHM.Cmd.Abortar_OP", None, False, "1.7 PULSO: aborta a OP em curso (o CLP zera)"),
    ("Op_Producao_Habilitada", "DB_OP.Status.Producao_Habilitada", None, False, "Produção habilitada (pega os pedidos do MES em série)"),
    ("Op_Pronto_Para_Pedido", "DB_OP.Status.Pronto_Para_Pedido", None, False, "Bancada livre para começar uma OP"),
    ("Op_Pedido_Disponivel", "DB_OP.Status.Pedido_Disponivel", None, False, "O MES deixou um pedido"),
    ("Op_MES_OK", "DB_OP.Status.MES_OK", None, False, "Vida do MES andando"),
    ("Op_OP_Pausada", "DB_OP.Status.OP_Pausada", None, False, "OP em pausa (passo 90)"),
    ("Op_Aguarda_Leitura_Fim", "DB_OP.Status.Aguarda_Leitura_Fim", None, False, "Esperando o MES ler o fim da OP"),
    ("Op_Passo", "DB_OP.Status.Passo", None, False, "Passo da sequência (0 ocioso ... 95)"),
    ("Op_Etapa", "DB_OP.Status.Etapa", None, False, "Etapa (lista TL_Etapa_OP)"),
    ("Op_Motivo_Parada", "DB_OP.Status.Motivo_Parada", None, False, "Motivo da pausa (lista TL_Motivo_Pausa)"),
    ("Op_OpExecucao", "DB_OP.Status.OpExecucao", None, False, "OP em curso (0 = nenhuma)"),
    ("Op_Rodada", "DB_OP.Status.Rodada", None, False, "Rodada atual do TQ-01"),
    ("Op_Rodadas", "DB_OP.Status.Rodadas", None, False, "Total de rodadas"),
    ("Op_Tempo_Etapa_s", "DB_OP.Status.Tempo_Etapa_ms", None, True, "Tempo na etapa (ms no CLP, s na IHM)"),
    ("Op_Tempo_OP_s", "DB_OP.Status.Tempo_OP_ms", None, True, "Tempo rodando da OP, sem pausas (ms no CLP, s na IHM)"),
    ("Op_SpVolume", "DB_OP.Pedido.SpVolume", None, False, "Receita: volume (L)"),
    ("Op_SpTemperatura", "DB_OP.Pedido.SpTemperatura", None, False, "Receita: temperatura (°C)"),
    ("Op_SpVazao", "DB_OP.Pedido.SpVazao", None, False, "Receita: vazão (L/min)"),
    ("Op_SpPressao", "DB_OP.Pedido.SpPressao", None, False, "Receita: pressão (bar)"),
] + [("Al_" + m, plc, None, False, "Alarme: " + lab) for m, plc, lab, _ in ALARMS_NEW]


def gen_tags_prod():
    out = []
    for i, (name, plc, htype, scale, cmt) in enumerate(TAGS_PROD_LIST):
        tid = "%X" % (0x100 + i * 0x10)
        attrs = "<AcquisitionTriggerMode>Visible</AcquisitionTriggerMode>"
        if plc:
            attrs += "<AddressAccessMode>Symbolic</AddressAccessMode>"
        if scale:
            attrs += ("<LinearScaling>true</LinearScaling><ScalingHmiHigh>1</ScalingHmiHigh><ScalingHmiLow>0</ScalingHmiLow>"
                      "<ScalingPlcHigh>1000</ScalingPlcHigh><ScalingPlcLow>0</ScalingPlcLow>")
        attrs += "<Name>%s</Name>" % name
        if plc:
            links = ('<AcquisitionCycle TargetID="@OpenLink"><Name>500 ms</Name></AcquisitionCycle>'
                     '<Connection TargetID="@OpenLink"><Name>HMI_Connection_1</Name></Connection>'
                     '<ControllerTag TargetID="@OpenLink"><Name>%s</Name></ControllerTag>' % plc)
        else:
            links = ('<DataType TargetID="@OpenLink"><Name>%s</Name></DataType>' % htype)
        out.append(
            '      <Hmi.Tag.Tag ID="%s" CompositionName="Tags">\n        <AttributeList>%s</AttributeList>\n'
            '        <LinkList>%s</LinkList>\n'
            '        <ObjectList><MultilingualText ID="%sA" CompositionName="Comment"><ObjectList><MultilingualTextItem ID="%sB" CompositionName="Items"><AttributeList><Culture>%s</Culture><Text>%s</Text></AttributeList></MultilingualTextItem></ObjectList></MultilingualText></ObjectList>\n'
            '      </Hmi.Tag.Tag>\n' % (tid, attrs, links, tid, tid, CULT, escape(cmt)))
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.Tag.TagTable ID="0">\n    <AttributeList><Name>%s</Name></AttributeList>\n    <ObjectList>\n%s'
            '    </ObjectList>\n  </Hmi.Tag.TagTable>\n</Document>\n' % (TAGS_PROD, "".join(out)))


def gen_textlist(name, entries):
    """Lista de texto de valores (ListRange Decimal); cada entrada From = To = valor (formato verificado no V21)."""
    d = Doc()
    ents = ""
    for val, txt in entries:
        ents += ('<Hmi.TextGraphicList.TextListEntry ID="%s" CompositionName="Entries"><AttributeList><From>%d</From><To>%d</To></AttributeList>'
                 '<ObjectList>%s</ObjectList></Hmi.TextGraphicList.TextListEntry>' % (d.id(), val, val, d.mltext("Text", txt)))
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.TextGraphicList.TextList ID="0"><AttributeList><ListRange>Decimal</ListRange><Name>%s</Name></AttributeList>'
            '<ObjectList>%s</ObjectList></Hmi.TextGraphicList.TextList>\n</Document>\n' % (name, ents))


def gen_graphic():
    """Gráfico do projeto (coleção Graphics) no formato da exportação do V21: imagem em '<nome> files\\DefaultImageStream.png'."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Document>\n  <Engineering version="V21" />\n'
            '  <Hmi.Globalization.MultiLingualGraphic ID="0">\n    <AttributeList>\n'
            '      <DefaultDithering>false</DefaultDithering>\n'
            '      <DefaultImageStream external="path">%s files\\DefaultImageStream.png</DefaultImageStream>\n'
            '      <DefaultSmoothness>false</DefaultSmoothness>\n      <Name>%s</Name>\n'
            '    </AttributeList>\n  </Hmi.Globalization.MultiLingualGraphic>\n</Document>\n' % (LOGO_GRAPHIC, LOGO_GRAPHIC))


def main():
    global USE_FONTS
    src, out = sys.argv[1], sys.argv[2]
    USE_FONTS = "--fonts" in sys.argv
    os.makedirs(out, exist_ok=True)
    files = {"Tags_DB_IHM.xml": gen_tags(src), "Modelo_AUPRO.xml": gen_template(),
             TAGS_PROD + ".xml": gen_tags_prod(),
             TL_ETAPA + ".xml": gen_textlist(TL_ETAPA, ETAPAS), TL_MOTIVO + ".xml": gen_textlist(TL_MOTIVO, MOTIVOS)}
    for name, num, _ in SCREENS:
        files["Stub_%s.xml" % name] = stub_screen(name, num)
    for name, fn in zip([s[0] for s in SCREENS], (gen_01, gen_02, gen_03, gen_04, gen_05, gen_06, gen_07, gen_08)):
        files[name + ".xml"] = fn()
    files[LOGO_GRAPHIC + ".xml"] = gen_graphic()
    for fn, txt in files.items():
        with open(os.path.join(out, fn), "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)
    gdir = os.path.join(out, LOGO_GRAPHIC + " files")
    os.makedirs(gdir, exist_ok=True)
    shutil.copyfile(LOGO_FILE, os.path.join(gdir, "DefaultImageStream.png"))
    print("gerados:", ", ".join(sorted(files)))


if __name__ == "__main__":
    main()
