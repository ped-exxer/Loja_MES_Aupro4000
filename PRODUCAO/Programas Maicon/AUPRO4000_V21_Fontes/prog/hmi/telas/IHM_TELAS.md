# Telas da IHM HMI_1 (KTP700 Basic) – AUPRO4000

Criadas por TIA Openness V21 em 03/12/2026, no projeto `AUPRO4000_V21.ap21`.
Backup antes da mudança: `AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261203_1837_antes-telas-IHM.zap21`.

## O que foi criado

| Item | Detalhe |
|---|---|
| Conexão | `HMI_Connection_1` (HMI_1 10.0.100.21 ↔ PLC_1 10.0.100.20, PN/IE_1) |
| Tabela de tags | `Tags_DB_IHM`: 104 tags simbólicas em `DB_IHM` (86 de `IHM_DB_IHM.xml` + 18 `Al_*` = `DB_IHM.Alarme.*`), ciclo 500 ms, aquisição "Visible" |
| Modelo | `Modelo_AUPRO`: cabeçalho azul, lâmpada de emergência (`St_Emergencia_OK`: verde = OK, vermelho = acionada) e barra de navegação com 6 botões (ActivateScreen); 7 desde 05/12/2026 (Produção) |
| Telas | `01_Visao_Geral` (nº 11) … `06_Alarmes` (nº 16), 800×480, todas ligadas ao modelo; `07_Producao` (nº 17) e `08_Confirma_Abortar` (nº 18) desde 05/12/2026 |
| Não mexido | `Default tag table`. (`Screen_1` foi apagada depois pelo usuário; na exportação de 03/12/2026 19:42 ela não existe mais.) |

Compilação depois da importação: HMI_1 0 erros / 0 avisos (96 tags usadas); PLC_1 0 erros (1 aviso de topologia já existente do AL1306). Projeto salvo.

## Telas

Prévia aproximada em `previa\*.png` (desenho gerado pelo `preview.py`, não é captura do TIA).

- **01_Visao_Geral** – Processo: nível TQ-02 (L), pressão TQ-01 (bar), vazão VPT10, temperatura TQ-01 (°C), posição FV102 (%). Equipamentos: bomba FY102 e ventilador FY105 (lâmpada ligado verde, falha vermelha, velocidade real %), aquecedor (ligado + potência %), dreno VY01, bomba em malha. Painel IO-Link: LT105 mm, FTIT105 L/h, PTT105 bar, TE-105b (reservatório) / TE-105a (TQ-02) °C (antes TT105a/b; renomeados em 2026-12-05).
- **02_Inversores** – FY102 e FY105: botões Liga (SetBit) / Desliga (ResetBit) em `Cmd_Liga_Bomba_FY102` e `Cmd_Liga_Arrefecimento`, SP de velocidade (entrada), abertura FV105 (entrada), referência enviada, velocidade real, lâmpadas Pronto, Operando, Falha, Alarme (amarela), Comunicação OK (vermelha se 0), Falha (contato). Botão **Reset falhas**: Press = SetBit, Release = ResetBit em `Cmd_Reset_Falhas`.
- **03_Malhas_PID** – 5 malhas (nível, pressão, vazão pela bomba, temperatura, vazão pela FV102): Liga/Desliga em `Cmd_PID_*`, lâmpada `St_PID_*_Ativo`, SP (entrada), PV, MV. Manual: bomba FY102, aquecedor, válvula FV102 (Liga/Desl. + valor % de manual) e dreno VY01 (Abre/Fecha).
- **04_Instrumentos** – 5 Vivace PA com valor e lâmpada de status PA (`St_Inst_OK_*`, vermelho = ruim); 5 valores IO-Link com lâmpada de PD válido (`IOL_*_OK`); (o aviso "Escalas IO-Link PROVISÓRIAS" foi removido em 04/12/2026).
- **05_Energia** – PM5340: V, A, Hz, FP, kW, kVAR, kVA, kWh e lâmpada de comunicação.
- **06_Alarmes** – 18 lâmpadas vermelhas com texto, uma por bit de `DB_IHM.Alarme`; botão Reset falhas. (A área "Arraste aqui a Alarm view" foi removida do gerador em 03/12/2026, como o usuário já tinha feito no projeto.)

## Estilo plano (cantos retos) – 03/12/2026

O fundo dos painéis aparecia com cantos arredondados porque o `Rectangle` do WinCC (KTP700 Basic) vem com
`RoundCornerHeight`/`RoundCornerWidth` = 20 quando o XML não informa esses atributos. Os botões vinham com
`CornerStyle` = Round e as cores do design (`UseDesignColorSchema` = true). Agora o gerador grava:

| Objeto | Atributos |
|---|---|
| Rectangle (cabeçalho, barra de navegação, fundo e faixa dos painéis, aviso) | `RoundCornerHeight`/`RoundCornerWidth` = 0, `BackFillStyle` Solid, `EdgeStyle` Solid, borda 1 px |
| Button | `CornerStyle` Pointed, `CornerRadius` 0, `UseDesignColorSchema` false, fundo 225,230,236, borda 110,122,135 (1 px, Solid), texto 30,30,30, sem gradiente |
| IOField | `UseDesignColorSchema` false, fundo branco, borda 150,160,170 (1 px, Solid), `CornerRadius` 0, texto 30,30,30 |
| Circle (lâmpadas) | sem mudança |

Layout, textos, tags, eventos e animações não mudaram. Validado no projeto headless descartável
(`validacao_headless_estilo.log`: importação OK; só os 2 erros do ambiente de sempre).
Importação no projeto: `fonte_xml\plan_estilo.txt` (MODCHECK, BACKUP `antes-estilo-telas`, modelo + 6 telas com
Override numa transação, compilação e salvamento só com 0 erros). Não mexe em tags, conexão, alarmes nem em outras telas.

Aplicado no projeto em 03/12/2026 19:56 (`importacao_estilo.log`). Backup antes da mudança:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261203_1956_antes-estilo-telas.zap21`. Compilação depois: PLC_1 0 erros /
0 avisos, HMI_1 0 erros / 0 avisos (98 tags usadas; a tela inicial configurada pelo usuário continuou válida). Projeto salvo.
`export_projeto\` atualizado com a exportação depois da importação.

Objetos usados (só os verificados no V21): Rectangle, TextField, Circle com RangeAppearanceAnimation (faixas 0/0 e 1/1), IOField (ProcessValue → tag), Button (Click/Press/Release com SetBit/ResetBit/ActivateScreen), fonte Tahoma em negrito nos títulos.

## Logo e paleta da empresa – 04/12/2026

Paleta: PURPLE ROBOT `#8036C5` (128,54,197), BLUE SKILL `#45C8BB` (69,200,187), ELECTRICAL ORANGE `#FF5C29`
(255,92,41). Estilo plano mantido (cantos 0, borda 1 px); layout, textos, tags, eventos e animações não mudaram.

| Elemento | Cor |
|---|---|
| Cabeçalho (modelo) | roxo #8036C5, título e "Emergência" em branco; logo branco à esquerda |
| Título da tela | branco, agora em X = 76 (à direita do logo) |
| Barra de navegação | roxo escuro 72,28,116 |
| Botões de navegação | fundo branco, texto roxo #8036C5, borda 200,180,228 |
| Tela atual | faixa Blue Skill #45C8BB de 127×6 px logo acima do botão (`Nav_Tela_Atual`, em cada tela, Y 424) |
| Faixa de título dos painéis | roxo #8036C5, texto branco em negrito |
| Painel `Pnl_Alarmes` (06) | faixa laranja #FF5C29, texto branco |
| Aviso "Escalas IO-Link PROVISÓRIAS" (04) | fundo laranja #FF5C29, texto branco em negrito |
| Fundo das telas / painéis | 240,240,244 / branco, borda 196,196,206 |
| Botões das telas | fundo branco, borda e texto roxo #8036C5 |
| Campos de E/S | branco, borda 160,160,175, texto 30,30,30 |
| Lâmpadas | **sem mudança** (ISA-101): verde = ligado/OK, vermelho = falha/emergência, cinza = desligado, amarelo = alarme do inversor |

Logo: gráfico `Logo_Cabecalho` na coleção de gráficos do projeto (*Project graphics*), PNG opaco de 59×40 px com o
símbolo branco sobre o roxo do cabeçalho (`..\logo\logo_ihm_cabecalho_59x40.png`; não depende de transparência no
KTP700 Basic). No modelo: `Hmi.Screen.GraphicView` "Logo" em X 8, Y 4, 59×40, `AutoSizing` StretchPicture,
`Picture` → `Logo_Cabecalho`. Outras versões em `..\logo\`: `logo_branco*.png` e `logo_roxo*.png` (fundo
transparente), `logo_original.png`.

Formato do gráfico para o Openness V21 (descoberto exportando os gráficos padrão de um projeto headless):
`Logo_Cabecalho.xml` com `Hmi.Globalization.MultiLingualGraphic` (`DefaultImageStream external="path"` →
`Logo_Cabecalho files\DefaultImageStream.png`), importado por `project.GetService<GraphicsProvider>().Graphics.Import`
**antes** do modelo. O `TiaTool.exe` ganhou o tipo `HMIIMPORT graphic|arquivo` (fonte `TiaHmi.cs`).

Validação headless (`validacao_headless_logo_cores.log`): gráfico + modelo + 6 telas importados sem falha; só os 2
erros do ambiente de sempre; a exportação de volta tem o GraphicView com o link `Logo_Cabecalho` e a mesma imagem.
Importação no projeto: `fonte_xml\plan_logo_cores.txt` (MODCHECK, BACKUP `antes-logo-cores`, gráfico + modelo + 6 telas
com Override numa transação, compilação e salvamento só com 0 erros).

Aplicado no projeto em 04/12/2026 10:18 (`importacao_logo_cores.log`, com `TiaTool.exe` novo; o anterior ficou como
`TiaTool_prev.exe`). Backup antes da mudança:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261204_1017_antes-logo-cores.zap21`. Compilação depois: PLC_1 0 erros /
0 avisos, HMI_1 0 erros / 0 avisos (98 tags usadas). Projeto salvo. `export_projeto\` atualizado com a exportação depois
da importação. Falta só carregar (download) a HMI_1 no painel.

## Remoção dos avisos de desenvolvimento – 04/12/2026

O operador não deve ver notas de comissionamento. No gerador (`gen_telas.py`) foram tirados:

| Tela | Antes | Depois |
|---|---|---|
| 01_Visao_Geral | título do painel "IO-Link (escala provisória)" | "IO-Link (AL1306)" (igual à 04) |
| 04_Instrumentos | `Rect_Aviso` (fundo laranja) + `Txt_Aviso` "Escalas IO-Link PROVISÓRIAS: confirmar modelo ifm/IODD e ajustar DB_IHM.Param" | removidos (área livre acima da barra de navegação) |
| 05_Energia | `Txt_En_Nota` "Valores lidos pelo FB_PM5340_MODBUS (DB_PM5340) e copiados para DB_IHM.Energia" | removido |
| 06_Alarmes | título do painel "Alarmes ativos (DB_IHM.Alarme)" | "Alarmes ativos" |

Modelo, 02, 03, tags e gráfico do logo saem idênticos. Validado no projeto headless descartável
(`validacao_headless_remover_avisos.log`: importação OK; só os 2 erros do ambiente de sempre). `fonte_xml\` e
`previa\` já estão com a versão nova. Plano: `fonte_xml\plan_remover_avisos.txt` (MODCHECK, BACKUP
`antes-remover-avisos`, 4 telas com Override numa transação, compilação e salvamento só com 0 erros).

Aplicado no projeto em 04/12/2026 10:51 (`importacao_remover_avisos.log`; a primeira tentativa, às 10:49, parou no
MODCHECK porque o projeto tinha alterações não salvas, e o usuário salvou antes de repetir). Backup antes da mudança:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261204_1051_antes-remover-avisos.zap21`. Compilação depois: PLC_1 0 erros /
0 avisos, HMI_1 0 erros / 0 avisos (98 tags usadas). Projeto salvo. `export_projeto\` atualizado com a exportação depois
da importação. Falta carregar (download) a HMI_1 no painel. Os comentários das tags IO-Link ainda dizem "escala
provisória" (não aparecem na IHM; fora deste escopo).

## Tela Produção (OP do MES) – 05/12/2026

Backup antes da mudança: `AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1447_antes-tela-producao.zap21`
(o projeto tinha alterações não salvas: foi salvo antes do arquivo, como nas rodadas anteriores). Só a HMI_1 mudou;
o PLC_1 foi apenas compilado (0 erros / 0 avisos).

| Item | Detalhe |
|---|---|
| Tela `07_Producao` (nº 17) | (simplificada na mesma data, à tarde: ver a seção "Telas mais limpas" abaixo.) Versão inicial – Comandos: lâmpada + botões **Automático** (SetBit) / **Manual** (ResetBit) em `Cmd_Modo_Automatico`; **Iniciar / Retomar** (verde, SetBit em `Cmd_Iniciar_Retomar`, o CLP zera); **Parar após a batelada** (SetBit, o CLP zera); **Abortar OP...** (vermelho, abre a confirmação); **Somente local** (lâmpada + Liga/Desl. em `Cmd_Somente_Local`). Estado: Produção habilitada, MES conectado (vermelho se 0), Pedido disponível, Pronta para pedido, MES lendo o fim da OP (amarelo), OP em pausa (amarelo). OP: número, etapa (lista de texto), rodada X / Y, motivo da pausa (lista de texto), tempo na etapa e tempo da OP (s), receita (volume L, temperatura °C, vazão L/min, pressão bar) e passo |
| Tela `08_Confirma_Abortar` (nº 18) | 2ª etapa do Abortar: número da OP, aviso, **Sim, abortar a OP** (SetBit `Cmd_Abortar_OP` + volta à Produção) e **Não, voltar**. Fora da barra de navegação (a faixa marca a Produção) |
| Modelo | barra com **7** botões de 110 px (passo 114): Visão geral, **Produção**, Inversores, Malhas PID, Instrumentos, Energia, Alarmes. A faixa `Nav_Tela_Atual` das telas 01–06 mudou de posição/largura por isso |
| `06_Alarmes` | 28 lâmpadas (2 colunas × 14, 22 px): as 18 de antes + 10 novas (`Alarmes_W2` bits 2–11: tempo-limite da etapa, OP em pausa (amarela), instrumento ruim na OP, TQ-02 sem produto, B1/M1 sem girar, aquecedor manual por tempo (amarela), temperatura máx. do aquecedor, aquecimento implausível, tempo máximo da OP); Reset falhas à direita, embaixo |
| Tabela `Tags_Producao` | 33 tags simbólicas, 500 ms, Visible: `Cmd_Somente_Local`, `Cmd_Modo_Automatico`, `Cmd_Iniciar_Retomar`, `Cmd_Parar_Apos_Batelada`, `Cmd_Abortar_OP` (DB_IHM.Cmd 1.3–1.7); `Op_*` de `DB_OP.Status` (Producao_Habilitada, Pronto_Para_Pedido, Pedido_Disponivel, MES_OK, OP_Pausada, Aguarda_Leitura_Fim, Passo, Etapa, Motivo_Parada, OpExecucao, Rodada, Rodadas, `Op_Tempo_Etapa_s`/`Op_Tempo_OP_s` com escala linear ms → s) e de `DB_OP.Pedido` (SpVolume, SpTemperatura, SpVazao, SpPressao); 10 `Al_*` (`DB_IHM.Alarme` 92.2–92.5 e `DB_OP.Alarme.*`). `Tags_DB_IHM` não foi reimportada |
| Listas de texto | `TL_Etapa_OP` (0 Nenhuma, 1 Pressurizar, 2 Aquecer, 3 Transferir, 4 Aguardar, 5 Devolver, 6 Resfriar) e `TL_Motivo_Pausa` (0 Nenhum, 1 Intertravamento, 2 Emergência, 3 Instrumento ruim, 4 Tempo-limite, 5 Modo manual): o operador precisa ler etapa e motivo sem tabela de códigos |

Primeira tentativa (`importacao_producao.log`): a confirmação do Abortar era uma camada na própria tela com
`SingleBitVisibilityAnimation` numa tag interna Bool; importou, mas a compilação da HMI_1 deu 5 erros ("has invalid
properties") e o projeto **não** foi salvo. Correção (`importacao_producao_2.log`, mesmo backup via `BACKUPOK`): tela
de confirmação `08_Confirma_Abortar` e `Tags_Producao` sem a tag interna. Compilação: PLC_1 0 erros / 0 avisos
(SW e HW+SW), HMI_1 0 erros / 0 avisos. Projeto salvo. Planos: `fonte_xml\plan_producao.txt` e `plan_producao_2.txt`.
`export_projeto\` atualizado (com as listas de texto). Prévia: `previa\07_Producao.png`, `08_Confirma_Abortar.png`,
`06_Alarmes.png`.

Alarmes discretos novos: o Openness clássico não cria alarmes da IHM (`DiscreteAlarms` "is not supported by type
HmiTarget"). `prog\gen_alarms.py` gera `prog\hmi\IHM_Alarmes_Discretos.xlsx` com os 28 (1–18 iguais aos de antes,
19–28 = `Alarmes_W2` bits 2–11) e `IHM_Alarmes_Discretos_novos_19a28.xlsx` só com os 10 novos (para quem já importou os
18). Importação: passo manual 3 abaixo.

Também: `gen_tags` agora aplica a troca TT105a/b → TE105b/TE105a (feita no projeto em 05/12/2026), para o
`Tags_DB_IHM.xml` gerado bater com o projeto.

Falta: carregar (download) **só a HMI_1** no painel e conferir na bancada (seção "Conferência" abaixo).

### Conferência na bancada (tela Produção, versão simplificada de 05/12/2026 tarde)

1. Seletor Automático | Manual: o botão do modo ativo fica roxo com texto branco; em manual com OP rodando a OP vai para pausa (motivo "Modo manual" ao lado de "OP em pausa").
2. Iniciar / Retomar em automático sem emergência: "Produção ligada" acende; com pedido do MES, número da OP, etapa e receita aparecem.
3. Parar após a batelada: a OP em curso termina e "Produção ligada" apaga.
4. Abortar OP... → tela de confirmação → "Não, voltar" não faz nada; "Sim, abortar a OP" aborta (MES recebe como abortada).
5. Somente local (agora na 01, painel Equipamentos): cada toque alterna; laranja = ligado (o BluePlant não comanda), branco = desligado.
6. Receita da OP numa linha (ex.: "10 L · 45 °C · 4.0 L/min · 2.0 bar") bate com o pedido do MES; sem pausa, nada aparece ao lado de "OP em pausa".

## Telas mais limpas e sem bordas nos textos – 05/12/2026 (tarde)

Pedido do usuário: "deixe mais simples essa tela de produção, estou achando muito poluída" e "as telas possuem umas
bordas estranhas em alguns textos". Backup antes da mudança:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1505_antes-telas-simplificar.zap21` (o projeto tinha alterações
não salvas: foi salvo antes do arquivo, como nas rodadas anteriores). Só a HMI_1 mudou (modelo, 01–08 e a lista
`TL_Motivo_Pausa`); tabelas de tags, conexão, gráfico do logo e PLC_1 não foram tocados.

**Bordas.** O `TextField` do WinCC vem com `BorderWidth` 1 e `BorderColor` 0,0,0 quando o XML não informa, e era essa
a moldura preta fina dos rótulos e do título do cabeçalho. Padrão novo, em todas as telas e no modelo:

| Objeto | Estilo |
|---|---|
| Rótulos e títulos (TextField) | `BorderWidth` 0: texto simples sobre o fundo |
| Valor só de leitura (IOField/SymbolicIOField Output) | fundo cinza-claro 238,238,243, **sem borda** (`BorderWidth` 0) |
| Valor editável (IOField InOutput: SP, % manual) | fundo branco com borda cinza clara 196,196,208 (1 px): o operador vê onde pode tocar |
| Todos os IOField | `ShowLeadingZeros` false, texto centralizado na vertical, unidade com espaço antes (`Unit` = " L", " °C" …) |
| Faixas roxas de título dos quadros, botões, lâmpadas | sem mudança |

Obs.: o editor do TIA desenha o campo com o padrão de formato (ex.: `00000000`, `000.0`); no painel, com
`ShowLeadingZeros` = false, aparece só o valor ("1234", "12.5 L"). O pontilhado do fundo no editor é a grade do TIA.

**07_Producao** (antes: lâmpada + 2 botões de modo, Iniciar, Parar, Abortar, Somente local, dica, 6 lâmpadas de estado e
12 campos de OP):

| Quadro | Agora |
|---|---|
| Comandos | "Modo de operação": seletor **Automático \| Manual** (dois botões colados; o ativo fica roxo com texto branco por `RangeAppearanceAnimation` em `Cmd_Modo_Automatico`; SetBit / ResetBit como antes); **Iniciar / Retomar** (verde, 280×72, letra 20 negrito); **Parar após a batelada**; **Abortar OP...** (vermelho, abre a 08). A dica de texto e o "Somente local" saíram |
| Estado | só 3: **Produção ligada** (`Op_Producao_Habilitada`), **MES conectado** (`Op_MES_OK`, vermelho se 0), **OP em pausa** (`Op_OP_Pausada`, amarela) com o motivo em negrito ao lado (`TL_Motivo_Pausa`; a entrada 0 agora é um espaço não separável, então sem pausa não aparece nada; o FB3 zera o motivo fora do passo 90). Saíram Pedido disponível, Pronta para pedido e MES lendo o fim da OP |
| Ordem de produção | **OP** (número, letra 18 negrito), **Etapa** (lista de texto em letra 26 negrito, faixa larga) e **Receita** numa linha: volume `9999` L · temperatura `999` °C · vazão `99.9` L/min · pressão `9.9` bar. Saíram Rodada, Tempo etapa, Tempo da OP e Passo |

As tags que saíram da tela continuam em `Tags_Producao` (não usadas não contam no runtime: 123 tags usadas, antes 131).

**01_Visao_Geral**: botão alternado **Somente local** no painel Equipamentos, à direita da linha "Bomba em malha"
(`InvertBit` em `Cmd_Somente_Local`; laranja #FF5C29 com texto branco = ligado, branco com texto roxo = desligado).

**02–06, 08 e modelo**: só o estilo (rótulos sem borda e campos de valor no padrão acima); layout, textos, tags e
eventos iguais.

Construções novas, verificadas no V21: `RangeAppearanceAnimation` em `Button` (faixas 0/0 e 1/1 com BackColor e
ForeColor), `InvertBit`, fonte própria em IOField/SymbolicIOField/Button, `BorderWidth` 0 em TextField/IOField/
SymbolicIOField. Validação headless (`validacao_headless_simplificar.log`, manifesto `fonte_xml\manifest_headless.txt`
com `DBS_headless.db` = DB_IHM + DB_OP de `prog\didatico_depois\sources`; o `HmiBuild.cs` ganhou `IMPORT textlist`):
tudo importou e a exportação de volta manteve unidade com espaço, bordas 0 e animações (a compilação HMI headless
para nos 2 erros do ambiente de sempre, então a prova final foi a compilação no projeto).

Importação no projeto: `fonte_xml\plan_telas_simplificar.txt` (SAVE, BACKUP, lista + modelo + 8 telas com Override numa
transação, compilação, salvamento) → PLC_1 0 erros / 0 avisos (SW e HW+SW, nada recompilado), HMI_1 0 erros / 1 aviso
(entrada 0 vazia em `TL_Motivo_Pausa`: "No en-US language text defined"). Corrigido com
`fonte_xml\plan_telas_simplificar_2.txt` (BACKUPOK, MODCHECK, só a lista com U+00A0) → PLC_1 0/0, HMI_1 **0 erros /
0 avisos**. Projeto salvo. Logs: `importacao_simplificar.log`, `importacao_simplificar_2.log`. `export_projeto\`
atualizado; `previa\*.png` regeneradas (o `preview.py` agora desenha o estilo novo: sem borda, valores de exemplo sem
zeros, fontes e o estado 1 das animações).

Falta: **um único download da HMI_1** no painel (se quiser, importe antes a planilha de alarmes discretos, passo
manual 3 abaixo, e compile; assim um download só leva tudo).

## Passos manuais no TIA Portal

1. **Tela inicial**: HMI_1 > *Runtime settings* > *General* > *Start screen* = `01_Visao_Geral` (o Openness clássico não expõe esse ajuste; hoje é `Screen_1`). Depois, se quiser, apague `Screen_1`.
2. **Alarm view** (opcional): o usuário preferiu não usar; a `06_Alarmes` fica só com as lâmpadas. Se quiser, *Toolbox* > *Controls* > *Alarm view* na área livre abaixo do painel. O Openness V21 não importa AlarmView.
3. **Alarmes discretos**: HMI_1 > *HMI alarms* > aba *Discrete alarms* > botão *Import* (ícone na barra da tabela; ou botão direito na tabela > *Import*) > `prog\hmi\IHM_Alarmes_Discretos.xlsx` (28 alarmes; se os 18 primeiros já foram importados, use `IHM_Alarmes_Discretos_novos_19a28.xlsx`). Os gatilhos são `Alarmes_W1`/`Alarmes_W2`, que já existem em `Tags_DB_IHM`. Depois, compilar a HMI_1.
4. Conferir a unidade de vazão do VPT10 (as telas mostram o valor sem unidade).

## Como refazer

1. `python gen_telas.py ..\IHM_DB_IHM.xml <saída> --fonts` gera tags, stubs, modelo, telas e o gráfico do logo
   (`Logo_Cabecalho.xml` + pasta `Logo_Cabecalho files`). Prévia: `python preview.py <saída> previa`.
2. Validar num TIA headless descartável: `HmiBuild.exe <saída>\manifest.txt <out> <proj>` (fonte `HmiBuild.cs`; manifest = `PLC DB_IHM.db`, tags, stubs, modelo, telas, `COMPILE`, `EXPORTALL`). No projeto descartável sobram só 2 erros do ambiente (sem tela inicial, PLC sem senha de dados confidenciais).
3. Importar no projeto com `TiaTool.exe plan telas/plan_telas.txt` (`fonte_xml\plan_telas.txt`): MODCHECK, BACKUP, transação, conexão, tags, stubs → modelo → telas (Override), commit, compilação e salvamento só com 0 erros.
   Desde 05/12/2026 também `Tags_Producao.xml` (tagtable) e `TL_Etapa_OP.xml`/`TL_Motivo_Pausa.xml` (textlist), importados antes das telas (`fonte_xml\plan_producao.txt`). Para testar sem mexer no projeto: plano com `KEEPGOING`, `BEGIN`, importações e `ENDTEST` (rollback; a compilação dentro da transação não é possível, então os erros de compilação só aparecem depois do commit).

Ordem obrigatória: listas de texto e tags → stubs das telas → modelo (os botões do modelo apontam para as telas) → telas completas (apontam para o modelo e umas para as outras: a 07 abre a 08 e a 08 volta à 07).

Arquivos: `fonte_xml\` (XML gerado e validado), `export_projeto\` (exportação do projeto depois da importação), `validacao_headless.log`, `importacao_projeto.log`.
