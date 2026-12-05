import json, spec
cmds=[r['n'] for r in spec.R if r['n'].startswith('Bancada/Cmd/')]
print(len(cmds))
vida = """// Vida do BluePlant (DB30.DBW256): +1 a cada 1 s. O CLP vigia (5 s).
int vbp = @Tag.Bancada/Com/VidaBP;
@Tag.Bancada/Com/VidaBP = (vbp + 1) % 65536;

// Vigia da vida do CLP (DB30.DBW4, +1 a cada 100 ms)
int vclp = @Tag.Bancada/Com/VidaClp;
bool boa = @Tag.Bancada/Com/VidaClp.Quality == 192;
if (boa && vclp != @Tag.Bancada/Com/VidaClpAnterior)
    @Tag.Bancada/Com/SegundosSemVida = 0;
else if (@Tag.Bancada/Com/SegundosSemVida < 9999)
    @Tag.Bancada/Com/SegundosSemVida = @Tag.Bancada/Com/SegundosSemVida + 1;
@Tag.Bancada/Com/VidaClpAnterior = vclp;
@Tag.Bancada/Com/ComunicacaoOK = (@Tag.Bancada/Com/SegundosSemVida < 5) ? 1 : 0;

// Assinatura 16#4250 ("BP") e versao 1 do layout
@Tag.Bancada/Com/AssinaturaOK = (@Tag.Bancada/Com/Assinatura == 16976 && @Tag.Bancada/Com/Versao == 1) ? 1 : 0;
"""
lines=["// Pulsos de comando: a tela escreve 1; depois de ~1 s este script volta o tag para 0.",
       "// O CLP (FC12) executa o comando e zera o bit no DB30; o 0 escrito aqui so arruma o tag local."]
for i,c in enumerate(cmds):
    lines.append(f"if (@Tag.{c} == 1) {{ @Tag.Bancada/Com/PulsoIdade[{i}] = @Tag.Bancada/Com/PulsoIdade[{i}] + 1; if (@Tag.Bancada/Com/PulsoIdade[{i}] >= 3) {{ @Tag.{c} = 0; @Tag.Bancada/Com/PulsoIdade[{i}] = 0; }} }} else @Tag.Bancada/Com/PulsoIdade[{i}] = 0;")
pulsos="\n".join(lines)+"\n"
json.dump([{"Name":"VidaBluePlant","Code":"CSharp","Domain":"Server","Period":"1000","InitialState":"Enabled","Description":"Vida do BluePlant (DB30.DBW256) a cada 1 s, vigia da vida do CLP e conferencia da assinatura","Contents":vida}],open('task1.json','w',encoding='utf-8'),ensure_ascii=False)
json.dump([{"Name":"PulsosComando","Code":"CSharp","Domain":"Server","Period":"500","InitialState":"Enabled","Description":"Volta para 0 os tags de comando em pulso (Bancada/Cmd/*) cerca de 1 s depois do clique","Contents":pulsos}],open('task2.json','w',encoding='utf-8'),ensure_ascii=False)
extra = """
// Textos para as telas
string[] etapas = { "Nenhuma", "Pressurizar", "Aquecer", "Transferir", "Aguardar", "Devolver", "Resfriar" };
int et = @Tag.Bancada/OP/Etapa;
@Tag.Bancada/OP/EtapaTexto = (et >= 0 && et < etapas.Length) ? etapas[et] : ("Código " + et);
string[] estados = { "Ociosa", "Em produção", "Parada", "Em falha" };
int es = @Tag.Bancada/OP/Estado;
@Tag.Bancada/OP/EstadoTexto = (es >= 0 && es < estados.Length) ? estados[es] : ("Código " + es);
string[] motivos = { "Nenhum", "Intertravamento", "Emergência", "Instrumento ruim", "Tempo-limite", "Modo manual" };
int mo = @Tag.Bancada/OP/Motivo_Parada;
@Tag.Bancada/OP/MotivoTexto = (mo >= 0 && mo < motivos.Length) ? motivos[mo] : ("Código " + mo);
@Tag.Bancada/Status/ModoTexto = (@Tag.Bancada/Status/Modo_Automatico == 1) ? "AUTOMÁTICO" : "MANUAL";
"""
t=json.load(open('task1.json',encoding='utf-8')); t[0]['Contents']=vida+extra
json.dump(t,open('task1.json','w',encoding='utf-8'),ensure_ascii=False)
