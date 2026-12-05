# Gera o OB30 novo (LAD) a partir do export: PIDs chamados sempre (EN direto da barra), Reset = Reset_PID_* (FC6),
# malhas da bomba com saídas próprias (POT_BOMBA_NIVEL/_PRESSAO/_VAZAO). Correção I2 da revisão 2026-12-05.
import re, sys
src = open('OB30_original.xml', encoding='utf-8-sig').read()
units = re.split(r'(?=<SW.Blocks.CompileUnit )', src)
cfg = {  # instância -> (tag Hab, tag Reset, saída nova ou None)
 'PID_TEMPERATURA': ('Hab_PID_Temp', 'Reset_PID_Temp', None),
 'PID_NIVEL': ('Hab_PID_Nivel', 'Reset_PID_Nivel', 'POT_BOMBA_NIVEL'),
 'PID_VAZÃO': ('Hab_PID_Vazao', 'Reset_PID_Vazao', 'POT_BOMBA_VAZAO'),
 'PID_PRESSAO': ('Hab_PID_Pressao', 'Reset_PID_Pressao', 'POT_BOMBA_PRESSAO'),
 'PID_Valvula': ('Hab_PID_Valvula', 'Reset_PID_Valvula', None),
}
coment = {
 'PID_TEMPERATURA': 'Malha de temperatura do TQ-01: o PID_TEMPERATURA é chamado sempre. Com Hab_PID_Temp = 1 (Reset_PID_Temp = 0) compara PV_Temp com SP_Temp e calcula a potência do aquecedor (POT_AQUECEDOR); malha desligada: Reset = 1, modo inativo, saída 0.',
 'PID_NIVEL': 'Malha de nível do TQ-02: o PID_NIVEL é chamado sempre. Com Hab_PID_Nivel = 1 (Reset_PID_Nivel = 0) compara NIVEL_LITROS com SP_Nivel; a saída vai para POT_BOMBA_NIVEL e o FC1 a copia para POT_BOMBA. Malha desligada: Reset = 1, saída 0.',
 'PID_VAZÃO': 'Malha de vazão pela bomba: o PID_VAZÃO é chamado sempre. Com Hab_PID_Vazao = 1 (Reset_PID_Vazao = 0) compara VAZAO_REAL com SP_Vazao; a saída vai para POT_BOMBA_VAZAO e o FC1 a copia para POT_BOMBA. Malha desligada: Reset = 1, saída 0.',
 'PID_PRESSAO': 'Malha de pressão do TQ-01: o PID_PRESSAO é chamado sempre. Com Hab_PID_Pressao = 1 (Reset_PID_Pressao = 0) compara PRESSAO_REAL com SP_Pressao; a saída vai para POT_BOMBA_PRESSAO e o FC1 a copia para POT_BOMBA. Malha desligada: Reset = 1, saída 0.',
 'PID_Valvula': 'Malha de vazão pela válvula FV102: o PID_Valvula é chamado sempre. Com Hab_PID_Valvula = 1 (Reset_PID_Valvula = 0) compara VAZAO_REAL com SP_Vazao e calcula a abertura da válvula (MV_Valvula). Malha desligada: Reset = 1, saída 0.',
}
out = []
done = 0
for u in units:
    m = re.search(r'<Instance Scope="GlobalVariable" UId="\d+">\s*<Component Name="([^"]+)" />', u)
    if not m or m.group(1) not in cfg:
        out.append(u); continue
    inst = m.group(1); hab, rst, saida = cfg[inst]
    pid_uid = re.search(r'<Part Name="PID_(?:Compact|Temp)" Version="[^"]+" UId="(\d+)">', u).group(1)
    # contatos
    contatos = re.findall(r'<Part Name="Contact" UId="(\d+)"', u)
    u = re.sub(r'\s*<Part Name="Contact" UId="\d+"\s*/>', '', u)
    u = re.sub(r'\s*<Part Name="Contact" UId="\d+">\s*<Negated Name="operand" />\s*</Part>', '', u)
    # acessos Hab_PID_*: o da própria malha vira Reset_PID_*; os outros saem
    accs = re.findall(r'<Access Scope="GlobalVariable" UId="(\d+)">\s*<Symbol>\s*<Component Name="(Hab_PID_\w+)" />\s*</Symbol>\s*</Access>', u)
    rst_uid = None
    for uid, name in accs:
        if name == hab:
            rst_uid = uid
            u = re.sub(r'(<Access Scope="GlobalVariable" UId="%s">\s*<Symbol>\s*<Component Name=")%s(" />)' % (uid, name), r'\g<1>%s\g<2>' % rst, u)
        else:
            u = re.sub(r'\s*<Access Scope="GlobalVariable" UId="%s">\s*<Symbol>\s*<Component Name="%s" />\s*</Symbol>\s*</Access>' % (uid, name), '', u)
    assert rst_uid
    # fios dos contatos: remove os que tocam um contato; o que ia para o en do PID vira barra -> en
    def fio(mw):
        w = mw.group(0)
        if any(re.search(r'UId="%s"' % c, w) for c in contatos) and 'NameCon' in w:
            if re.search(r'<NameCon UId="%s" Name="en" />' % pid_uid, w):
                return re.sub(r'<NameCon UId="\d+" Name="out" />', '<Powerrail />', w)
            return ''
        return w
    u = re.sub(r'\s*<Wire UId="\d+">.*?</Wire>', fio, u, flags=re.S)
    # Reset: OpenCon -> IdentCon do Reset_PID_*
    u, n = re.subn(r'<OpenCon UId="\d+" />(\s*<NameCon UId="%s" Name="Reset" />)' % pid_uid, r'<IdentCon UId="%s" />\1' % rst_uid, u)
    assert n == 1, inst
    if saida:
        u, n = re.subn(r'<Component Name="POT_BOMBA" />', '<Component Name="%s" />' % saida, u); assert n == 1
    # comentário da rede
    u = re.sub(r'(<MultilingualText ID="\w+" CompositionName="Comment">.*?<Text>)[^<]*(</Text>)', lambda mm: mm.group(1) + coment[inst] + mm.group(2), u, count=1, flags=re.S)
    assert '<Powerrail />' in u and 'Contact' not in u, inst
    out.append(u); done += 1
assert done == 5
res = ''.join(out)
res = res.replace('Interrupção cíclica: roda as 5 malhas PID_Compact em tempo fixo (o PID precisa de período constante).\nCada malha só roda com a sua memória Hab_PID_* (calculada no FC6). A saída vai para POT_BOMBA, POT_AQUECEDOR ou MV_Valvula.',
 'Interrupção cíclica (100 ms): chama as 5 malhas PID em tempo fixo (o PID precisa de período constante), SEMPRE (I2, 2026-12-05).\nMalha desligada: Reset_PID_* = 1 (NOT Hab_PID_*, calculado no FC6) = modo inativo, saída 0; ao ligar, o PID passa ao modo guardado em Mode (3 = automático).\nSaídas: POT_AQUECEDOR, MV_Valvula e POT_BOMBA_NIVEL/_PRESSAO/_VAZAO (o FC1 escolhe a da malha ativa em POT_BOMBA).')
assert 'SEMPRE (I2' in res
res = re.sub(r'<Created>[^<]*</Created>', '<Created>2026-12-05T18:00:00.0000000Z</Created>', res)
open('OB30_Cyclic_interrupt.xml', 'w', encoding='utf-8-sig').write(res)
print('ok', done)
