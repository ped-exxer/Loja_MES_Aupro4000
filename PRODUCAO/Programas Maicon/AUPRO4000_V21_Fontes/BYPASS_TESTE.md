# BYPASS TEMPORÁRIO – intertravamentos de processo da bomba FY102

> **REMOVIDO em 05/12/2026 09:21.** O texto abaixo fica só como histórico.

## Remoção (05/12/2026)

| | |
|---|---|
| Data | 05/12/2026 09:21 |
| Backup antes da remoção | `D:\PRODUTOS\AUPRO4000\Programas Maicon\AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_0921_antes-remover-bypass.zap21` |
| Compilação | PLC_1 SW: 0 erros, 0 avisos. PLC_1 HW+SW: 0 erros, 0 avisos. Projeto salvo. HMI_1 não foi alterada. |
| Download | **Ainda não feito.** Fazer o download do PLC_1 e testar de novo a partida dos motores com os intertravamentos normais. |

O que foi feito (opção A de "Como remover de vez"):

1. FC6 `FC CMD PROC`, região 2: o bloco `BYPASS_TESTE inicio ... fim` foi apagado e voltou a linha original
   `#permBomba := #emergOK AND NOT "ED LSH101" AND NOT #lsl105Ativo AND NOT #fsl102Ativo AND NOT "ED PSH103";`
   (fonte `prog\FC6_CMD_PROC.scl`).
2. DB90 `DB_BYPASS_TESTE` excluído do PLC_1, junto com a fonte externa `DB_BYPASS_TESTE.db`. O arquivo
   `prog\DB_BYPASS_TESTE.db` foi movido para `prog\bypass_remocao\DB_BYPASS_TESTE.db.removido`.
3. Procura por `BYPASS` em todos os blocos, tabelas de tags, tabela de observação e IHM (telas e tags da HMI_1): nenhuma
   referência restante. Não havia linha do bypass na tabela de observação nem na IHM.
4. Exportações antes e depois: `prog\bypass_remocao\antes` e `prog\bypass_remocao\depois`.

A ponte borne 69 → borne 28 nos dois G120 continua (não fazia parte do bypass).

---

> **(Histórico) TEMPORÁRIO – teste de inversores, remover após comissionamento.**

| | |
|---|---|
| Data | 04/12/2026 15:34 |
| Motivo | Testar os inversores G120 (FY102 / bomba B1) com níveis e pressostatos fora do normal |
| Projeto | `D:\PRODUTOS\AUPRO4000\Programas Maicon\AUPRO4000_V21\AUPRO4000_V21.ap21` (PLC_1) |
| Backup antes da mudança | `D:\PRODUTOS\AUPRO4000\Programas Maicon\AUPRO4000_V21_Backups\AUPRO4000_V21_20261204_1534_antes-bypass-teste.zap21` |
| Compilação | PLC_1 SW: 0 erros, 0 avisos. PLC_1 HW+SW: 0 erros, 0 avisos. Projeto salvo. Download ainda não feito. |

## Situação em 2026-12-04 16:47

- Inversores testados com sucesso: FY102 (bomba B1) e FY105 (ventilador M1) partiram e chegaram a 100 % pela rede.
- **O bypass continua ativo** (`Bypass_Intertrav_Processo` = TRUE) e deve ser removido depois dos testes (ver
  "Como remover de vez").
- **A ponte borne 69 → borne 28 (DI COM → GND) nos dois G120 NÃO é provisória.** Ela é a correção definitiva da
  fiação (sem ela a DI0 não dá a permissão OFF2) e **não deve ser desfeita junto com o bypass**.

## Lembrete de segurança

- **Com o bypass ligado, a bomba B1 (FY102) pode rodar a seco** (LSL105 nível baixo no TQ-00, FSL102 contraseco)
  **ou com pressão alta** (PSH103 no TQ-01) **e transbordar o TQ-02** (LSH101). Fique junto da bancada durante o teste,
  com a mão na emergência.
- Continuam valendo: emergência (%I1.4, relé RS1) e falha do inversor (ZSW1.3 no FB_G120_TLG1).
- Os alarmes não mudaram: LSH101, LSL105, FSL102 e PSH103 continuam aparecendo na IHM e na torre.
- **Fiação:** pelo comentário do FC5, LSH101, LSL105 e FSL102 também abrem a marcha do FY102 por fio (relés RA7, RA8, RA9
  no circuito do DI0). O bypass é só de software: se esses relés estiverem atuados, o FY102 continua sem marcha pelo DI0.
  O PSH103 não tem esse corte por fio.

## O que mudou

### 1. Bloco novo: DB90 `DB_BYPASS_TESTE` (DB global, otimizado)

Fonte: `prog\DB_BYPASS_TESTE.db`.

```
VAR RETAIN
   Bypass_Intertrav_Processo : Bool := TRUE;   // TEMPORÁRIO – teste de inversores, remover após comissionamento
END_VAR
```

Retentivo: um FALSE escrito pela tabela de observação continua depois de desligar o CLP. Um download que reinicialize o
DB volta ao valor inicial TRUE.

### 2. FC6 `FC CMD PROC`, região "2. Permissões" (linha 49 da fonte `prog\FC6_CMD_PROC.scl`)

Antes (1 linha):

```
	     #permBomba := #emergOK AND NOT "ED LSH101" AND NOT #lsl105Ativo AND NOT #fsl102Ativo AND NOT "ED PSH103";
```

Depois (linhas 49 a 57):

```
	     // BYPASS_TESTE inicio (TEMPORÁRIO – teste de inversores, remover após comissionamento; ver BYPASS_TESTE.md)
	     // Original: #permBomba := #emergOK AND NOT "ED LSH101" AND NOT #lsl105Ativo AND NOT #fsl102Ativo AND NOT "ED PSH103";
	     // Com o bypass, a permissão da bomba depende só da emergência (%I1.4). Alarmes, Rearme_S1 e cortes seguem #permBomba.
	     IF "DB_BYPASS_TESTE".Bypass_Intertrav_Processo THEN
	         #permBomba := #emergOK;
	     ELSE
	         #permBomba := #emergOK AND NOT "ED LSH101" AND NOT #lsl105Ativo AND NOT #fsl102Ativo AND NOT "ED PSH103";
	     END_IF;
	     // BYPASS_TESTE fim
```

Esta é a única linha alterada. Todos os outros pontos que bloqueavam a bomba por nível, pressão ou vazão dependem de
`#permBomba` e por isso ficam cobertos pelo mesmo bypass, sem outra alteração:

- FC6 região 3: `IF NOT #permBomba` zerava `DB_IHM.Cmd.Liga_Bomba_FY102` e os comandos `PID_Nivel`, `PID_Pressao`,
  `PID_Vazao`, `PID_Valvula`.
- FC6 região 4: `IF NOT #permBomba` ligava `DB_IHM.Status.Rearme_S1_Bomba`.
- FC6 região 6: `Sup_Hab_Bomba1` e `Hab_PID_Nivel/Pressao/Vazao/Valvula` têm `AND #permBomba`.
- FC6 região 7: `DB_IHM.Status.Permissao_Bomba := #permBomba` (com o bypass, a IHM mostra a permissão como 1).

Conferido sem alteração:

- FC5 `FC ACIONAMENTOS`: `SD FY102` e `SD FY105` dependem só dos comandos efetivos e de `ED EMERGENCIA`.
- FC10 `FC INVERSORES` e FB1 `FB_G120_TLG1`: só emergência e falha do inversor (ZSW1.3), que não têm bypass.
- FC1: velocidade do FY102/FY105 sem intertravamento de processo.
- FY105 (arrefecimento): só emergência, sem intertravamento de nível, pressão, temperatura ou vazão.
- As malhas PID da bomba continuam exigindo o instrumento delas em status bom (`Inst_OK_*`). Isso não é intertravamento de
  processo e não entrou no bypass. O comando manual da bomba (IHM ou S1) não depende disso.
- DB20 `DB_IHM`: sem alteração (layout e offsets da IHM preservados).

## Como desligar o bypass (sem tirar do programa)

1. Abrir a tabela de observação (ou criar uma linha) com `"DB_BYPASS_TESTE".Bypass_Intertrav_Processo`.
2. Online com o CLP, escrever **FALSE** ("Modify now").
3. Os intertravamentos de LSH101, LSL105, FSL102 e PSH103 voltam a valer na hora.

O primeiro download depois desta alteração (PLC_1, só software) é necessário para o bypass existir no CLP. Para deixar
desligado mesmo após um novo download do DB, mude o valor inicial do DB90 para FALSE antes do download.

## Como remover de vez

Opção A, editar o programa:

1. No FC6 (`prog\FC6_CMD_PROC.scl`), apagar tudo entre `// BYPASS_TESTE inicio` e `// BYPASS_TESTE fim` (inclusive) e
   deixar só a expressão original:
   `#permBomba := #emergOK AND NOT "ED LSH101" AND NOT #lsl105Ativo AND NOT #fsl102Ativo AND NOT "ED PSH103";`
2. Apagar o DB90 `DB_BYPASS_TESTE` do PLC_1 e a fonte externa `DB_BYPASS_TESTE.db` (e o arquivo `prog\DB_BYPASS_TESTE.db`).
3. Apagar da tabela de observação a linha do bypass, se tiver sido criada.
4. Compilar o PLC_1 (0 erros), salvar e fazer o download.
5. Procurar `BYPASS_TESTE` no projeto para garantir que não sobrou nada.

Opção B, restaurar o backup: `AUPRO4000_V21_20261204_1534_antes-bypass-teste.zap21`, **só se nada mais tiver mudado no
projeto depois de 04/12/2026 15:34**. Depois, voltar `prog\FC6_CMD_PROC.scl` à versão sem o bypass e apagar
`prog\DB_BYPASS_TESTE.db`.
