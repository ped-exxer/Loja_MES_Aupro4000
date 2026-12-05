# Preenche comentarios vazios (bloco e networks) do OB1 e do OB30 exportados em XML.
# So troca <Text /> dentro de MultilingualText CompositionName="Comment"; a logica LAD nao e tocada.
# Uso: python -I ob_comentarios.py <xml_entrada> <xml_saida> OB1|OB30
import re
import sys
from xml.sax.saxutils import escape

TEXTOS = {
    "OB1": [
        "Ciclo principal: chama os blocos do programa na ordem abaixo, a cada ciclo do CLP.\n"
        "1) FC6 comandos e intertravamentos  2) FC5 saídas digitais  3) FC2 entradas  4) FC8 IO-Link  "
        "5) FC1 saídas analógicas  6) FC10 inversores  7) FC7 medidor de energia. As malhas PID rodam no OB30.",
    ],
    "OB30": [
        "Interrupção cíclica: roda as 5 malhas PID_Compact em tempo fixo (o PID precisa de período constante).\n"
        "Cada malha só roda com a sua memória Hab_PID_* (calculada no FC6). A saída vai para POT_BOMBA, POT_AQUECEDOR ou MV_Valvula.",
        "Malha de temperatura do TQ-01: com Hab_PID_Temp, o PID_TEMPERATURA compara PV_Temp com SP_Temp e calcula a potência do aquecedor (POT_AQUECEDOR).",
        "Malha de nível do TQ-02: com Hab_PID_Nivel, o PID_NIVEL compara NIVEL_LITROS com SP_Nivel e calcula a velocidade da bomba B1 (POT_BOMBA).",
        "Malha de vazão pela bomba: com Hab_PID_Vazao, o PID_VAZÃO compara VAZAO_REAL com SP_Vazao e calcula a velocidade da bomba B1 (POT_BOMBA).",
        "Malha de pressão do TQ-01: com Hab_PID_Pressao, o PID_PRESSAO compara PRESSAO_REAL com SP_Pressao e calcula a velocidade da bomba B1 (POT_BOMBA).",
        "Malha de vazão pela válvula FV102: com Hab_PID_Valvula, o PID_Valvula compara VAZAO_REAL com SP_Vazao e calcula a abertura da válvula (MV_Valvula).",
    ],
}

src, dst, ob = sys.argv[1], sys.argv[2], sys.argv[3]
xml = open(src, encoding="utf-8-sig", newline="").read()
textos = list(TEXTOS[ob])

pat = re.compile(r'(CompositionName="Comment">\s*<ObjectList>\s*<MultilingualTextItem[^>]*>\s*<AttributeList>\s*<Culture>[^<]*</Culture>\s*)<Text />')

def troca(m):
    if not textos:
        return m.group(0)
    t = textos.pop(0)
    return m.group(1) + "<Text>" + escape(t) + "</Text>"

novo, n = pat.subn(troca, xml)
print("comentarios vazios encontrados:", n, "| sobrando sem uso:", len(textos))
open(dst, "w", encoding="utf-8-sig", newline="").write(novo)
