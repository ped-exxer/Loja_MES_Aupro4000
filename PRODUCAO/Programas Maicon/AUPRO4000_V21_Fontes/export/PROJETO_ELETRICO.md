# Projeto elétrico 208450 REV3 x programa do CLP (AUPRO4000)

Fonte: `D:\PRODUTOS\AUPRO4000\208450_PAINEL MONTADO AUPRO4000 SIEMENS S7-1200 220V - REV3.pdf` (Exxer, 10 páginas,
data 03/12/2026). Comparado com `export\plc_tags.tsv`, `export\blocks_txt\`, `export\hw_addresses.txt` e `export\ANALISE.md`.

Correspondência página do PDF → folha do projeto (a folha 7 "I/O digitais" do índice não está no PDF):

| Página PDF | Folha | Conteúdo |
|---|---|---|
| 1 | 1 | Capa: 220 Vca, 24 Vcc de comando, 2,4 kVA, 10,8 A, 60 Hz |
| 2 | 2 | Alimentação, PM5340, segurança (relé de emergência, contatores KMS0/KMS1) |
| 3 | 3 | Força: FY102/B1, TY104/TZ104, VY01, FY105/M1 |
| 4 | 4 | Comando: CPU (-A1), -A0, mestre IO-Link (-A2), IHM (-A3), switch (-A4), lista de E/S |
| 5 | 5 | Botões S1–S4 → %I0.0–%I0.3; saídas %Q0.0–%Q0.4 → relés RA0–RA4; RA5 |
| 6 | 6 | Chaves de campo → %I0.4–%I1.1, %I1.5; relés RA6–RA9 |
| 7 | 8 | Inversores FY102/FY105 (bornes), %QW64, %QW66, KM1, falhas %I1.2/%I1.3 |
| 8 | 9 | Rede: Profibus PA (LIT-101…FV-102), IO-Link (X0.1–X0.8), FV105 |
| 9 | 10 | Layout do painel e do painel de comando |
| 10 | 11 | Topologia de rede (PROFINET, Modbus TCP, Profibus DP/PA, IoT) |

---

## 1. Tabela de E/S da CPU (folha 4, detalhada nas folhas 5, 6 e 8) x programa

CPU na folha 10 (layout): **CPU 1215C DC/DC/DC 6ES7215-1AG40-0XB0**. Na folha 4 o bloco -A1 traz **6ES7214-1AG40-0XB0
(1214C)**, mas com 2 saídas analógicas, que a 1214C não tem: erro de desenho na folha 4. Não há SM nem SB desenhados.

### Entradas digitais

| Endereço | Projeto elétrico (descrição, origem) | Folha | Tag no programa | Situação |
|---|---|---|---|---|
| %I0.0 | LIGA BOMBA 1 — seletora S1 (XB5AD21), borne X3:15 | 5.B2 | `ED CM LG FY102` | OK |
| %I0.1 | LIGA RESISTOR TZ104 — seletora S2, X3:16 | 5.B3 | `ED CM LG B2` | **DIFERENTE**: no programa é a manopla da B2 |
| %I0.2 | LIGA VÁLVULA VY01 — seletora S3, X3:17 | 5.B4 | `ED CM LG TZ104` | **DIFERENTE**: no programa é o resistor |
| %I0.3 | LIGA ARREFECIMENTO — seletora S4, X3:18 | 5.B5 | `ED CM LG VY01` | **DIFERENTE**: no programa é a VY01 |
| %I0.4 | NÍVEL BAIXO TQ-02 — LSL101 (NA), direto | 6.F2 | `ED LSL101` | OK (sem uso no programa) |
| %I0.5 | NÍVEL ALTO TQ-02 — LSH101 (NA) via relé RA7 | 6.F3 | `ED LSH101` | OK |
| %I0.6 | PRESSÃO ALTA TQ-01 — PSH103 (pressostato), direto | 6.F4 | `ED PSH103` | OK |
| %I0.7 | TEMP. ALTA TQ-01 — TSH104 (termostato NA) via RA6 | 6.F6 | `ED TSH104` | OK |
| %I1.0 | NÍVEL BAIXO TQ-01 — LSL104 (NA), direto | 6.F7 | `ED LSL104` | OK |
| %I1.1 | NÍVEL BAIXO TQ-00 — LSL105 (NA) via RA8 | 6.F9 | `ED LSL105` | OK no endereço; ver lógica no item 7 |
| %I1.2 | FALHA B1 — relé do FY102, borne 18 (NF), COM 20 = 24 V | 8.C3 | `ED FL INV FY102` | OK |
| %I1.3 | FALHA M1 — relé do FY105, borne 18 (NF), COM 20 = 24 V | 8.C9 | `ED FL INV B2` | **RENOMEAR**: é o inversor do ventilador M1, não "bomba B2" |
| %I1.4 | EMERGENCIA — saída 33-34 do relé de segurança RS1 (1 = segurança OK) | 2.E11 | `ED EMERGENCIA` | OK (o programa já trata 0 = emergência) |
| %I1.5 | CONTRA SECO FSL102 — chave contraseco (NA) via RA9 | 6.F11 | `ED RESERVA 2` | **NOVO**: sinal real sem tag nem lógica |

### Saídas digitais

| Endereço | Projeto elétrico | Folha | Tag no programa | Situação |
|---|---|---|---|---|
| %Q0.0 | LIGA BOMBA 1 → relé RA0 → **DI0 (borne 23) do FY102**, em série com NF de RA7/RA8/RA9 | 5.C6 / 8.D3 | `SD FY102` | OK |
| %Q0.1 | LIGA RESISTOR TZ104 → RA1 → bobina do contator **KM1** (em série com NF de RA6/TSH104) | 5.C7 / 8.D6 | `SD TZ104` | OK |
| %Q0.2 | LIGA VÁLVULA VY01 → RA2 → solenoide VY01 (220 V, linha segura LS/NS) | 5.C8 / 3.C7 | `SD VY01` | OK |
| %Q0.3 | LIGA ARREFECIMENTO → RA3 → **DI0 (borne 23) do FY105** (ventilador M1) | 5.C9 / 8.D9 | `SD B2` | **RENOMEAR**: liga o M1 pelo FY105, não uma bomba B2 |
| %Q0.4 | BOMBA B1 60HZ → RA4 → **DI2 (borne 6) do FY102**, mesma cadeia de intertravamento | 5.C10 / 8.D3 | `SD VEL FIX FY102` | OK (sem lógica no programa) |
| %Q0.5 | RESERVA | 4.D | `SD SIN H1 FY102` | **NÃO EXISTE** sinaleiro H1 |
| %Q0.6 | RESERVA | 4.D | `SD SIN H2 B2` | **NÃO EXISTE** sinaleiro H2 |
| %Q0.7 | RESERVA | 4.D | `SD SIN H3 TZ104` | **NÃO EXISTE** sinaleiro H3 |
| %Q1.0 | RESERVA | 4.D | `SD SIN H4 VY01` | **NÃO EXISTE** sinaleiro H4 |
| %Q1.1 | RESERVA | 4.D | `SD RESERVA 1` | OK |

A sinalização agora é a torre luminosa de 5 segmentos IO-Link (-A2 X0.5, folha 9).

### Entradas e saídas analógicas

| Endereço | Projeto elétrico | Folha | Tag no programa | Situação |
|---|---|---|---|---|
| %IW64 | RESERVA | 4.E | `EA TT104` | **SEM CABO**: a temperatura vem do TIT-104 (VTT10, Profibus PA) |
| %IW66 | RESERVA | 4.E | — | OK |
| %QW64 (AQ0) | **CONTROLE TZ104** → entrada de controle 2(+)/1(−) do TY104 (fio #19) | 8.D5 / 3.E5 | `SA FY102` | **TROCADA** |
| %QW66 (AQ1) | **CONTROLE B1** → AI0+ (borne 4) do FY102, AI0− (12) em 0 V (fio #60) | 8.F1 | `SA TZ104` | **TROCADA** |

As duas saídas analógicas estão invertidas em relação ao programa: corrigir os endereços das tags (`SA TZ104` = %QW64,
`SA FY102` = %QW66) ou o FC1.

Observação (fora do PDF): as AQ da CPU 1215C são de corrente (0–20 mA). O FY102 precisa estar com a AI0 em corrente
(chave I/U da CU e p0756[0]) e a entrada de controle do TY104 (BC-124RF10A) precisa aceitar corrente; o PDF não diz o
tipo de sinal de nenhuma das duas.

---

## 2. Respostas

### 2.1 FY102 (bomba B1)

- Comando **por fio e também pela rede**. Folha 8: DI0 (borne 23) recebe 24 V pelo contato de RA0 (%Q0.0) — marcha;
  DI2 (borne 6) pelo contato de RA4 (%Q0.4); AI0 (bornes 4/12) recebe a %QW66 (AQ1, "CONTROLE B1") — referência de
  velocidade. O cabo de rede (CABO5/CABO6) também chega ao inversor; topologia (folha 11) mostra Profibus DP.
- Antes de RA0 e RA4 há uma cadeia de NF dos relés RA7 (LSH101, nível alto TQ-02), RA8 (LSL105, nível TQ-00) e RA9
  (FSL102, contraseco): intertravamento por fio, independente do CLP (folha 8, A3–D3).
- **%Q0.4 não é bypass.** O circuito de força (folha 3) mostra a B1 alimentada só pelo FY102, sem contator de bypass
  para a rede. %Q0.4 ("BOMBA B1 60HZ") só liga a DI2 do inversor; o 60 Hz depende da parametrização do G120 (por
  exemplo, velocidade fixa por DI2), que não está no PDF. Isso bate com o comentário da tag `SD VEL FIX FY102`
  ("seleção velocidade SP2") e corrige a hipótese "bypass" do ANALISE.md.
- Falha: relé do inversor, borne 18 (NF) → %I1.2. STO: RS1 14/24 → bornes 17 / P1 (STO1/STO2).
- Motor B1: 4 polos, 220 V, **1,5 cv**; inversor anotado como **0,75 kW / 1,7 A / 1 hp**, I linha 2,9 A, alimentado
  em L1/N1 (monofásico) por QM1 (K32A2C6, 6 A curva C). O motor está acima da potência anotada do inversor: conferir.
- **Ponte borne 69 → borne 28 obrigatória** (DI COM, comum das DI0–DI3, ao GND da CU240E-2). Não está no 208450 REV3;
  foi feita em campo em 2026-12-04 e é **definitiva**. Sem ela a DI0 não lê os 24 V e a permissão OFF2 fica em 0
  (ZSW1 = 16#EB60, OFF2 ativo e bloqueio de ligar, mesmo com STW1 = 16#047F e RA0 fechado).
- Permissão OFF2 pela DI0: **p0845[0] = r722.0** (com p0922 = 1 o p0844 fica preso em r2090.1). Depois que a permissão
  aparece, o inversor só parte com nova borda de ON (0→1). Partiu e chegou a 100 % pela rede às 16:47 de 2026-12-04.
- Numeração dos bornes: na CU240E-2, DI0 = borne 5, DI1 = 6, DI2 = 7, e o 23 é a saída a relé DO2. Os "borne 23" e
  "borne 6" da folha 8 não batem com a CU: conferir a numeração da folha 8.

### 2.2 FY105

- Aciona o **ventilador M1** (4 polos, 220 V, 0,5 cv / 0,37 kW, In 2,1 A), folha 3, por QM3 (K32A2C10, 10 A curva C).
  Não é bomba.
- Comandos por fio (folha 8): DI0 (borne 23) ← RA3 = **%Q0.3 "LIGA ARREFECIMENTO"**; DI2 (borne 6) ← RA5, cuja bobina
  vem do mestre IO-Link **-A2 X0.7 "HABILITA FY105"** (folha 5.C11 / folha 9); AI0+ (borne 4, fio #70) ← saída AO2
  do **conversor IO-Link 4…20 mA em -A2 X0.8**; a AO1 do mesmo conversor comanda a **FV105 "válvula de arrefecimento"**
  (4–20 mA, 24 V). Falha: borne 18 (NF) → **%I1.3 "FALHA M1"**. Sem intertravamento por fio.
- Logo: a "bomba de arrefecimento B2" do programa antigo (%Q0.3, %I0.1, %I1.3) corresponde, nesta bancada, ao
  arrefecimento pelo M1/FY105, mas o botão de arrefecimento agora é **%I0.3** (S4), não %I0.1. Não há bomba B2 no
  projeto. A velocidade do FY105 por fio vem do IO-Link, não da CPU.
- Mesma correção do FY102: **ponte borne 69 → borne 28 obrigatória** (não está no 208450 REV3), feita em campo em
  2026-12-04 e **definitiva**; permissão OFF2 pela DI0 (borne 5) em **p0845[0] = r722.0**; partida só com nova borda
  de ON depois da permissão. Partiu e chegou a 100 % pela rede às 16:47 de 2026-12-04. Os "borne 23" (DI0) e
  "borne 6" (DI2) da folha 8 não batem com a CU240E-2 (DI0 = 5, DI2 = 7, 23 = DO2): ver 2.1.

### 2.3 Aquecedor TY-104 / TZ-104

- **Analógico em %QW64 (AQ0), não %QW66.** TY104 = controlador de potência a tiristor **BC-124RF10A** (folha 3.E5):
  controle 2(+)/1(−) ← %QW64 (fio #19, folha 8.D5); entrada de inibição 4/5 pelo contato 13-14 de KM1.
- O contator **KM1** (LP1K0610BD, bobina 24 Vcc) é ligado por **%Q0.1** (RA1), em série com o NF de RA6 (TSH104,
  temperatura alta). Os contatos de força de KM1 alimentam o TY104 a partir da linha segura LS/NS (que cai na
  emergência) por QM2 (K32A2B6, 6 A curva B).
- Resistência TZ104: 1000 W, 220 V.

### 2.4 LIT-101

- Folha 9: LIT-101 = "TRANS NIVEL TANQ SUPERIOR", no spur S11 do distribuidor PA P+F R2-SP-IC6.
- O PDF **não informa modelo** (VPT10 ou VPT11), nem faixa, unidade ou volume do tanque, nem endereços PA. Os outros
  também aparecem sem modelo: FIT-102 "TRANS VAZÃO LINHA SUPERIOR", PIT-103 "TRANS PRESSÃO TANQ AQUECIMENTO",
  TIT-104 "TRANS TEMP TANQ AQUECIMENTO / RESERVATÓRIO" (dois PT100, R1 e R2), FV-102 (posicionador; o rótulo da folha
  9 diz "TRANM TEMP TANQ AQUECIMENTO", erro de texto). Os docs do repositório (`instrumentos.md`) dizem LIT-101 =
  VPT10; o hardware configurado usa `VPT11_NIVEL` — continua pendente, o PDF não resolve.

### 2.5 E/S completa

Ver seção 1. Resumo das diferenças com `plc_tags.tsv`:

1. %I0.1/%I0.2/%I0.3 deslocadas: elétrica = resistor / VY01 / arrefecimento; programa = B2 / resistor / VY01.
2. %QW64 e %QW66 trocadas (elétrica: QW64 = TY104, QW66 = FY102).
3. %IW64 sem cabo (RESERVA); a temperatura do programa (`EA TT104`) precisa vir do VTT10.
4. %Q0.5–%Q1.0 (sinaleiros H1–H4) não existem: RESERVA.
5. %I1.5 agora é FSL102 contraseco (programa: reserva).
6. %Q0.3 / %I1.3: são do FY105/M1 (ventilador), não de uma bomba B2.
7. Não há módulos SM/SB. -A0 (à esquerda da CPU) não tem código no PDF; na topologia ele é o mestre Profibus DP.
8. FY102 e FY105: falta no PDF a ponte borne 69 → 28 (DI COM → GND), obrigatória para a DI0 funcionar; feita em campo
   em 2026-12-04 (definitiva). Os bornes da folha 8 (DI0 = 23, DI2 = 6) não batem com a CU240E-2 (DI0 = 5, DI1 = 6,
   DI2 = 7, 23 = DO2): conferir a folha 8. Permissão OFF2 da DI0: p0845[0] = r722.0.

### 2.6 Medidor, rede, endereços e terminação

- Medidor: **Schneider PM5340 (METSEPM5340)**, folha 2. Comunicação **Ethernet** (porta 30, CABO9 → switch -A4,
  topologia: Modbus TCP/IP). Não há RS485 ligado. Tensão V1 ← L1, controle L1/N; corrente só **I1** por TC
  PACT MCR-V1-21-44-50-5A-1 (relação não legível além do código, que indica 50/5 A) — medição monofásica. Relés e
  entradas digitais do PM5340 não estão ligados.
- Rede (folhas 4 e 11): switch **-A4 SCALANCE XB005 (6GK5005-0BA00-1BA2)**, 5 portas: P1 → CPU X1 P1 (CABO1),
  P2 → IO-Link -A2 X22 (CABO2), P3 → IHM (CABO3), P4 → PM5340 (CABO9), P5 → tomada RJ45 frontal -RJ0 (CABO8).
  -A2 X21 → tomada frontal -RJ1 (CABO4). IHM **-A3 6AV6647-0AA11-3AX0 (KTP700 Basic PN)**. Mestre IO-Link
  **-A2 ifm AL1306**, porta "PROFINET" X21/X22. Roteador -A4.1 e PC -PC0 só aparecem na topologia (ligação "IoT"),
  sem desenho de fiação.
- **IPs: o PDF não lista nenhum endereço IP**, nem endereços Profibus DP/PA. (Fora do PDF, o arquivo
  `D:\PRODUTOS\AUPRO4000\IP's.txt` traz: roteador 10.0.100.1, PC 10.0.100.10, CLP 10.0.100.20, IHM 10.0.100.21,
  medidor "10.0.100.2210" — provavelmente erro de digitação, conferir. Não há IP do mestre IO-Link.)
- Profibus DP (topologia, folha 11): -A0 → -PC1 (P+F, alimentação/acoplamento PA) → FY105 → FY102. Chaves de
  terminação: **-A0 On, FY102 On, FY105 Off** (nota "posição chave do resistor (fim de linha)"); PC1 sem indicação.
  **Inconsistência**: nas folhas 4/8/9 os cabos vão -A0 → FY102 (CABO5) → FY105 (CABO6) → PC1 (CABO7); nessa ordem
  o FY102 ficaria no meio e não poderia estar com terminação On. Conferir no painel a ordem física.
- Profibus PA: PC1 "Filtro Pepperl Fuchs" alimenta o barramento de campo **P+F R2-SP-IC6** (spurs S11–S16:
  LIT-101, FIT-102, PIT-103, TIT-104, S15 livre, FV-102). O acoplador DP/PA não aparece como item separado.
- Cartão de controle dos inversores no PDF: **6SL3244-0BB12-1FA0**, desenhado com "PROFINET DP INTERFACE" e duas
  RJ45. Observação (fora do PDF): esse código é, até onde sei, a CU240E-2 **PN**; a CU240E-2 DP é 6SL3244-0BB12-1PA1.
  A topologia mostra conectores DP de 9 pinos nos inversores. Conferir a placa da CU, porque o hardware no TIA está
  como CU240E-2 DP. Painel de operação: 6SL3255-0AA00-4CA1 (BOP-2).

### 2.7 Outros pontos para adaptar o programa

- **Emergência / segurança** (folha 2): botão SS1 (XB5AS8444, 2 canais NF 21-22 / 31-32) → relé **Schneider
  Preventa XPSAF5130 (-RS1)**; rearme SS2 (botão azul iluminado XB5AW36B5) com realimentação NF 21-22 de KMS0 e KMS1.
  Saídas do RS1: 13-14 → bobina KMS0 e STO1; 23-24 → bobina KMS1 e STO2; 33-34 → %I1.4. KMS0+KMS1 (LC1D09BD) geram a
  linha segura LS/NS que alimenta TY104 e VY01. Os inversores ficam ligados em L1/N1 e param por **STO** (bornes 17 e P1
  como desenhado). Na emergência os G120 vão indicar STO ativo; o programa precisa tratar isso (e rearme). A lâmpada do
  SS2 acende pelo NF 61-62 de KMS0 (indica "precisa rearmar"); HS0 (XB7EV07BP, branca) = PAINEL ENERGIZADO.
- **Intertravamentos por fio** (relés RIF-1 2 contatos):
  - RA7 (LSH101) e RA8 (LSL105) e RA9 (FSL102): NF em série com marcha e 60 Hz do FY102.
  - RA6 (TSH104): NF em série com a bobina de KM1 (resistor).
  - Atenção: o relé abre a cadeia quando a chave **fecha**. Para LSH101 e TSH104 isso bate com o programa (corta em
    1). Para **LSL105** o programa exige `ED LSL105` = 1 para ligar a bomba (FC5) e corta com `ED LSL105` = 0 (FC6),
    mas por fio, com %I1.1 = 1 a cadeia do FY102 está aberta. Uma das duas lógicas está invertida; depende de quando a
    chave NA fecha (com líquido ou sem). O mesmo vale para FSL102 (contraseco), que não está no programa. Conferir no
    campo.
- **Falhas dos inversores** em contato NF (borne 18) com COM em 24 V: o sentido do sinal depende do p0730 de cada G120;
  o PDF não diz. Hoje `ED FL INV *` não é usado no programa.
- **Seletoras S1–S4** (XB5AD21, 2 posições, contato NA 13-14): manuais de bomba, resistor, VY01 e arrefecimento.
- **IO-Link -A2 (AL1306)**, folha 9: X0.1 LT105 (nível); X0.2 FTIT105 (vazão+temperatura); X0.3 PTT105 (pressão);
  X0.4 conversor IO-Link 2×0..10 V com dois conversores PT100 (U1: R3 "TEMP. RESERVATÓRIO"; U2: R4 "TEMP. TQ2");
  X0.5 torre luminosa 5 segmentos; X0.6 PTT106 (pressão); X0.7 saída digital "HABILITA FY105" → RA5 → DI2 do FY105;
  X0.8 conversor IO-Link 4…20 mA (AO2 → AI0 do FY105, AO1 → FV105). Nada disso existe no programa nem no HW config.
- **VY01** = "SOLENÓIDE DRENO TANQUE SUPERIOR" (dreno do TQ-02).
- **Proteções**: Q0 VCF02 (seccionadora 12 A), Q1 16201 (diferencial 25 A / 30 mA), filtro de linha TM0, fonte
  UNO-PS 24 Vcc (folha 2: /100W; layout folha 10: -U85 /240W — divergência), F0 UK5-HESI 5 A no 4L+ (saídas da CPU),
  QM1/QM2/QM3 como acima. Não há relés de sobrecarga: proteção dos motores pelos inversores.
- O PDF não traz: endereços Profibus, IPs, parametrização dos G120, faixas/unidades dos transmissores, volume dos
  tanques nem o tipo de sinal (corrente/tensão) do TY104.
