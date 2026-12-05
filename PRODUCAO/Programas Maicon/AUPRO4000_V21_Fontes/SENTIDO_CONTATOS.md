# Sentido dos contatos (NA/NF) das entradas digitais — AUPRO4000

Data: 05/12/2026. Leitura feita só por GET (nodes7) no CLP 10.0.100.20, rack 0, slot 1. Nada foi escrito no CLP
nem no projeto TIA. Script de leitura: `ler-entradas.mjs` / `ler-proc.mjs` (scratchpad da sessão).

Fontes: `prog\didatico_depois\sources` (FC6, FC10, FB1, FC11, FC13, DB_IHM), `prog\DB_IHM_offsets.tsv`,
`export\PROJETO_ELETRICO.md`, PDF `208450 ... REV3.pdf` folhas 6 (entradas digitais) e 8 (inversores),
`Comissionamento_G120_BOP2.txt`.

## 1. O que o projeto elétrico mostra (folhas 6 e 8)

- Todas as chaves de campo estão desenhadas como **NA (bornes 13-14)**: LSL101, LSH101, PSH103 (só "Pressostato"),
  TSH104, LSL104, LSL105, FSL102 ("Chave contraseco NA", símbolo de boia).
- **Diretas na CPU**: LSL101 → %I0.4, PSH103 → %I0.6, LSL104 → %I1.0.
- **Por relé** (a chave alimenta a bobina; a CPU lê o contato NA 11-14 do relé): LSH101 → RA7 → %I0.5,
  TSH104 → RA6 → %I0.7, LSL105 → RA8 → %I1.1, FSL102 → RA9 → %I1.5. Logo, **%I = 1 ⇔ chave fechada ⇔ relé
  energizado**.
- **Intertravamento por fio** (folha 8): o NF 21-22 de RA7, RA8 e RA9 está em série com RA0/RA4 (DI0 e DI2 do FY102);
  o NF 21-22 de RA6 está em série com RA1 → bobina de KM1. Ou seja, **relé energizado = carga cortada por fio**. Se
  uma chave estiver fechada no estado normal, a carga fica bloqueada por fio, independentemente do CLP.
- **Falha dos inversores**: relé DO0 da CU240E-2, borne 20 (COM) = 24 V, borne 18 (NC) → %I1.2 (FY102) e %I1.3 (FY105).

## 2. Leitura do CLP (3 leituras iguais, 13:38 UTC)

```
IB0 = 2#1100_0000  -> %I0.6 = 1, %I0.7 = 1, demais 0
IB1 = 2#0011_0010  -> %I1.1 = 1, %I1.4 = 1, %I1.5 = 1, demais 0
QB0 = 0 (nenhuma saída ligada)
FY102 ZSW1 = 16#EB48, NIST 0, STW1 = 16#047E   |   FY105 ZSW1 = 16#EB48, NIST 0, STW1 = 16#047E
DB_IHM (DB20, não otimizado): Alarme byte 90 = 2#1111_1100, byte 91 = 2#1111_1001, Alarmes_W1 = 16#F9FC, W2 = 0
DB_IHM.Param: LSL105_ATIVO_EM_1 = 1, FSL102_ATIVO_EM_1 = 1, FALHA_INV_ATIVA_EM_1 = 0
DB_IHM.Status.FY102/FY105: Falha = 1, Falha_Contato = 1, Comunicacao_OK = 1, Pronto = 0
DB40 MES: Estado = 3, Alarme = 2 (PSH-103)
```

Alarmes_W1 = 16#F9FC: bits 2 LSL105, 3 FSL102, 4 PSH103, 5 TSH104, 6 LSL104, 7 FY102_Falha, 8 FY105_Falha,
11..15 instrumentos PA com status ruim (pendência do PROFIBUS PA: todos os PA e IO-Link estão lendo 0 com status 0,
então **não há medida analógica para conferir o estado físico** — o "0 bar" vem de status ruim, não de medida).

## 3. Tabela por sinal

Estado físico esperado agora: bancada parada, sem bomba, sem aquecedor, sem pressão no TQ-01, temperatura ambiente.
Níveis dos tanques: **não conhecidos** (instrumentos sem leitura) — o usuário precisa olhar.

| Endereço | Tag | Instrumento | Contato (projeto) | Programa interpreta | Lido | Esperado agora | Veredito |
|---|---|---|---|---|---|---|---|
| %I0.0–%I0.3 | ED CM LG * | Seletoras S1–S4 | NA 13-14 | 1 = ligar | 0 | 0 (seletoras desligadas) | Coerente |
| %I0.4 | ED LSL101 | Nível baixo TQ-02 | NA, direto | 1 = (só repassa ao BluePlant / MB) | 0 | depende do nível do TQ-02 | Indeterminado (sem uso em intertravamento) |
| %I0.5 | ED LSH101 | Nível alto TQ-02 | NA, via RA7 | 1 = nível alto | 0 | 0 se TQ-02 não está cheio | Coerente (confirmar que TQ-02 não está cheio) |
| %I0.6 | ED PSH103 | Pressostato TQ-01 (3,8 bar) | "Pressostato" (sem NA/NF), direto | 1 = pressão alta | **1** | 0 (sem pressão) | **Invertido**: o contato está fechado em repouso, é NF (ou ligado no NF de um reversível) |
| %I0.7 | ED TSH104 | Termostato TQ-01 (40–70 °C) | NA, via RA6 | 1 = temperatura alta | **1** | 0 (ambiente < 40 °C) | **Provavelmente invertido** (contato fechado em temperatura normal). Atenção: RA6 energizado também **abre KM1 por fio** |
| %I1.0 | ED LSL104 | Nível baixo TQ-01 | NA, direto | 0 = sem nível (`NOT`) | 0 | depende do nível do TQ-01 | Indeterminado: se o TQ-01 tem água cobrindo a chave, está invertido |
| %I1.1 | ED LSL105 | Nível baixo reservatório | NA, via RA8 | 1 = nível baixo (Param = TRUE) | **1** | 0 se o reservatório tem água | Indeterminado; se o reservatório tem água, **invertido no programa e no fio** (RA8 abre a marcha da B1) |
| %I1.2 | ED FL INV FY102 | Relé DO0 do G120, borne 18 NC | NC, COM 24 V | 0 = falha (Param FALSE) | 0 | 0 **se há falha** | **Coerente**: a falha existe (ZSW1.3 = 1) |
| %I1.3 | ED FL INV FY105 | Relé DO0 do G120, borne 18 NC | NC, COM 24 V | 0 = falha (Param FALSE) | 0 | 0 se há falha | **Coerente**: a falha existe (ZSW1.3 = 1) |
| %I1.4 | ED EMERGENCIA | RS1 33-34 | NA de segurança | 1 = OK | 1 | 1 | Coerente |
| %I1.5 | ED FSL102 | Chave contraseco B1 (boia) | NA, via RA9 | 1 = contraseco (Param = TRUE) | **1** | 0 se há água na sucção da B1 | Indeterminado; se há água, **invertido no programa e no fio** (RA9 abre a marcha da B1) |

## 4. Falha dos inversores (FY102 e FY105)

- `Falha` vem do **PROFIBUS**: FB_Inversor_G120 faz `Falha := ZSW1.%X3` (telegrama 1, %IW96 / %IW100).
- `Falha_Contato` vem da **entrada digital**: FC6 faz `Falha_Contato := NOT "ED FL INV FY10x"` (Param
  FALHA_INV_ATIVA_EM_1 = FALSE). Origem: DO0 da CU240E-2 (relé 18 NC / 19 NO / 20 COM), p0730 de fábrica = r52.3
  (falha ativa), p0748 = 0. O comissionamento (BOP-2 rev6) não altera p0730.
- ZSW1 = 16#EB48 = 2#1110_1011_0100_1000 nos dois inversores:
  bit 0 = 0 (não pronto), bit 2 = 0 (parado), **bit 3 = 1 (falha ativa)**, bit 4 = 0 (OFF2 ativo: DI0 sem 24 V porque
  %Q0.0/%Q0.3 = 0 — normal com o motor parado, p0845 = r722.0), bit 6 = 1 (bloqueio de ligar), bit 7 = 0 (sem
  alarme), bit 9 = 1 (controle pelo CLP: comunicação OK), bits 13–15 = 1 (sem alarme térmico).
- Com falha, o relé DO0 energiza, o NC 18-20 abre e a CPU lê 0. **As duas fontes concordam: a falha é real nos dois
  inversores. Não é sentido invertido, nem parâmetro, nem fiação.** `FALHA_INV_ATIVA_EM_1 = FALSE` está certo.
- Falha simultânea nos dois aponta para causa comum (ex.: F01910/F08501 timeout do PROFIBUS por CPU em STOP ou
  download, subtensão no barramento CC por queda de alimentação, STO/emergência durante comissionamento). Falha do
  G120 fica memorizada até ser reconhecida. Ação: ler o código no BOP-2 e reconhecer (ver testes).

## 5. Correções propostas (5.1 PSH103 aplicada; 5.3 LSL105/FSL102 aplicada no programa na 2ª parte de 2026-12-05, painel pendente: seção 7; 5.2 TSH104 e 5.4 LSL104 sem mudança)

Ponto único de leitura: **FC6 FC_Comandos_Intertravamentos, seção 1 "Leitura das chaves"** (é onde já ficam
emergência, LSL104, LSL105 e FSL102). O FC13 (mapa do simulador) e o FC11 (MES) usam os bits `DB_IHM.Alarme.*`, então
herdam a correção sem outra mudança.

### 5.1 PSH103 — só programa (sinal direto, sem fio de intertravamento) — **APLICADA em 2026-12-05**

> **Aplicada no projeto TIA em 2026-12-05 (10:45), via Openness; ainda NÃO carregada no CLP.**
> Backup antes: `AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1045_antes-psh103-nf.zap21`.
> Plano/log: `prog\plan_psh103.txt`, `prog\run_psh103.log`; fonte: `prog\psh103_fontes\FC6_Comandos_Intertravamentos.scl`.
> FC6: nova temporária `psh103Ativo` (1 = pressão alta ou fio rompido), `#psh103Ativo := NOT "ED PSH103";` na
> seção 1, usada na permissão da bomba e no alarme `PSH103_Pressao_Alta_TQ01`. Comentário da tag `ED PSH103`:
> "Contato NF: 1 = normal, 0 = pressão alta (ou fio rompido)". Nenhum outro bloco lia `%I0.6`: FC11 (MES), FC13
> (MB_Simulador 40063 bit 2) e as palavras de alarme da IHM usam `DB_IHM.Alarme.PSH103_Pressao_Alta_TQ01` e herdam a
> correção. OB30 não foi tocado (CyclicTime = 100 conferido antes e depois). Compilação PLC_1 SW e HW+SW: 0 erros,
> 0 avisos. Fontes exportadas em `prog\didatico_depois`.
> Depois do download (só software do PLC_1), com pressão 0 no TQ-01: DB MES `Alarme` deixa de ser 2 e o bit 4
> (PSH103) sai de `DB_IHM.Alarmes_W1`.
>
> Nota: a variável é `psh103Ativo` (1 = alarme), coerente com `lsl104Ativo`; a `tsh104Ativo` (5.2) não foi criada.

Novas variáveis em VAR_TEMP do FC6: `psh103Ativo : Bool; // 1 = pressão alta no TQ-01` e
`tsh104Ativo : Bool; // 1 = temperatura alta no TQ-01`.

```scl
// PSH103 (%I0.6, direto): contato NF, fechado sem pressão. 1 = normal; 0 = pressão alta (ou fio rompido)
#psh103Ativo := NOT "ED PSH103";
```

e trocar `"ED PSH103"` por `#psh103Ativo` na permissão da bomba (linha `ELSIF "ED PSH103" THEN`) e no alarme
(`"DB_IHM".Alarme.PSH103_Pressao_Alta_TQ01 := #psh103Ativo;`). Segurança positiva: fio rompido vira alarme.
Atualizar o comentário da tag `ED PSH103` para "contato NF: 1 = normal, 0 = pressão alta".

### 5.2 TSH104 — programa **e** fio (o RA6 corta KM1 por fio)

Se o teste confirmar que o termostato fecha em temperatura normal, só inverter no CLP não basta: RA6 continua
energizado e o NF 21-22 de RA6 mantém KM1 aberto. Duas saídas:

- **A (recomendada, segurança positiva)**: manter o contato do termostato como está (fechado = normal) e, no painel,
  trocar no circuito de KM1 o contato de RA6 de 21-22 (NF) para 21-24 (NA): RA6 energizado = temperatura OK = KM1
  liberado; fio rompido corta o aquecedor. No FC6:
  ```scl
  // TSH104 (%I0.7 via RA6): termostato fechado em temperatura normal (RA6 energizado). 1 = normal; 0 = temperatura alta
  #tsh104Ativo := NOT "ED TSH104";
  ```
  e usar `#tsh104Ativo` na permissão do aquecedor e no alarme `TSH104_Temp_Alta_TQ01`.
- **B**: mudar o fio do termostato para o contato NA (se for reversível). Programa fica como está; perde a segurança
  positiva.

### 5.3 LSL105 e FSL102 — parâmetro já existe; fio também

O programa já tem o ponto único (`DB_IHM.Param.LSL105_ATIVO_EM_1` / `FSL102_ATIVO_EM_1`), hoje TRUE, que está
**coerente com o fio** (RA8/RA9 energizado = bomba bloqueada). Se o teste mostrar %I1.1 = 1 / %I1.5 = 1 **com água**:

- Painel: no circuito de RA0/RA4 do FY102 trocar os contatos de RA8 e RA9 de 21-22 (NF) para 21-24 (NA) (relé
  energizado = tem água = bomba liberada; fio rompido bloqueia). Alternativa: inverter a boia (a maioria é reversível)
  e manter tudo como está.
- Programa (se a opção for trocar o contato do relé): valor inicial `Param.LSL105_ATIVO_EM_1 := FALSE;` e
  `Param.FSL102_ATIVO_EM_1 := FALSE;` no DB_IHM, e atualizar os comentários ("contato fecha com água: 1 = normal").
  Enquanto o painel não for mudado, **a B1 continua sem marcha por fio** (DI0 sem 24 V, ZSW1 bit 4 = 0).

### 5.4 LSL104

Se o TQ-01 tiver água acima da chave e %I1.0 continuar 0: trocar no FC6
`#lsl104Ativo := NOT "ED LSL104";` por `#lsl104Ativo := "ED LSL104";` com comentário
"contato fecha sem nível: 1 = TQ-01 sem nível" (ou, melhor, inverter a boia para manter segurança positiva e deixar o
programa como está: 0 = sem nível).

### 5.5 Inversores

Nenhuma mudança de sentido. Opcional (didático): no FC6, comentar que `Falha_Contato` e `ZSW1.3` devem concordar, e
criar um aviso se discordarem por mais de 2 s (indica fio/p0730 errado).

## 6. Testes de bancada a pedir ao usuário

Observar as entradas numa tabela de observação (%IB0, %IB1) ou nos LEDs da CPU e dos relés RA6–RA9.

1. **PSH103 (%I0.6)**: com o TQ-01 aberto para a atmosfera (manômetro em 0), confirmar %I0.6 = 1. Com multímetro,
   ver em que bornes do pressostato estão os fios (C-NF ou C-NA) e se o contato está fechado. Soltar um dos fios em
   X2:5/X2:6: %I0.6 deve ir para 0 (é o que o programa corrigido vai ler como "pressão alta"). Se for possível,
   pressurizar acima de 3,8 bar e ver %I0.6 ir de 1 para 0.
2. **TSH104 (%I0.7)**: anotar a temperatura do TQ-01 (termômetro local) e o ajuste do dial do termostato. Com
   temperatura ambiente, %I0.7 = 1 e LED de RA6 aceso confirmam contato fechado em temperatura normal. Girar o dial
   para abaixo da temperatura ambiente (ou para o mínimo) e ver se %I0.7 muda; voltar o dial ao valor de projeto.
   Conferir também que, hoje, KM1 não fecha nem com %Q0.1 = 1 (RA6 abre a bobina).
3. **LSL104 (%I1.0)**: olhar o nível do TQ-01 em relação à chave. Se há água acima da chave e %I1.0 = 0, está
   invertido. Se der, esvaziar/encher ou mover a boia com a mão e ver %I1.0 mudar.
4. **LSL105 (%I1.1)**: olhar o reservatório. Com água acima da chave, %I1.1 = 1 e LED de RA8 aceso indicam que a
   chave fecha com água (invertido). Levantar/baixar a boia com a mão e ver %I1.1 e o LED de RA8.
5. **FSL102 (%I1.5)**: mesma coisa com a boia do contraseco na sucção da B1 (LED de RA9).
6. **LSH101 (%I0.5) e LSL101 (%I0.4)**: dizer o nível do TQ-02; levantar a boia do LSH101 com a mão: %I0.5 deve ir
   para 1 (e o LED de RA7 acender); mover a do LSL101 e anotar em que posição %I0.4 = 1.
7. **Inversores FY102 e FY105**: no BOP-2 de cada um, anotar o código de falha (tela inicial mostra Fxxxxx; ou
   PARAMS > r0945[0], r0947[0], r0949[0]). Conferir p0730 = 52.3 e p0748 = 0. Reconhecer a falha pelo botão Reset
   da IHM ou pelo BluePlant (DB30.DBX259.2, pulso) ou no BOP-2. Esperado depois: ZSW1.3 = 0 (ZSW1 ≈ 16#EB40 ou
   16#EB60 com OFF2), %I1.2 = 1 e %I1.3 = 1, `Falha_Contato` = 0. Se a falha voltar sozinha, o código diz a causa.
   Teste do fio: com o inversor sem falha, medir 24 V no borne 18 (e 0 V com o fio solto da CPU ⇒ CPU lê falha).

Depois dos testes, aplicar no TIA só as correções confirmadas (backup do .ap21 antes), carregar e repetir a leitura:
com a bancada parada e tanques normais, Alarmes_W1 deve ficar só com os bits 11..15 (PROFIBUS PA, pendência à parte)
e o MES deve sair do Alarme = 2.

## 7. Chaves de nível NA (D7, resposta do usuário em 2026-12-05) — APLICADO no programa; painel pendente

**Resposta do usuário:** todas as chaves de nível deste tipo são **NA**: **sem água ficam abertas (entrada 0), com
água fecham (entrada 1)**. Isso confirma a leitura da seção 2 (%I1.1 = 1 e %I1.5 = 1 com o reservatório e a sucção da
B1 com água) e o projeto elétrico (folha 6, todas NA 13-14).

Aplicado no projeto TIA em 2026-12-05 (2ª parte, junto com a sequência da OP; backup
`AUPRO4000_V21_backup_20261205_1230_antes-sequencia-op.zap21`; compilado com 0 erros; **ainda não carregado**):

| Entrada | Chave | Sentido no programa (agora) | O que mudou |
|---|---|---|---|
| %I0.4 `ED LSL101` | TQ-02, direta | 1 = há água no TQ-02 | Antes sem uso. Agora: fim da etapa devolver (LSL-101 = 0 por 20 s fecha a VY-01, com tempo-limite de 600 s), alarme 8 só na etapa aguardar (volume ≥ 2 L), condição "TQ-02 vazio" para pegar pedido. FC13 (40063 bit 0) passa a `NOT` (1 = TQ-02 sem água) |
| %I0.5 `ED LSH101` | TQ-02 nível alto, via RA7 | 1 = água no nível alto (alarme 7, corta a B1) | Nada (já estava certo) |
| %I1.0 `ED LSL104` | TQ-01, direta | 1 = há água; 0 = sem nível (`NOT`) | Nada no sentido; o alarme 4 do MES só sai nas etapas 20–50 (TQ-01 precisa de água) |
| %I1.1 `ED LSL105` | reservatório, via RA8 | 1 = há água; 0 = sem água (alarme 6) | `DB_IHM.Param.LSL105_ATIVO_EM_1` := **FALSE** (era TRUE) |
| %I1.5 `ED FSL102` | contraseco da B1 (boia), via RA9 | 1 = há água na sucção; 0 = sem água (alarme 5) | `DB_IHM.Param.FSL102_ATIVO_EM_1` := **FALSE** (era TRUE) |
| %I0.7 `ED TSH104` | termostato, via RA6 | 1 = temperatura alta (sem mudança) | **Não é chave de nível: continua pendente do teste de campo (5.2, 6.2)** |

O DB_IHM muda de estrutura (bits novos em `Cmd`), então o download reinicializa o DB e os valores FALSE valem no
CLP. Depois do download, conferir na tabela de observação `DB_IHM.Param.LSL105_ATIVO_EM_1 = 0` e `FSL102_ATIVO_EM_1 = 0`.

### Mudança de painel que continua necessária (o usuário faz)

Folha 8: o contato **NF 21-22** de **RA8** (LSL105) e de **RA9** (FSL102) está em série com RA0/RA4 (DI0 e DI2 do
FY102). Com chaves NA, o relé **energiza com água**, o NF abre e **a B1 fica sem marcha por fio justamente quando há
água** (ZSW1 bit 4 = 0, OFF2). O programa agora está certo, mas a bomba só vai partir depois de:

1. **RA8**: no circuito de marcha do FY102, passar o fio do contato **21-22 (NF) para 21-24 (NA)**. RA8 energizado
   (reservatório com água) = marcha liberada; sem água ou fio rompido = bloqueada (segurança positiva).
2. **RA9**: a mesma troca, **21-22 → 21-24**.
3. **RA7** (LSH101, nível alto do TQ-02): **não trocar**. A chave fecha com água no nível alto, RA7 energiza e o NF
   21-22 corta a B1: é o comportamento certo (corta com o TQ-02 cheio). Só conferir no campo que RA7 fica apagado com
   o TQ-02 abaixo do LSH101.
4. Teste depois da troca: com água no reservatório e na sucção, LEDs de RA8 e RA9 acesos, %I1.1 = 1, %I1.5 = 1,
   alarmes 5 e 6 apagados e a DI0 do FY102 recebendo 24 V quando o CLP liga %Q0.0. Levantar/baixar a boia: a
   entrada vai a 0, o alarme aparece e a B1 para (pelo CLP e pelo fio).

## 8. Revisão de 2026-12-05 (programa): o que muda para os contatos

- **Motor comandado sem girar** (FC6 §1.2): com %Q0.0 ligado, o FY102 comunicando e sem falha, ZSW1.2 = 0 por 3 s
  vira a falha `FY102_Sem_Girar` (W2.6, código MES 10), travada até o Reset_Falhas. Enquanto o RA8/RA9 cortar a B1
  pelo NF 21-22 com água (seção 7), **a B1 não gira e esta falha aparece** — é o sintoma esperado até a troca para 21-24.
- **PSH103** (NF) agora bloqueia também o aquecedor (pressão alta no TQ-01).
- **LSH101** bloqueia também a FV-102 em manual (ela enche o TQ-02 por pressão).
- **Canais únicos, sem supervisão de fio (M7, registrado, não resolvido):** LSH101 (NA) com fio rompido parece "TQ-02
  sem nível alto" e TSH104 com fio rompido depende do sentido confirmado na seção 5.2. Não são funções de segurança;
  a proteção é a fiação (RA6/RA7) e o operador.
