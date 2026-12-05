# Cabecalho comum 1920 x 72: logo Exxer + "AUPRO4000 · Supervisório", navegacao com aba ativa, estado do CLP, alarmes, modo, data/hora.
from ui2 import *
cur = load_cur('Header')
E = []
E.append({**rect(0, 0, W, HDR_H, WHITE, WHITE, 0), "IsWidthAlign": True})
E.append({**rect(0, HDR_H - 3, W, 3, PURPLE, PURPLE, 0), "IsWidthAlign": True})
E.append({"Type": "Image", "ImageName": "ExxerLogo", "Left": 24, "Top": 17, "Width": 208, "Height": 36})
E.append(rect(252, 14, 1, 42, BORDER, BORDER, 0))
E.append(text(270, 9, 360, 32, 'AUPRO4000 · Supervisório', 23, bold=True, font=FT))
E.append(text(271, 40, 360, 22, 'Bancada didática de processos', 15, color=MUTED))
PAGES = [('Visão geral', 'MainPage'), ('Malhas PID', 'Malhas_PID'), ('Tendências', 'Tendencias'),
         ('Acionamentos', 'Acionamentos'), ('Energia', 'Energia'), ('Alarmes', 'Alarmes')]
X0, BW, GAP = 636, 150, 8
for i, (l, d) in enumerate(PAGES):
    x = X0 + i * (BW + GAP)
    E.append(nav(x, 10, BW, 46, l, d, 17))
    # aba ativa: barra roxa sob o botao da tela aberta
    E.append({**rect(x, HDR_H - 9, BW, 6, PURPLE, PURPLE, 0), "Dynamics": [{"Type": "VisibilityDynamic", "VisibleLink": f"@Display.{d}.IsOpened"}]})
# estado (lado direito)
R = []
x = 1592
R.append(led(x, 15, tag('Com/ComunicacaoOK'), on=ON, off=RED))
R.append(text(x + 26, 10, 80, 26, 'CLP', 17, bold=True))
R.append(colorby(text(x, 40, 170, 26, '{' + tag('Status/ModoTexto') + '}', 17, bold=True), tag('Status/Modo_Automatico'), [(0, INK), (1, ON)]))
R.append(colorby(text(x + 84, 10, 130, 26, 'Alarmes: {@Alarm.TotalCount}', 17, bold=True), '@Alarm.TotalCount', [(0, MUTED), (1, RED)]))
R.append(rect(1786, 14, 1, 42, BORDER, BORDER, 0))
R.append(text(1796, 6, 116, 32, '{@Client.Time}', 22, bold=True, align='Right'))
R.append(text(1796, 40, 116, 22, '{@Client.Date}', 15, color=MUTED, align='Right'))
for e in R: e['IsLeftAlign'] = True
E += R
contents = ('CSharp\r\npublic void DisplayOpening() {\r\n\t// números e datas no formato brasileiro (1,50 bar; dd/mm/aaaa)\r\n'
            '\tSystem.Globalization.CultureInfo ci = new System.Globalization.CultureInfo("pt-BR");\r\n'
            '\tSystem.Globalization.CultureInfo.DefaultThreadCurrentCulture = ci;\r\n'
            '\tSystem.Threading.Thread.CurrentThread.CurrentCulture = ci;\r\n'
            '\t@Client.CultureInfo = "pt-BR";\r\n}\r\npublic void DisplayIsOpen() {\r\n}\r\npublic void DisplayClosing() {\r\n}\r\n'
            '//This method is only called on Dialog displays\r\npublic bool DialogOnOK() {\r\n\treturn true;\r\n}')
D = {"Name": "Header", "PanelType": "Canvas", "DisplayMode": "Page", "Navigate": False, "Size": f"{W} x {HDR_H}", "OnResize": "StretchUniform",
     "LockedHeight": True, "Width": W, "Height": HDR_H, "Background": WHITE, "Description": "Cabeçalho comum (identidade Exxer), navegação e estado",
     "Elements": E, "Contents": contents}
if cur and 'NamespaceDeclarations' in cur: D['NamespaceDeclarations'] = cur['NamespaceDeclarations']
json.dump([D], open('o_Header.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Header', len(E))
