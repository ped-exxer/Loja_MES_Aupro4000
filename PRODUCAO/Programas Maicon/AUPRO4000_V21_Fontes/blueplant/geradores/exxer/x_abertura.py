# Tela de abertura (Content inicial do layout Startup): aplica a cultura pt-BR no cliente e abre a Visão geral.
# Motivo: a primeira tela criada junto com o layout ficava formatada em en-US (1.50); as telas criadas depois
# que a cultura é trocada saem em pt-BR (1,50; dd/mm/aaaa).
from ui2 import *
E = [{"Type": "Image", "ImageName": "ExxerLogo", "Left": 776, "Top": 400, "Width": 368, "Height": 64},
     text(560, 500, 800, 40, 'AUPRO4000 · Supervisório', 28, bold=True, align='Center', font=FT),
     text(560, 548, 800, 30, 'Abrindo a visão geral…', 18, color=MUTED, align='Center')]
cb = ('CSharp\r\npublic void DisplayOpening() {\r\n}\r\n'
      'public void DisplayIsOpen() {\r\n\t// a cultura já foi trocada em DisplayOpening (code-behind comum): abre a Visão geral\r\n'
      '\t@Client.OpenDisplay("MainPage");\r\n}\r\npublic void DisplayClosing() {\r\n}\r\n'
      '//This method is only called on Dialog displays\r\npublic bool DialogOnOK() {\r\n\treturn true;\r\n}')
D = page('Abertura', E, 'Abertura: aplica pt-BR no cliente e abre a Visão geral', {"Contents": cb})
json.dump([D], open('o_Abertura.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Abertura', len(E))
