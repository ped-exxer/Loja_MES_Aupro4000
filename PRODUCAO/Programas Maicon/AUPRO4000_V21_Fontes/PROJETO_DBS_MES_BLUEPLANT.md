# Projeto: DB `MES` e DB do BluePlant no PLC_1 (AUPRO4000)

**Situação (2026-12-05): IMPLEMENTADA no PLC_1 (projeto TIA, sem download)**, em duas partes (mais as "Correções da revisão — 2026-12-05", abaixo da 2ª parte): DBs/BluePlant/MES
(veja "Implementado em 2026-12-05" logo abaixo) e, à tarde, a sequência da OP (FB3, DB31, DB32 `DB_OP`) com o
aperto de mão do MES (veja "Implementado em 2026-12-05, 2ª parte: sequência da OP"). As dúvidas da seção 7 foram
respondidas (respostas anotadas lá). Base: fontes atuais em
`prog\didatico_depois\sources` (OB1, OB30, FB1, FB2, FC1–FC8, FC10, DB_IHM), `export\ANALISE.md`,
`export\PROJETO_ELETRICO.md`, `prog\hmi\telas\IHM_TELAS.md` e, no repositório Loja/MES, `ROTEIRO.md` (seção 6),
`docs\programa-clp.md`, `docs\clp\MES.db`, `packages\contrato-clp`, `packages\dominio` e o driver simulado
(`apps\gateway\src\simulado.ts`), que é a referência executável da sequência.

Regras que valem para tudo abaixo:

- **O MES não comanda a bancada.** Ele deixa um pedido disponível; **quando** pegá-lo é decisão do CLP (seção 3.1).
- O layout do DB `MES` fica **só** em `packages\contrato-clp` (fonte para o TIA: `docs\clp\MES.db`, gerada por
  `npm run db-mes`). Este documento cita os campos **pelo nome**, sem deslocamentos. Mudança de layout: no contrato.
- Os **mesmos intertravamentos** valem para IHM, seletoras, BluePlant e sequência automática: todos passam pelo FC6.
- Estilo do programa mantido: SCL comentado em português, seções numeradas `// ===== n. ... =====`, um bloco por
  assunto, membros novos de DB sempre no fim.

### Implementado em 2026-12-05 (TIA Openness, compilado com 0 erros e 0 avisos, sem download)

Backups: `AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1015_antes-blueplant.zap21` e
`..._20261205_1020_antes-mes-simulador.zap21`. Fontes: `prog\didatico_depois\sources`. Endereços do BluePlant:
`DB_BluePlant_enderecos.tsv` (nesta pasta).

| Objeto | Situação |
|---|---|
| DB30 `DB_BluePlant` | **Feito.** Não otimizado, layout exato da seção 4 (0–255 leitura, 256–319 escrita), assinatura 16#4250, `Versao` 1. Acrescentada a área `Interno` (bytes 320–363, memória do FC12: borda do clock, watchdog, últimos setpoints); o BluePlant não usa |
| FC12 `FC_Comunicacao_BluePlant` | **Feito**, primeira rede do OB1 (antes do FC6). Itens da OP ficam em 0 ("preenchido quando a sequência da OP for implementada"); `Alarme_MES` e `OP_Estado` copiam `"MES".Alarme` e `"MES".Estado` |
| `DB_IHM.Cmd.Somente_Local` | **Feito** (em vez de `DB_OP.Cmd.Somente_Local`, que ainda não existe): bit 1.3, que era sobra da struct `Cmd`; **nenhum endereço do DB_IHM mudou**. A IHM ainda não tem o botão (tarefa da tela `07_Producao`) |
| FC6 seção 10 "Setpoints das malhas" | **Feito** (D18): `SP_Nivel/Pressao/Vazao/Temp` (%MD50–62) := `DB_IHM.SP.*`. Com a sequência, entra `DB_OP.Req.SP_*` com OP em curso |
| DB40 `MES` | **Feito**: importado de `docs\clp\MES.db` sem editar (não otimizado; assinatura 16#4D45 / 4000.75 nos bytes 96–101) |
| FC11 `FC_Comunicacao_MES` | **Parcial**, última rede do OB1: `VidaClp` (+1 a cada 100 ms), `Estado` (0 ocioso / 3 em falha), `Alarme` (tabela 2.3, menor código; LSL-104 só com OP, LSL-101 e PTT-106 sem alarme), `TemperaturaTq02` = canal 2 e `TemperaturaReservatorio` = canal 1. **Não pega pedidos** (EcoSeq, Resultado, Etapa, OpExecucao, OpConcluida e fim de OP não são escritos) |
| DB41 `MB_Simulador` + FC13 `FC_Mapa_Simulador` | **Feito** (D15): layout do mapa Modbus 40001–40066 do Simmaq 3DX (40001 = DBW0, assinatura 16#5358 / 4000.25 no byte 126), preenchido a cada ciclo pelo FC13 (rede antes do FC11). Planta virtual (40041–40062) não usada, fica 0 |
| Tags novos | `MES_Clock_10Hz_Anterior` %M30.0 (FC11) e `Simulador_Clock_1Hz_Anterior` %M30.1 (FC13) |
| PUT/GET na CPU | **Manual** (o Openness do V21 não expõe esse atributo): seção 6, item 1 |
| FB3, DB31, DB32 `DB_OP`, FC11 pega de pedido, FC6 seções 3/6/9 novas, FC5 | Feitos na 2ª parte (abaixo); FC5 não precisou mudar |

### Implementado em 2026-12-05, 2ª parte: sequência da OP (TIA Openness; PLC_1 SW, HW+SW e HMI_1 com 0 erros e 0 avisos; sem download)

Backup antes: `AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1230_antes-sequencia-op.zap21`. Fontes editadas:
`prog\op_fontes` (plano `prog\plan_op.txt`, log `prog\run_op.log`; teste com rollback `plan_op_teste.txt`). Fontes
exportadas depois da compilação: `prog\didatico_depois`. Modelo de mesa usado no teste: veja "Teste" abaixo.

| Objeto | O que mudou |
|---|---|
| DB32 `DB_OP` (novo, otimizado, não retentivo) | `Cmd.Confirma_Devolver`, `Pedido` (cópia do pedido aceito + `Novo`), `Req` (pedidos da sequência + setpoints), `Status` (passo, etapa, motivo, rodadas, tempos, produção habilitada, pronta para pedido, MES_OK, pedido disponível), `Alarme` (4 bits), `Fim` (bloco da OP terminada), `Param` (bandas, tempos, limites, faixas do contrato, fator de vazão = 1,0), `Interno` (vigia do VidaMes) |
| FB3 `FB_Sequencia_OP` + DB31 `DB_Sequencia_OP` (novos) | Máquina de estados (seção 3.2, como ficou na tabela abaixo). OP em curso, tempos por etapa e volume/temperatura em variáveis **Retain** (D13) |
| OB1 | Rede nova "Sequência da OP (FB3 / DB31)" logo depois do FC12 e antes do FC6 (XML; OB30 não foi tocado, CyclicTime = 100 conferido) |
| FC11 `FC_Comunicacao_MES` | Completo: vida do MES (5 s), alarme 1–14 (4 e 8 só nas etapas em que são falha), pedido disponível, **pega o pedido** (cópia de `SeqPedido` primeiro, confere de novo, faixas com `NOT (x >= min AND x <= max)`, `Resultado`, eco da cópia no mesmo ciclo; `NumeroOp = 0` não é pego), bloco de fim com `OpConcluida` por último, `Estado`/`Etapa`/`OpExecucao`, TE-105a/b ao vivo |
| FC6 | Modo automático (zera os comandos manuais, seletoras pedem rearme), pedidos `DB_OP.Req` somados aos da IHM (`PID_Pressao`, `PID_Temp`, `PID_Valvula`, `Arrefecimento`, `Dreno`) sempre com a permissão, `Alarmes_W2` bits 2–5, seção 10 com `DB_OP.Req.SP_*` durante a OP |
| FC12 | Pulsos de produção (262.0–262.5) entram em `DB_IHM.Cmd` / `DB_OP.Cmd`; comando manual em automático é recusado (`Retorno_Cmd_Recusado_Auto`); área de leitura da OP (bytes 14.x, 136–185) preenchida; faixa do SP de vazão 1–6 L/min (D4); TE-105a/b |
| DB30 `DB_BluePlant` | Só comentários (layout e `Versao` = 1 iguais; declarações conferidas linha a linha). `DB_BluePlant_enderecos.tsv` atualizado (descrições e unidade L/min) |
| DB20 `DB_IHM` | `Cmd.Modo_Automatico` (1.4, mantido), `Cmd.Iniciar_Retomar` (1.5), `Cmd.Parar_Apos_Batelada` (1.6), `Cmd.Abortar_OP` (1.7): sobra da struct `Cmd`, **nenhum endereço mudou** (TOTAL 216 bytes, `prog\DB_IHM_offsets.tsv` regenerado). `IOLink.TT105a_Temp_C` → `TE105b_Temp_C` (206, canal 1, reservatório) e `TT105b_Temp_C` → `TE105a_Temp_C` (210, canal 2, TQ-02) (D3). `Param.LSL105_ATIVO_EM_1` e `FSL102_ATIVO_EM_1` = FALSE (D7). `SP.Vazao` inicial 3,0 L/min (D4) |
| FC8, FC13 | FC8: nomes TE-105a/b (D3). FC13: vazão L/min × 0,06 = m³/h (D4); bit 0 de `Entradas` = LSL-101 **sem** água (1 = condição ativa) |
| Tags | `IOL_TT105A_CH1` → `IOL_TE105B_CH1` (%IW260), `IOL_TT105B_CH2` → `IOL_TE105A_CH2` (%IW262); comentários de `ED LSL101/LSH101/LSL104/LSL105/FSL102` (chaves NA) |
| HMI_1 | Só o D3: tags `IOL_TT105a/b_Temp_C` → `IOL_TE105b/a_Temp_C` (ligadas aos membros novos) e textos das telas 01 e 04 ("TE-105b reserv.", "TE-105a TQ-02"); HMI compilada com 0 erros. `hmi\telas\gen_telas.py` atualizado. **Botões de produção ainda não existem** (lista no fim desta seção) |

**Máquina de estados (como ficou).** "Estável" = condição mantida por `Param.Tempo_Estavel_s` (5 s). Tempo-limite
estourado → PAUSA motivo 4 (alarme 14).

| Passo | Etapa | Liga (`DB_OP.Req`) | Sai quando | Para (PAUSA) se | Limite |
|---|---|---|---|---|---|
| 0 OCIOSO | 0 | nada | FC11 entregou pedido aceito → zera tempos, rodadas = ⌈SpVolume/10⌉ → 10 | — | — |
| 10 PRESSURIZAR | 1 | PID_Pressao (SP = SpPressao) | PV_Pressao ≥ Sp − 0,1 bar, estável → 20 | B1 sem permissão ou FY102 em falha; PIT-103 ruim | 300 s |
| 20 DECIDIR | (mantém) | PID_Pressao | um ciclo: PV_Temp < Sp − 0,5 → 30; > Sp + 0,5 → 40; senão → 50 | como 30 | — |
| 30 AQUECER | 2 | PID_Pressao + PID_Temp | PV_Temp ≥ Sp − 0,5, estável → 50 | B1, aquecedor (TSH104, LSL104); PIT/TIT ruins | 3600 s |
| 40 RESFRIAR | 6 | PID_Pressao (B1 repõe, D16) + Arrefecimento (M1 + FV105) | PV_Temp ≤ Sp + 0,5, estável → 50 | B1, LSL104, FY105; PIT/TIT ruins | 3600 s |
| 50 TRANSFERIR | 3 | PID_Pressao (B1 repõe, D2) + PID_Temp + PID_Valvula (SP = SpVazao × 1,0, L/min) | PV_Temp < Sp − 2 → 30 (mesma rodada); NIVEL_LITROS ≥ alvo da rodada → rodada+1 e 20, ou (última) guarda volume e TE-105a → 60 | B1, aquecedor; PIT/TIT/FIT/LIT ruins | 2 × (L da rodada / L/min) + 120 s |
| 60 AGUARDAR | 4 | nada | 10 s (ou `Confirma_Devolver` com `Param.Devolver_Com_Confirmacao`) → 70. Alarme 8 se o LSL-101 secar (volume ≥ 2 L) | só emergência/manual | — |
| 70 DEVOLVER | 5 | Dreno (VY01) | LSL-101 = 0 (sem água) por 20 s → 80 | só emergência/manual | 600 s |
| 80 FIM | 0 | nada | `DB_OP.Fim` (ResultadoOp 1) → FC11 publica com `OpConcluida` por último → 0 | — | — |
| 90 PAUSA | (mantém) | nada | causa sumiu **e** `Iniciar_Retomar` → 30/40/50 voltam por 20; 10/60/70 voltam ao mesmo passo (tempo do passo recomeça) | — | — |
| 95 ABORTAR | 0 | nada | `Fim` com ResultadoOp 2 (volume/TE-105a do fim da transferência, se já houve; senão do momento) → 0 | — | — |

Causas de pausa, em prioridade: emergência (motivo 2), modo manual (5), intertravamento do passo (1), instrumento PA
do passo ruim (3), tempo-limite (4). `Abortar_OP` vale em qualquer passo com OP. Produção habilitada (D1 opção C):
`Iniciar_Retomar` fora da pausa liga; na pausa ele **só retoma** (não religa a produção). `Parar_Apos_Batelada`,
`Abortar_OP`, emergência e modo manual desligam. A bancada pega o próximo pedido com: automático, produção
habilitada, passo 0, os 4 instrumentos PA bons, TQ-02 vazio (LSL-101 = 0), nenhuma seletora esperando rearme, sem
conflito de malhas (FB3) **e** `Alarme` = 0, vida do MES, pedido disponível (FC11).

**Códigos de alarme novos propostos (D8; o contrato `codigos.ts` NÃO foi mudado — o MES mostra o número):**
12 `instrumentoRuim` (instrumento PA das malhas da OP com status ruim; com OP: o da etapa; ociosa com a produção
habilitada: qualquer um dos 4), 13 `conflitoMalhasB1` (mais de uma malha pedida para a B1), 14 `tempoLimiteEtapa`
(etapa passou do tempo-limite; fica até retomar). Na IHM/BluePlant: `Alarmes_W2` bit 2 tempo-limite, 3 OP em pausa,
4 instrumento ruim, 5 TQ-02 sem produto ao aguardar.

**Teste:** não há PLCSIM instalado (só TIA V21 e V17, sem S7-PLCSIM). Foi feito um modelo de mesa em Python que
transcreve o FB3, o FC11 e a parte do FC6 que importa, linha a linha, com uma planta simples, e 13 casos, todos OK:
OP completa (etapas 1→2→3→4→5, `OpConcluida` por último, Estado/Etapa/OpExecucao a 0 depois), recusas (vazão fora
→ 4; dois campos → 1; NaN → 5; `NumeroOp` = 0 não é pego), PSH-103 no aquecer (pausa, Estado 3 → 2, não retoma
sozinho, retoma por 20), emergência na transferência (pausa, produção desliga, próxima OP só com novo Iniciar),
abortar (ResultadoOp 2 com o volume do momento), modo manual (pausa motivo 5), parar após a batelada, queda do MES
(a OP termina e publica; pedido novo só com a vida de volta), 15 L em 2 rodadas, tempo-limite no devolver (alarme
14), queda de energia (1º ciclo publica abortada), instrumento ruim (alarme 12) e LSL-104 só nas etapas em que é
falha. Scripts: `prog\op_fontes\teste_mesa\` (`sim_op.py`, `casos.py`).

**Pendências de campo e do usuário:** painel RA8/RA9 21-22 → 21-24 (`SENTIDO_CONTATOS.md` seção 7); VPT10 de vazão
configurado em L/min; conferir limites/escala de PV do `PID_Valvula` e `PID_VAZÃO` (eram para L/h); altura do
LSL-101 contra o volume mínimo de 2 L (`DB_OP.Param.LSL101_Volume_Min_L`); TSH-104 (ainda lido como temperatura
alta: bloqueia o aquecer e publica alarme 3); FY102/FY105 em falha e PROFIBUS PA com status ruim (bloqueiam a
produção: alarmes 10/11/12); FV105 sem escala (`DB_IHM.Param.FV105_Raw_0/100` = 0: o resfriar não abre a válvula);
calibração do nível (D5); PUT/GET (seção 6, item 1). IHM: faltam os botões Automático/Manual (`DB_IHM.Cmd.Modo_Automatico`),
Iniciar/Retomar, Parar após a batelada, Abortar OP (bits 1.5–1.7, pulso: SetBit, o CLP zera), a tela de produção
(`DB_OP.Status`: passo, etapa, motivo, rodada, tempos, OP, pedido disponível, MES OK) e os textos dos alarmes
discretos de `Alarmes_W2` bits 2–5 (o Openness não cria alarmes da IHM). Download: PLC_1 (software; DB_IHM, DB30,
DB31, DB32 são reinicializados) e HMI_1.

### Correções da revisão — 2026-12-05 (TIA Openness; PLC_1 SW, HW+SW e HMI_1 com 0 erros e 0 avisos; sem download)

Duas revisões independentes da sequência da OP; correções aprovadas pelo usuário. Backup antes:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1315_antes-correcoes-revisao.zap21`. Fontes editadas:
`prog\revisao_fontes` (plano `prog\plan_rev.txt`, log `prog\run_rev.log`; teste com rollback `plan_rev_teste.txt`;
export antes `prog\revisao_antes`, depois `prog\revisao_depois` = `prog\didatico_depois`). OB30 gerado por
`prog\revisao_fontes\gen_ob30.py` a partir do export; CyclicTime = 100 ms e PhaseOffset = 0 conferidos depois da
importação (o XML tinha zerado o CyclicTime e o plano o restaurou).

| Item | Correção | Onde |
|---|---|---|
| C1 | FV-102 em manual nunca com LSH-101: `Sup_Hab_Valvula := Cmd.Valvula_FV102_Man AND emergOK AND NOT LSH101`; o corte da bomba zera também `Cmd.Valvula_FV102_Man`; `Hab_PID_Valvula` com `NOT LSH101` explícito | FC6 §3, §6 |
| C2 | `permAquec` também com PSH-103 e com o limite por software (`Inst_OK_Temp AND PV_Temp > Param.Temp_Max_Aquecedor_C` = 68 °C, alarme W2.9). Aquecedor em MANUAL: desliga (comando zerado, S2 pede rearme, aviso W2.8) depois de `Tempo_Max_Aquec_Manual_s` = 600 s com o TIT-104 ruim ou `Tempo_Max_Aquec_Manual_OK_s` = 1800 s com ele bom | FC6 §1, §2, §6.1 |
| I1 (rev. 1) | No 1º ciclo (`FirstScan`, byte de sistema %MB1 já habilitado) a seletora ligada arma `Rearme_Sx` | FC6 §4 |
| I5 | Inversor em falha (telegrama, contato, sem comunicação ou sem girar) zera `Liga_*`/malhas daquele equipamento e arma o rearme de S1/S4: depois do reset ele não religa sozinho | FC6 §1.3, §3, §4 |
| I7 | `DB30.Interno.Origem_BP` (bytes 364–365) guarda o que o BluePlant ligou; sem vida do BluePlant (5 s) esses comandos (aquecedor, malhas, bomba, arrefecimento, dreno, FV102) são desligados; o que a IHM ligou continua | FC12 §3.1, §3.2, §4.1 |
| I2 (malhas) | OB30: os 5 PIDs são chamados SEMPRE (EN direto da barra); `Reset := Reset_PID_*` (%M112.0–.4 = NOT `Hab_PID_*`, FC6 §6.2). As 3 malhas da bomba têm saídas próprias (`POT_BOMBA_NIVEL/_PRESSAO/_VAZAO`, %MD100/104/108); o FC1 copia a da malha ativa para `POT_BOMBA` (0 sem malha) e zera `POT_AQUECEDOR`; o FC5 zera `MV_Valvula` sem a malha. `Mode`/`ModeActivate` ficaram abertos (veja "Para conferir") | OB30, FC1 §0, FC5 §5 |
| Motor sem girar | Marcha ligada, inversor comunicando e sem falha, ZSW1.2 = 0 por 3 s → `DB_IHM.Alarme.FY102_Sem_Girar`/`FY105_Sem_Girar` (92.2/92.3, W2.6/W2.7, DB30 10.6/11.6), travada até `Reset_Falhas`; entra na falha da B1/M1 (FB3 pausa motivo 1; código MES 10/11) e zera o comando em manual | FC6 §1.2, FB3 §4, FC11 §3 |
| I2 (rev. 2) | Depois de publicar o fim de uma OP, `Pronto_Para_Pedido` só volta quando o `VidaMes` mudar `Param.Vidas_MES_Apos_Fim` = 2 vezes (`Status.Aguarda_Leitura_Fim`) | FC11 §2, §5; FB3 §10 |
| I4 (rev. 2) | Só pega o pedido se `SeqPedido`, `NumeroOp` e os 4 setpoints forem iguais em dois ciclos seguidos (cópia em `DB_OP.Interno.Ped_*`; NaN igual a NaN, para o pedido com NaN ser recusado com 5) | FC11 §4.1, §4.2, §6 |
| I3 (rev. 2) | DB40 `MES` **retentivo** (o DB inteiro, `Remanence = Retain` nos 29 membros): reimportado de `docs\clp\MES.db` do repositório (sem `NON_RETAIN`; comentários de Alarme 12–14); tipos e ordem dos membros iguais (102 bytes) | DB40 |
| M1 (rev. 2) | `Iniciar_Retomar` no passo 90 retoma a OP **e** religa `Producao_Habilitada` (se a causa sumiu) | FB3 §6 passo 90 |
| M2 (rev. 2) | Passo 20 (DECIDIR) confere só a B1; o aquecedor só no passo 30. Com TSH-104/água quente a OP vai para RESFRIAR | FB3 §4 |
| I4 (rev. 1) | Plausibilidade do AQUECER: potência > `Pot_Plaus_Aquec_Pct` (50 %) por `Tempo_Plaus_Aquec_s` (300 s) sem subir `DeltaT_Min_C` (1 °C) → pausa motivo 3, alarme 12, W2.10; `Iniciar_Retomar` reconhece. Tempo-limite do aquecer = `Limite_Aquecer_Por_C_s` (120 s/°C) × ΔT + `Limite_Aquecer_Extra_s` (300 s), no máximo `Limite_Aquecer_s` (3600 s) | FB3 §4.1, passo 30 |
| M2 (rev. 1) | Tempo máximo da OP rodando (sem pausas) `Tempo_Max_OP_s` = 7200 s → pausa motivo 4, código 14, W2.11 (`Alarme.Tempo_Max_OP`); ao retomar o tempo recomeça | FB3 §5, §6 |
| M5 | `Estado` = 2 com a bancada ociosa e NÃO pronta (produção desligada, manual, seletora a rearmar, TQ-02 com água...); 3 só com alarme publicado. Esperando o MES ler o fim não conta. `Pronto_Para_Pedido` publicado em DB30 13.7 (era reserva) | FC11 §7, FC12 §8 |
| M6 | Volume e temperatura finais lidos no AGUARDAR depois de `Tempo_Leitura_Volume_s` = 3 s (FV-102 já fechada); o devolver só começa depois da leitura | FB3 passos 50/60 |
| M7/M4 | TRANSFERIR (e "pronta para pedido") exigem também a VVP10 boa (`Inst_OK_Valvula`) → alarme 12. `STATUS_VALV` (%QB72) é o status do SETPOINT enviado à VVP10, não uma leitura: fica 16#80, com comentário | FB3 §4, FC5 §5 |
| M1 (rev. 1) / M3 (rev. 2) | `DB_OP.Req.*` e `Req.Usar_SP` só valem em automático. `Abortar_OP` entre o aceite e o começo: no passo 0 a OP aceita vai para 95 e é publicada abortada. `Parar_Apos_Batelada` no mesmo intervalo desliga a produção e a OP aceita roda (é a batelada atual) | FC6 §6, §10; FB3 passo 0 |
| Proteções | `Volume_TQ01_L` <= 0 não divide (1 rodada); SP de pressão do BluePlant 0–3,0 bar e, no FC6 §10, qualquer SP de pressão (IHM ou OP) limitado a `Faixa_Pressao_Max` = 3,0 bar (PSH-103 em 3,8); comentário do `OP_Estado` (DB30 140) atualizado | FB3 passo 0, FC12, FC6 §10, DB30 |

**Parâmetros novos (`DB_OP.Param`, valores iniciais):** `Temp_Max_Aquecedor_C` 68,0; `Tempo_Max_Aquec_Manual_s` 600;
`Tempo_Max_Aquec_Manual_OK_s` 1800; `Tempo_Motor_Sem_Girar_s` 3; `Vidas_MES_Apos_Fim` 2; `Tempo_Leitura_Volume_s` 3;
`Pot_Plaus_Aquec_Pct` 50,0; `Tempo_Plaus_Aquec_s` 300; `DeltaT_Min_C` 1,0; `Limite_Aquecer_Por_C_s` 120;
`Limite_Aquecer_Extra_s` 300; `Tempo_Max_OP_s` 7200 (`Limite_Aquecer_s` 3600 passou a ser o máximo). Status novos:
`Aguarda_Leitura_Fim`, `Pedido_Estavel`, `Tempo_OP_ms`, `Limite_Etapa_ms`; alarmes `Plaus_Aquecimento`, `Tempo_Max_OP`;
`Interno`: vidas do MES, cópia do pedido, memória do FC6.

**Endereços:** DB_IHM sem mudança de endereço (4 bits novos em 92.2–92.5, sobra da struct `Alarme`; TOTAL 216;
`prog\DB_IHM_offsets.tsv` regenerado). DB30: só as reservas 10.6, 11.6 e 13.7 ganharam nome, e `Interno.Origem_BP`
no fim (364–365); `Versao` continua 1 (o supervisório confere `Versao = 1`); `DB_BluePlant_enderecos.tsv` atualizado.
DB40: layout igual. `Alarmes_W2`: bits 6–11 novos (6 B1 sem girar, 7 M1 sem girar, 8 aquecedor manual desligado por
tempo, 9 temperatura máxima do aquecedor, 10 aquecimento implausível, 11 tempo máximo da OP). Tags novos:
`POT_BOMBA_NIVEL/_PRESSAO/_VAZAO` (%MD100/104/108), `Reset_PID_Nivel/_Pressao/_Vazao/_Temp/_Valvula` (%M112.0–.4).

**Teste:** modelo de mesa atualizado (`prog\op_fontes\teste_mesa\sim_op.py`, versão anterior em `v1_antes_revisao\`),
agora com FC6 completo (seletoras, falhas, aquecedor manual), origem dos comandos do BluePlant, FC5/FC1/FC10 e o
FC11 novo. 29 casos, 102 conferências, todas OK (`resultado_casos.txt`): os 13 antigos (o 4 mudou: retomar religa a
produção e a OP seguinte é pega) e 16 novos — C1, C2 (68 °C, PSH-103, 600 s com TIT ruim, 1800 s com S2),
seletora no 1º ciclo, reset de falha, queda do BluePlant com aquecedor, motor sem girar (manual e RESFRIAR),
fim de OP com o MES fora (2 OPs), pedido instável, DB MES retentivo depois de uma queda, retomar religa a produção,
RESFRIAR com TSH-104 atuado, plausibilidade + limite proporcional, tempo máximo da OP, volume lido com a FV-102
fechada, abortar/parar entre aceitar e começar, VVP10 ruim, Estado 2, SP de pressão 3,0 e `Volume_TQ01_L` = 0.

**Registrado, não resolvido (decisão do usuário):** (1) G120 `p1080` (velocidade mínima): se > 0, a B1 gira com a
malha pedindo 0 % e pode pressurizar o TQ-01 fechado no AQUECER — conferir `p1080 = 0` nos dois inversores;
(2) M9: DB_IHM (e DB30/DB40) acessíveis por PUT/GET sem senha — qualquer cliente S7 da rede escreve comandos;
(3) M7: LSH-101 e TSH-104 são canais únicos sem supervisão de fio — LSH-101 com fio rompido parece "sem nível alto"
(a B1 pode transbordar o TQ-02); não são funções de segurança. Os três estão no cabeçalho do FC6.

**Para conferir / pendências:** (a) os PIDs voltam ao modo guardado em `Mode` quando o `Reset` cai: conferir no TIA
(DBs `PID_*`, valor inicial de `Mode`) que é **3 (automático)** e `RunModeByStartup` = TRUE nos 5 (o Openness não lê
os parâmetros dos objetos tecnológicos; `Mode` não foi ligado a uma variável para não atrapalhar a sintonia pela
janela de comissionamento); (b) com o painel ainda cortando a B1 por RA8/RA9 21-22 (`SENTIDO_CONTATOS.md` seção 7),
a B1 comandada não gira e agora dá a falha "B1 sem girar" em 3 s (trocar para 21-24); (c) IHM: textos dos alarmes
discretos de `Alarmes_W2` bits 6–11 (o Openness não cria alarmes da IHM); (d) a partir de agora a sequência só pega
o próximo pedido depois de 2 vidas do MES após cada fim de OP. Download: PLC_1 (software; DB_IHM, DB30, DB31, DB32
e DB40 reinicializados — o DB40 passa a ser retentivo só depois deste download) e HMI_1 (só recompilada).

### Rodada 2 — 2026-12-05 (TIA Openness; PLC_1 SW e HW+SW com 0 erros e 0 avisos; HMI_1 não tocada; sem download)

Segunda revisão; correções aprovadas pelo usuário. Backup antes:
`AUPRO4000_V21_Backups\AUPRO4000_V21_backup_20261205_1340_antes-rodada2.zap21`. Fontes editadas em `prog\rodada2_fontes`
(plano `prog\plan_r2.txt`, log `prog\run_r2.log`; teste com rollback `plan_r2_teste.txt` / `run_r2_teste.log`);
export antes em `prog\rodada2_antes` (com o TSV e este documento), depois em `prog\didatico_depois`. OB30 não foi
tocado (CyclicTime = 100 ms e PhaseOffset = 0 conferidos no teste).

| Item | Correção | Onde |
|---|---|---|
| N1 (regressão de C1) | O corte da bomba (`NOT permBomba`) não zera mais `Cmd.Valvula_FV102_Man`; só o LSH-101 (TQ-02 cheio) a zera; a emergência continua pela linha geral. Com PSH-103/LSL-105/FSL-102 o operador abre a FV-102 em manual (alívio do TQ-01 para o TQ-02). `Sup_Hab_Valvula` continua com `emergOK AND NOT LSH101` | FC6 §3 |
| N3 partida do G120 | FB1: STW1 = 047E até `Atraso_ON_ms` depois da marcha (a DI0 liga junto pelo %Q0.0/%Q0.3 e relé) **e** o inversor pronto (ZSW1.6 = 0 e ZSW1.0 = 1); só então 047F (`ON_Enviado`, guardado enquanto a marcha valer). Sem ficar pronto em `Espera_Pronto_ms` → `Nao_Ficou_Pronto`. Reset (04FE, 500 ms) tem prioridade e derruba o ON; o FC6 zera os comandos na falha, então o reset não religa | FB1, FC10 |
| N3 sem girar | O FC6 só conta os 3 s de "sem girar" com `ON_Enviado` ou `Nao_Ficou_Pronto`: partida normal não vira falha; DI0 que nunca chega dá a falha em ~5 s (2 s + 3 s) | FC6 §1.2 |
| N4 limite de temperatura | `Interno.Temp_Max_Ativa`: corta acima de `Temp_Max_Aquecedor_C` (68 °C) e só libera abaixo de 68 − `Temp_Max_Histerese_C` (2) = 66 °C (TIT-104 bom). Saiu de `permAquec`/`Permissao_Aquecedor` (que ficam TSH-104, LSL-104, PSH-103, emergência), então o FB3 **não pausa** por ele; em automático só tira a malha (`Hab_PID_Temp` = 0, Reset, saída 0, KM1 aberto) e ela volta sozinha abaixo de 66 °C. Em manual zera `Liga_Aquecedor`/`PID_Temp` e pede rearme da S2 (como antes). W2.9 continua (aviso; não é código do MES) | FC6 §1, §2, §3, §4, §6; FB3 (comentários) |
| N4 teto do setpoint | `TEMP_MAX` do FC12 (SP do BluePlant) = 65 °C (era 68); FC6 §10 limita `SP_Temp` (IHM ou OP) a `Faixa_Temp_Max` = 65 °C (a IHM não tem limite no campo); receita do MES já era 40–65 °C | FC12, FC6 §10 |
| M2 | `DB30.Leitura.Aguarda_Leitura_Fim` em **15.0** (o byte de reserva 15 virou 8 bits; 15.1–15.7 reserva). Nenhum endereço mudou, `Versao` = 1 | DB30, FC12 §8 |
| M3 | No `FirstScan` o FC11 copia `MES.VidaMes` para `Interno.VidaMes_Anterior` e começa com `Tempo_Sem_Vida_MES_ms` = `Tempo_Vida_MES_ms` (sem vida): com o DB40 retentivo o MES não parece vivo por 5 s ao ligar o CLP | FC11 §2 |
| M7 | Torre: "B1 sem girar" e "M1 sem girar" acendem o vermelho (entram em `falhaGrave`) | FC5 §7 |
| 7 recusa 6 | FC11: com `Producao_Habilitada`, `Modo_Automatico`, pedido disponível/estável, MES vivo, sem OP (`OP_Ativa` = 0), sem `Pedido.Novo`, sem `Fim.Publicar`, sem `Aguarda_Leitura_Fim` e `Alarme` ≠ 0 → eco com `Resultado` = 6 (`RECUSA_BANCADA_EM_FALHA`), sem começar a OP. Faixa (1–5) tem prioridade. Como a recusa exige `Alarme` ≠ 0, no mesmo ciclo o DB40 publica `Alarme` ≠ 0 e `Estado` = 3, e continua publicando enquanto a causa durar (o MES retém a fila nesse caso). Instrumento ruim ocioso já publica 12 com a produção habilitada; inversor em falha 10/11; VVP10 ruim 12. Emergência derruba a produção (FB3) → o pedido é só ignorado (Alarme 1 / Estado 3 publicados). LSL-104 (4) e LSL-101 (8) só existem com OP, então não recusam | FC11 §6 |

**Parâmetros novos (`DB_OP.Param`):** `Temp_Max_Histerese_C` 2,0; `Atraso_ON_Inversor_ms` 300; `Espera_Pronto_Inversor_ms`
2000. **Interno:** `Temp_Max_Ativa`. **FB1** (entradas com valor padrão, ligadas pelo FC10 aos parâmetros acima):
`Atraso_ON_ms`, `Espera_Pronto_ms`; saídas novas `ON_Enviado`, `Nao_Ficou_Pronto`; estáticos `ON_Memoria`,
`Tmr_Atraso_ON`, `Tmr_Espera_Pronto` (DB_FY102/DB_FY105 regenerados). **Constante:** `RECUSA_BANCADA_EM_FALHA` = 6 (FC11).
DB_IHM sem mudança (`prog\DB_IHM_offsets.tsv` igual); DB40 sem mudança; `DB_BluePlant_enderecos.tsv` atualizado (15.0).

**Teste:** modelo de mesa (`prog\op_fontes\teste_mesa\sim_op.py`, versão anterior em `v2_antes_rodada2\`) com o FB1 e um
modelo do G120 (DI0 pelo relé com atraso, OFF2 = bloqueio de ligar, sai do bloqueio só com 047E). 34 grupos, 145
conferências, todas OK (`resultado_casos.txt`). Mudaram: caso 12 (instrumento ruim ocioso agora recusa com 6) e 15
(68 °C não tira a permissão, corta o aquecedor). Novos: 30 N1 (FV-102 manual com PSH-103/LSL-105/FSL-102; fecha com
LSH-101 e emergência); 31 N3 (DI0 250 ms atrasada: 047E e depois 047F, gira sem falha; o FB1 antigo como referência
fica preso no bloqueio; DI0 que não chega: aviso em 2 s e falha em ~5 s; reset 04FE não religa; torre vermelha com B1/M1
sem girar); 32 N4 (AQUECER a 68,5 °C sem pausa, histerese 67/65,9 °C, OP concluída; manual cortado até < 66 °C; SP 70
pela IHM vira 65; receita 66 °C recusada com 3); 33 M3 (DB MES retentivo, MES parado: não fica vivo); 34 recusa 6
(LSL-105, inversor em falha, VVP10 ruim: recusa com Estado 3/Alarme ≠ 0 no mesmo ciclo e enquanto a causa durar;
a faixa tem prioridade; produção desligada/emergência ignoram; OP em curso, leitura do fim, TQ-02 com água e seletora
a rearmar só esperam). Uma mutação das fontes antigas (N1, N4, M3) faz os casos novos falharem.

**Download e primeiro teste:** PLC_1 software (DB_OP, DB30, DB_FY102 e DB_FY105 são reinicializados; DB40 e DB_IHM não
mudam). No teste: (1) partida da B1 e do M1 pela IHM: STW1 fica 047E ~0,3 s e passa a 047F (ver na tabela de
observação `FY102_STW1`/`ZSW1`); conferir que não há falha "sem girar" e, se o inversor demorar mais a ficar pronto,
ajustar `Atraso_ON_Inversor_ms`; (2) FV-102 em manual com PSH-103 atuado abre; com LSH-101 fecha; (3) aquecedor em
automático passando de 68 °C não pausa a OP e religa abaixo de 66 °C; (4) supervisório: ler `DB30.DBX15.0`; (5) MES:
recusa 6 com a produção ligada e um alarme (o MES retém a fila até `Estado` sair de 3).

---

## 1. Visão geral

```
 BluePlant ──S7 (porta 102)──▶ DB_BluePlant (DB30) ──FC12──▶ DB_IHM.Cmd / DB_IHM.SP / DB_OP.Cmd
 IHM KTP700 ─────────────────▶ DB_IHM / DB_OP ─────────────┘            │
 Seletoras S1..S4 ────────────────────────────────────────────────────┐ │
                                                                       ▼ ▼
 MES (gateway) ─S7 PUT/GET─▶ DB MES ──FC11──▶ DB_OP.Pedido ──FB3 FB_Sequencia_OP──▶ DB_OP.Req (pedidos da sequência)
                                ▲                                                         │
                                └──FC11 (Estado, Etapa, OpConcluida, TE-105a/b, vida)     ▼
                                                     FC6 (intertravamentos: IHM OU seletora OU sequência)
                                                          → Sup_Hab_*, Hab_PID_*, SP_* → FC5, FC1, FC10, OB30
```

Novos objetos (números livres no projeto; hoje existem DB1, DB5–DB8, DB10–DB13, DB20, FB1–FB2, FC1–FC8, FC10):

| Objeto | Nome | Tipo / acesso | O que faz |
|---|---|---|---|
| DB40 (qualquer nº) | `MES` | Global, **não otimizado**, NON_RETAIN | Importado de `docs\clp\MES.db` sem editar. O gateway acha pela assinatura |
| DB30 | `DB_BluePlant` | Global, **não otimizado**, NON_RETAIN | Interface exclusiva do BluePlant (seção 4) |
| DB32 | `DB_OP` | Global (otimizado; IHM acessa simbólico) | Interface entre FC11, FB3, FC6, FC12 e a IHM: comandos de produção, pedido copiado, pedidos da sequência, estado, resultado, parâmetros |
| FB3 + DB31 | `FB_Sequencia_OP` / `DB_Sequencia_OP` | SCL, otimizado; poucas variáveis **Retain** | Máquina de estados da OP (seção 3) |
| FC11 | `FC_Comunicacao_MES` | SCL | Vida, aperto de mão, validação das faixas, publicação no DB `MES` (seção 2) |
| FC12 | `FC_Comunicacao_BluePlant` | SCL | Watchdog, comandos em pulso, setpoints validados, cópia da área de leitura (seção 4) |

**DB_IHM não muda** (nenhum membro novo): os comandos e alarmes novos ficam no `DB_OP`.

Ordem no OB1 (redes novas em **negrito**):

1. **FC12 `FC_Comunicacao_BluePlant`** — comandos do BluePlant entram em `DB_IHM`/`DB_OP` antes do FC6.
2. **FB3 `FB_Sequencia_OP` (DB31)** — calcula `DB_OP.Req` (usa alarmes e PVs do ciclo anterior).
3. FC6, FC5, FC2, FC8, FC1, FC10, FC7 — como hoje.
4. **FC11 `FC_Comunicacao_MES`** — por último: pega o pedido (cópia e eco no mesmo ciclo) e publica.

OB30 (PIDs a 100 ms) **não muda**: a sequência só liga as malhas existentes (`Hab_PID_*`) e escreve os `SP_*`.

---

## 2. DB `MES`: de onde vem e para onde vai cada campo

Bloco responsável: **FC11** (salvo indicação). "ao vivo" = escrito a cada ciclo.

### 2.1 Área de escrita do MES (o CLP só lê)

| Campo | Uso no programa |
|---|---|
| `VidaMes` | FC11 compara com o valor anterior; parado por `DB_OP.Param.Tempo_Vida_MES_ms` (5000, igual a `TEMPO_VIDA_MS` do contrato) → `DB_OP.Status.MES_OK = 0` → **não pega pedido novo**; a batelada em curso continua |
| `SeqPedido` | `≠ EcoSeq` e `NumeroOp ≠ 0` → `DB_OP.Status.Pedido_Disponivel`. Na hora de pegar: copiado primeiro para `#seq`, conferido de novo depois da cópia dos valores, e ecoado (a **cópia**) em `EcoSeq` |
| `NumeroOp` | → `DB_OP.Pedido.NumeroOp` → `OpExecucao` e, no fim, `OpConcluida`. `0` = nenhum pedido: não pega |
| `SpVolume` (L) | → `DB_OP.Pedido.SpVolume` → FB3: rodadas de até 10 L (`Param.Volume_TQ01_L`) e alvo do nível do TQ-02 (`NIVEL_LITROS`, FC2, LIT-101) |
| `SpTemperatura` (°C) | → FB3 → `DB_OP.Req.SP_Temp` → FC6 → `SP_Temp` (%MD62) → `PID_TEMPERATURA` (OB30). Também é o alvo das transições aquecer/resfriar (`PV_Temp`, VTT10) |
| `SpVazao` (L/min) | → FB3 → × `Param.Fator_Vazao` (unidade do VPT10, dúvida D4) → `DB_OP.Req.SP_Vazao` → FC6 → `SP_Vazao` (%MD58) → `PID_Valvula` (FV-102) |
| `SpPressao` (bar) | → FB3 → `DB_OP.Req.SP_Pressao` → FC6 → `SP_Pressao` (%MD54) → `PID_PRESSAO` (B1/FY102) |

### 2.2 Área do CLP (o CLP escreve)

| Campo | Origem no programa |
|---|---|
| `VidaClp` | FC11: +1 a cada borda de subida de `Clock_10Hz` (%M0.0), ou seja, a cada 100 ms |
| `EcoSeq` | FC11: cópia `#seq` de `SeqPedido`, no mesmo ciclo em que copia o pedido |
| `Resultado` | FC11: dupla checagem das faixas (`DB_OP.Param.Faixa_*`, mesmos valores de `FAIXAS` em `packages\dominio\src\receita.ts`: 2–20 L, 40–65 °C, 1–6 L/min, 1,5–3 bar). Um campo fora → código do campo; mais de um → `foraDaFaixa`; códigos de `codigos.ts` (`RECUSA`). Comparar na forma `NOT (x >= min AND x <= max)` para pegar também Real inválido (NaN). `bancadaEmFalha` (6): desde a rodada 2 de 2026-12-05, com a produção habilitada (automático), a bancada ociosa e um `Alarme` publicado (≠ 0, com `Estado` = 3), o pedido válido é ecoado com 6 e a OP não começa; a faixa (1–5) tem prioridade; produção desligada ou espera normal (OP em curso, leitura do fim, TQ-02 com água, seletora a rearmar) continua sem pegar |
| `Estado` | FC11 a partir de `DB_OP.Status`: 3 em falha se `Alarme ≠ 0`; senão 2 parada se a OP está em pausa; senão 1 em produção se há OP; senão 0 ocioso |
| `Etapa` | `DB_OP.Status.Etapa` (FB3), códigos `ETAPA` do contrato (1 pressurizar … 6 resfriar). Fica com o número da etapa também em pausa |
| `OpExecucao` | FC11 grava `NumeroOp` no ciclo do aceite; depois `DB_OP.Status.OpExecucao` (FB3); 0 no fim |
| `Alarme` | FC11: o de **menor código** ativo, pela tabela 2.3 |
| `ResultadoOp`, `VolumeProduzido`, `TemperaturaProduto`, `TempoPressurizar`, `TempoAquecer`, `TempoTransferir`, `TempoDevolver`, `TempoResfriar` | FC11 copia de `DB_OP.Fim.*` (FB3) quando `DB_OP.Fim.Publicar` = 1. `VolumeProduzido` = `NIVEL_LITROS` e `TemperaturaProduto` = TE-105a (TQ-02) **no fim da transferência da última rodada**. Tempos em ms, soma das rodadas, contados pelo FB3 (só tempo em etapa; pausa não conta) |
| `OpConcluida` | FC11: **última instrução** do bloco de fim, depois dos campos acima; em seguida `OpExecucao := 0`, `Etapa := 0`, `Estado := 0` |
| `TemperaturaTq02` (ao vivo) | Sinal físico da **água do TQ-02**. Pelo programa atual (FC8/DB_IHM) é o **canal 2** do conversor X0.4: `IOL_TT105B_CH2` → `DB_IHM.IOLink.TT105b_Temp_C`. Atenção: no P&ID e no contrato esse sensor se chama **TE-105a** (nomes trocados, D3). Canal escolhido por `DB_OP.Param.Canal_TE_TQ02` (inicial 2) |
| `TemperaturaReservatorio` (ao vivo) | Sinal físico da **água do reservatório**. Pelo programa atual é o **canal 1**: `IOL_TT105A_CH1` → `DB_IHM.IOLink.TT105a_Temp_C` (no contrato: **TE-105b**). O outro canal do mesmo parâmetro |
| Assinatura | Valores iniciais do `MES.db`. **Nunca** escrever |

### 2.3 `Alarme` (códigos de `codigos.ts`, decisão 9 ainda ABERTA)

| Código | Origem no programa atual | Observação |
|---|---|---|
| 1 emergência | `DB_IHM.Alarme.Emergencia` (%I1.4 = 0) | |
| 2 PSH-103 | `DB_IHM.Alarme.PSH103_Pressao_Alta_TQ01` (%I0.6) | |
| 3 TSH-104 | `DB_IHM.Alarme.TSH104_Temp_Alta_TQ01` (%I0.7) | |
| 4 LSL-104 | `DB_IHM.Alarme.LSL104_Nivel_Baixo_TQ01` (%I1.0 = 0) | **Proposta:** publicar só com OP em pressurizar/aquecer/resfriar/transferir (TQ-01 vazio na bancada parada é normal). D7 |
| 5 FSL-102 | `DB_IHM.Alarme.FSL102_Contraseco` (%I1.5) | |
| 6 LSL do reservatório | `DB_IHM.Alarme.LSL105_Nivel_Baixo_TQ00` (%I1.1) | O programa chama de LSL105 / TQ-00 |
| 7 LSH-101 | `DB_IHM.Alarme.LSH101_Nivel_Alto_TQ02` (%I0.5) | |
| 8 LSL-101 | `ED LSL101` (%I0.4): **hoje sem alarme nem uso no programa**; FC11 passa a ler direto | **Proposta:** só na etapa aguardar (TQ-02 deveria ter produto). Sentido do contato a conferir. D7 |
| 9 PTT-106 | **sem alarme no programa** e sem sinal: não há PTT-106 no AL1306 (X0.1–X0.8) | Nunca publicado até haver o sinal. D6 |
| 10 FY-102 | `DB_IHM.Alarme.FY102_Falha` OU `FY102_Sem_Comunicacao` | |
| 11 FY-105 | `DB_IHM.Alarme.FY105_Falha` OU `FY105_Sem_Comunicacao` | |

Sem código no contrato (não vão para `Alarme`, mas param a OP; ver D8): instrumento PA com status ruim
(`Inst_*_Ruim`), `Conflito_PID_Bomba`, timeout de etapa.

---

## 3. Sequência da OP (FB3 `FB_Sequencia_OP`)

### 3.1 Quando pegar o pedido: o gatilho (**ABERTO**, escolher uma opção — D1)

Condições comuns, todas verdadeiras: `DB_OP.Status.Modo_Automatico`; sequência ociosa; `Alarme = 0` e nenhum
instrumento ruim das malhas usadas; `MES_OK` (vida do MES andando); TQ-02 vazio (`NIVEL_LITROS ≤
Param.Nivel_Vazio_L` e LSL-101 indicando vazio); seletoras S1–S4 em 0 e sem rearme pendente; `Pedido_Disponivel`.

| Opção | Como funciona | Prós / contras |
|---|---|---|
| A. Automático direto | Em modo automático, pega o próximo pedido sozinho assim que as condições valem | Igual ao simulador; ninguém confirma a partida da bancada |
| B. Um toque por batelada | Botão **"Iniciar lote"** (IHM/BluePlant): pega **um** pedido; a próxima OP espera outro toque | Partida sempre confirmada por uma pessoa; a fila do MES fica parada sem o toque |
| C. Produção habilitada (recomendada) | **"Iniciar produção"** liga `Producao_Habilitada` (fica ligada) e a bancada pega os pedidos em série; **"Parar após a batelada"** desliga (a OP atual termina). Emergência, modo manual ou `Abortar OP` também desligam | Partida confirmada uma vez; vira A ou B conforme o uso |

### 3.2 Estados (passos do `CASE` no FB3)

Tempos e bandas são parâmetros em `DB_OP.Param` (valor inicial proposto entre parênteses). "Estável" = condição
mantida por `Param.Tempo_Estavel_s` (5 s). Cada etapa tem um tempo-limite: estourou → **PAUSA** com
`Motivo_Parada = timeout` (alarme `DB_OP.Alarme.Timeout_Etapa`).

| Passo | `Etapa` | Pedidos da sequência (`DB_OP.Req`) → atuadores | Sai quando | Limite |
|---|---|---|---|---|
| 0 OCIOSO | 0 | nenhum | FC11 entregou pedido aceito (`DB_OP.Pedido.Novo`) → zera tempos, calcula rodadas → 10 | — |
| 10 PRESSURIZAR | 1 | `PID_Pressao` (SP = `SpPressao`) → `Hab_PID_Pressao` → `PID_PRESSAO` → `POT_BOMBA` → B1/FY102 (FC1, FC10). Enche o TQ-01 com água do reservatório e comprime o colchão de ar | `PV_Pressao ≥ SpPressao − Banda_Pressao` (0,1 bar), estável → 20 | `Limite_Pressurizar_s` (300) |
| 20 DECIDIR | (mantém) | — (passo instantâneo, início de cada rodada) | `PV_Temp < Sp − Banda_Temp` (0,5 °C) → 30; `> Sp + Banda_Temp` → 40; senão → 50 | — |
| 30 AQUECER | 2 | `PID_Pressao` + `PID_Temp` (SP = `SpTemperatura`) → `Hab_PID_Temp` → `PID_TEMPERATURA` → `POT_AQUECEDOR` → KM1 (%Q0.1) + TY-104 (%QW64) | `PV_Temp ≥ Sp − Banda_Temp`, estável → 50 | `Limite_Aquecer_s` (3600) |
| 40 RESFRIAR | 6 | `PID_Pressao` (repõe o que sai) + `Arrefecimento` → `Sup_Hab_Ventilador` → M1/FY105 (%Q0.3 + telegrama, `SP.Arrefecimento_Pct`) + FV-105 (IO-Link AO1, `SP.FV105_Abertura_Pct`). A água do TQ-01 passa pelo trocador e volta ao **reservatório** | `PV_Temp ≤ Sp + Banda_Temp`, estável → 50 | `Limite_Resfriar_s` (3600) |
| 50 TRANSFERIR | 3 | `PID_Valvula` (SP = `SpVazao` × fator) → `Hab_PID_Valvula` → `PID_Valvula` → FV-102 (VVP10); `PID_Temp` continua (segura a temperatura); `PID_Pressao` **se** `Param.B1_Na_Transferencia` (TRUE; D2). VY-01 fica fechada (FC5 já garante) | Nível do TQ-02 ≥ alvo da rodada (última: `SpVolume`). Mais rodadas → rodada+1 → 20 (com B1 desligada na transferência, antes → 10 para repor o TQ-01). Última → guarda `VolumeProduzido`, `TemperaturaProduto` → 60. **E também:** `PV_Temp < Sp − Banda_Reaquecer` (2 °C) → volta a 30 sem trocar de rodada | `Limite_Transferir_s` (volume/vazão × 2 + 120 s) |
| 60 AGUARDAR | 4 | nenhum (B1, aquecedor, FV-102 desligados) | `Tempo_Aguardar_s` (10, como o simulador) **ou** `Confirma_Devolver` se `Param.Devolver_Com_Confirmacao` (D10) → 70 | — |
| 70 DEVOLVER | 5 | `Dreno` → `Sup_Hab_Solenoide` → VY-01 (%Q0.2) | `NIVEL_LITROS ≤ Nivel_Vazio_L` (0,3 L) e LSL-101 vazio, por `Tempo_Escorrer_s` (20) → 80 | `Limite_Devolver_s` (600) |
| 80 FIM | 0 | nenhum | grava `DB_OP.Fim.*` (`ResultadoOp` = concluída) e dá `Fim.Publicar`; FC11 publica com `OpConcluida` por último → 0 | — |
| 90 PAUSA | (a da etapa) | **nenhum**: tudo desligado; o contador da etapa para | Causa sumiu **e** operador deu `Iniciar_Retomar` → volta ao passo em que parou (30/40/50 passam por 20). `Abortar_OP` → 95 | — |
| 95 ABORTAR | 0 | nenhum | grava `Fim.*` com `ResultadoOp` = abortada, volume e temperatura do momento, tempos até ali → `Fim.Publicar` → 0. A água que ficou no TQ-02 é drenada pelo operador (manual ou botão de dreno); a próxima OP só começa com o TQ-02 vazio (D12) | — |

Tempo das etapas: o FB3 soma 100 ms a cada borda de `Clock_10Hz` no acumulador da etapa atual (DInt ms), sem
TON; resolução de 100 ms basta para o MES.

### 3.3 O que leva à PAUSA, e o que acontece em cada falha

| Situação | Reação |
|---|---|
| Intertravamento ativo (tabela 2.3) em pressurizar…transferir | FC6 já corta o equipamento; FB3 vai para PAUSA (`Estado` 3 enquanto ativo, 2 depois). Retomar exige operador (D9) |
| Em aguardar/devolver | Só emergência pausa (as outras chaves não afetam o dreno) |
| **Emergência** | Igual a um intertravamento: PAUSA; FC6 zera todos os comandos; inversores param por STO. `Producao_Habilitada` desliga. A OP **não** é abortada sozinha: o operador escolhe retomar ou abortar (D9) |
| Instrumento PA ruim usado pela etapa, conflito de malhas, timeout | PAUSA com `Motivo_Parada`; `Alarme` do MES continua 0 (sem código: D8) |
| Operador passa para **manual** com OP em curso | PAUSA (`Estado` 2); comandos manuais liberados; volta ao automático + `Iniciar_Retomar` continua (D11) |
| **Queda do MES** (`VidaMes` parado 5 s) | Nada muda na batelada em curso; ela termina e publica normalmente (o MES lê quando voltar). Só não pega pedido novo |
| **Queda do BluePlant** | Não afeta a OP (seção 4.4) |
| **Queda de energia / STOP→RUN** | `MES`, `DB_IHM`, `DB_OP` voltam aos valores iniciais (tudo desligado, nada pego). **Proposta (D13):** o FB3 guarda em variáveis **Retain** o número da OP em curso, a etapa e os tempos; no 1º ciclo (`FirstScan`, %M1.0) publica essa OP como **abortada** (bloco de fim + `OpConcluida`) e limpa a cópia. Sem isso, a OP fica "em produção" no MES até alguém registrá-la como abortada (ROTEIRO 6.4, item 7). Retomar a batelada depois de queda de energia **não** é proposto |

### 3.4 Prioridade de comando com modo automático

- `DB_OP.Cmd.Modo_Automatico` (mantido; IHM ou BluePlant): em automático a sequência é dona de B1, aquecedor,
  FV-102, M1/FV-105 e VY-01. FC6 zera os comandos manuais desses equipamentos e malhas vindos da IHM/BluePlant e
  ignora as seletoras S1–S4 (uma seletora ligada pede rearme, como hoje). `Reset_Falhas` continua valendo.
- Os `SP_*` das malhas: OP em curso → `DB_OP.Req.SP_*`; senão → `DB_IHM.SP.*` (IHM/BluePlant).

---

## 4. DB do BluePlant: `DB_BluePlant` (DB30)

Driver **Siemens S7 TCP** do BluePlant, CPU 10.0.100.20, porta 102, **rack 0, slot 1**, DB30 sem acesso otimizado,
endereçamento por byte (`DB30.DBX`, `DBW`, `DBD`). Big-endian. 320 bytes.

- **0–255: leitura** (só o CLP escreve; o BluePlant **nunca** escreve aqui).
- **256–319: escrita** do BluePlant (o CLP lê, valida e **zera os pulsos** / reescreve os setpoints).
- Atenção ao bit de Word no S7: em `DBW16` o bit 0 fica no **byte 17** (`DBX17.0`) e o bit 8 no byte 16. Por isso os
  estados vão em `Bool` com byte.bit explícito; as palavras de alarme são para ler como Word e testar o bit.

Sentido: **L** = CLP→BluePlant, **E** = BluePlant→CLP.

### 4.1 Cabeçalho e estados (L)

| Byte.bit | Nome | Tipo | Unid. | Origem no programa |
|---|---|---|---|---|
| 0 | Assinatura | Word | — | constante 16#4250 ("BP") |
| 2 | Versao | Int | — | constante 1 (sobe a cada mudança de layout) |
| 4 | VidaClp | Word | — | FC12: +1 a cada 100 ms (`Clock_10Hz`) |
| 6 | Reservado0 | Word | — | — |
| 8.0 | Emergencia_OK | Bool | | `DB_IHM.Status.Emergencia_OK` |
| 8.1 | Permissao_Bomba | Bool | | `DB_IHM.Status.Permissao_Bomba` |
| 8.2 | Permissao_Aquecedor | Bool | | `DB_IHM.Status.Permissao_Aquecedor` |
| 8.3 | Bomba_FY102_Ligada | Bool | | `DB_IHM.Status.Bomba_FY102_Ligada` (%Q0.0) |
| 8.4 | Arrefecimento_Ligado | Bool | | `DB_IHM.Status.Arrefecimento_Ligado` (%Q0.3) |
| 8.5 | Aquecedor_Ligado | Bool | | `DB_IHM.Status.Aquecedor_Ligado` (%Q0.1) |
| 8.6 | Dreno_VY01_Aberto | Bool | | `DB_IHM.Status.Dreno_VY01_Aberto` (%Q0.2) |
| 8.7 | Valvula_FV102_Ativa | Bool | | `DB_IHM.Status.Valvula_FV102_Ativa` |
| 9.0 | Modo_Auto_Bomba | Bool | | `DB_IHM.Status.Modo_Auto_Bomba` (alguma malha na B1) |
| 9.1–9.5 | PID_Nivel/Pressao/Vazao/Temp/Valvula_Ativo | Bool | | `DB_IHM.Status.PID_*_Ativo` |
| 9.6–9.7 | reserva | | | |
| 10.0–10.5 | FY102_Pronto, _Operando, _Falha, _Alarme, _Comunicacao_OK, _Falha_Contato | Bool | | `DB_IHM.Status.FY102.*` (FC10) |
| 10.6–10.7 | reserva | | | |
| 11.0–11.5 | FY105_Pronto … _Falha_Contato | Bool | | `DB_IHM.Status.FY105.*` |
| 11.6–11.7 | reserva | | | |
| 12.0–12.4 | Inst_OK_Nivel/Pressao/Vazao/Temp/Valvula | Bool | | `DB_IHM.Status.Inst_OK_*` (FC6) |
| 12.5–12.7 | LT105_OK, FTIT105_OK, PTT105_OK | Bool | | `DB_IHM.IOLink.*_OK` (FC8) |
| 13.0 | TT105_OK | Bool | | `DB_IHM.IOLink.TT105_OK` |
| 13.1 | PM5340_Comunicacao_OK | Bool | | `DB_IHM.Energia.Comunicacao_OK` (FC7) |
| 13.2–13.5 | Rearme_S1 … Rearme_S4 | Bool | | `DB_IHM.Status.Rearme_S*` |
| 13.6 | LSL101_TQ02 | Bool | | `ED LSL101` (%I0.4) |
| 13.7 | reserva | | | |
| 14.0 | Modo_Automatico | Bool | | `DB_OP.Status.Modo_Automatico` |
| 14.1 | Producao_Habilitada | Bool | | `DB_OP.Status.Producao_Habilitada` |
| 14.2 | Pedido_Disponivel | Bool | | `DB_OP.Status.Pedido_Disponivel` (FC11) |
| 14.3 | MES_Comunicacao_OK | Bool | | `DB_OP.Status.MES_OK` (vida do MES) |
| 14.4 | BP_Comunicacao_OK | Bool | | FC12: o CLP está vendo `VidaBP` andar |
| 14.5 | Somente_Local | Bool | | `DB_OP.Cmd.Somente_Local` (IHM): comandos do BluePlant ignorados |
| 14.6 | Aguarda_Confirmacao_Devolver | Bool | | FB3 no passo 60 com confirmação |
| 14.7 | OP_Pausada | Bool | | FB3 no passo 90 |
| 15.0 | Aguarda_Leitura_Fim | Bool | | `DB_OP.Status.Aguarda_Leitura_Fim` (FC11): fim da OP publicado, esperando o MES ler (rodada 2) |
| 15.1–15.7 | reserva | Bool | | |
| 16 | Alarmes_W1 | Word | bits | `DB_IHM.Alarmes_W1` (FC6; bit 0 = emergência … 15 = VVP10 ruim) |
| 18 | Alarmes_W2 | Word | bits | `DB_IHM.Alarmes_W2` (bit 0 conflito, 1 rearme; **novos**: 2 timeout de etapa, 3 OP em pausa) |
| 20 | Alarme_MES | Word | código | o mesmo `Alarme` publicado no DB `MES` (tabela 2.3) |
| 22 | Reservado1 | Word | | |

### 4.2 Processo, energia e OP (L)

| Byte | Nome | Tipo | Unid. | Origem no programa |
|---|---|---|---|---|
| 24 | PV_Nivel_TQ02 | Real | L | `DB_IHM.Status.PV_Nivel_L` (LIT-101, FC2) |
| 28 | PV_Pressao_TQ01 | Real | bar | `DB_IHM.Status.PV_Pressao` (PIT-103) |
| 32 | PV_Vazao | Real | unid. VPT10 | `DB_IHM.Status.PV_Vazao` (FIT-102) |
| 36 | PV_Temp_TQ01 | Real | °C | `DB_IHM.Status.PV_Temp_C` (TIT-104, VTT10) |
| 40 | PV_Pos_Valvula | Real | % | `DB_IHM.Status.PV_Pos_Valvula_Pct` |
| 44 | MV_Bomba | Real | % | `DB_IHM.Status.MV_Bomba_Pct` |
| 48 | MV_Aquecedor | Real | % | `DB_IHM.Status.MV_Aquecedor_Pct` |
| 52 | MV_Valvula | Real | % | `DB_IHM.Status.MV_Valvula_Pct` |
| 56 | MV_Arrefecimento | Real | % | `DB_IHM.Status.MV_Arrefecimento_Pct` |
| 60 | FY102_Vel | Real | % | `DB_IHM.Status.FY102.Vel_Pct` |
| 64 | FY105_Vel | Real | % | `DB_IHM.Status.FY105.Vel_Pct` |
| 68 | LT105_Nivel | Real | mm | `DB_IHM.IOLink.LT105_Nivel_mm` |
| 72 | FTIT105_Vazao | Real | L/h | `DB_IHM.IOLink.FTIT105_Vazao_Lh` |
| 76 | PTT105_Pressao | Real | bar | `DB_IHM.IOLink.PTT105_Pressao_bar` |
| 80 | TE_TQ02 | Real | °C | o mesmo sinal de `TemperaturaTq02` do DB `MES` (hoje canal 2, `TT105b_Temp_C`; D3) |
| 84 | TE_Reservatorio | Real | °C | o mesmo sinal de `TemperaturaReservatorio` (hoje canal 1, `TT105a_Temp_C`; D3) |
| 88–116 | Energia_V, _A, _kW, _kVAR, _kVA, _FP, _Hz, _kWh | 8 × Real | V, A, kW, kVAR, kVA, –, Hz, kWh | `DB_IHM.Energia.*` (FC7, PM5340) |
| 120 | SP_Ativo_Nivel | Real | L | `SP_Nivel` (%MD50): o que a malha usa agora |
| 124 | SP_Ativo_Pressao | Real | bar | `SP_Pressao` (%MD54) |
| 128 | SP_Ativo_Vazao | Real | unid. VPT10 | `SP_Vazao` (%MD58) |
| 132 | SP_Ativo_Temp | Real | °C | `SP_Temp` (%MD62) |
| 136 | OP_Numero | DInt | | `DB_OP.Status.OpExecucao` |
| 140 | OP_Estado | Int | código | mesmo `Estado` do DB `MES` |
| 142 | OP_Etapa | Int | código | mesmo `Etapa` do DB `MES` |
| 144 | OP_Rodada | Int | | `DB_OP.Status.Rodada` (1..n) |
| 146 | OP_Rodadas | Int | | `DB_OP.Status.Rodadas` |
| 148 | OP_SpVolume | Real | L | `DB_OP.Pedido.SpVolume` |
| 152 | OP_SpTemperatura | Real | °C | `DB_OP.Pedido.SpTemperatura` |
| 156 | OP_SpVazao | Real | L/min | `DB_OP.Pedido.SpVazao` |
| 160 | OP_SpPressao | Real | bar | `DB_OP.Pedido.SpPressao` |
| 164 | OP_Tempo_Etapa | DInt | ms | `DB_OP.Status.Tempo_Etapa_ms` |
| 168 | OP_Tempo_Total | DInt | ms | `DB_OP.Status.Tempo_Total_ms` |
| 172 | Ultima_OP | DInt | | `DB_OP.Fim.NumeroOp` (a última publicada) |
| 176 | Ultima_ResultadoOp | Int | 1/2 | `DB_OP.Fim.ResultadoOp` |
| 178 | Ultimo_Resultado_Pedido | Int | código | o último `Resultado` (recusa) dado ao MES |
| 180 | Pedido_Disponivel_Op | DInt | | `NumeroOp` do MES se há pedido disponível, senão 0 |
| 184 | Motivo_Parada | Int | código | `DB_OP.Status.Motivo_Parada` (0 nenhum, 1 intertravamento, 2 emergência, 3 instrumento ruim, 4 timeout, 5 modo manual) |
| 186.0 | Retorno_SP_Fora_Da_Faixa | Bool | | FC12: o último setpoint do BluePlant foi recusado |
| 186.1 | Retorno_Cmd_Recusado_Local | Bool | | FC12: comando ignorado por `Somente_Local` |
| 186.2 | Retorno_Cmd_Recusado_Auto | Bool | | FC12: comando manual ignorado em modo automático |
| 186.3–187.7 | reserva | | | |
| 188–255 | **reserva de leitura** (68 bytes) | | | para crescer sem mexer no que existe |

### 4.3 Área de escrita do BluePlant (E)

Comandos são **pulsos**: o BluePlant escreve 1 **no bit** (escrita de bit `DBX`, não da palavra inteira); o FC12
executa e escreve 0. Bit voltou a 0 = comando tratado.

| Byte.bit | Nome | Tipo | Unid. | Destino no programa |
|---|---|---|---|---|
| 256 | VidaBP | Word | | BluePlant soma 1 a cada 1 s; FC12 vigia (seção 4.4) |
| 258.0 / 258.1 | Liga / Desliga_Bomba_FY102 | Bool | | `DB_IHM.Cmd.Liga_Bomba_FY102` := 1 / 0 |
| 258.2 / 258.3 | Liga / Desliga_Arrefecimento | Bool | | `DB_IHM.Cmd.Liga_Arrefecimento` |
| 258.4 / 258.5 | Liga / Desliga_Aquecedor | Bool | | `DB_IHM.Cmd.Liga_Aquecedor` |
| 258.6 / 258.7 | Abre / Fecha_Dreno_VY01 | Bool | | `DB_IHM.Cmd.Abre_Dreno_VY01` |
| 259.0 / 259.1 | Liga / Desliga_Valvula_FV102_Man | Bool | | `DB_IHM.Cmd.Valvula_FV102_Man` |
| 259.2 | Reset_Falhas | Bool | | `DB_IHM.Cmd.Reset_Falhas` (FC10 já zera) |
| 259.3–259.7 | reserva | | | |
| 260.0 / 260.1 | Liga / Desliga_PID_Nivel | Bool | | `DB_IHM.Cmd.PID_Nivel` |
| 260.2 / 260.3 | Liga / Desliga_PID_Pressao | Bool | | `DB_IHM.Cmd.PID_Pressao` |
| 260.4 / 260.5 | Liga / Desliga_PID_Vazao | Bool | | `DB_IHM.Cmd.PID_Vazao` |
| 260.6 / 260.7 | Liga / Desliga_PID_Temp | Bool | | `DB_IHM.Cmd.PID_Temp` |
| 261.0 / 261.1 | Liga / Desliga_PID_Valvula | Bool | | `DB_IHM.Cmd.PID_Valvula` |
| 261.2–261.7 | reserva | | | |
| 262.0 / 262.1 | Modo_Automatico / Modo_Manual | Bool | | `DB_OP.Cmd.Modo_Automatico` := 1 / 0 |
| 262.2 | Iniciar_Retomar | Bool | | `DB_OP.Cmd.Iniciar_Retomar` (gatilho da seção 3.1 e retomada da pausa) |
| 262.3 | Parar_Apos_Batelada | Bool | | `DB_OP.Cmd.Parar_Apos_Batelada` |
| 262.4 | Abortar_OP | Bool | | `DB_OP.Cmd.Abortar_OP` |
| 262.5 | Confirma_Devolver | Bool | | `DB_OP.Cmd.Confirma_Devolver` |
| 262.6–263.7 | reserva | | | |
| 264 | SP_Nivel_L | Real | L | `DB_IHM.SP.Nivel_L` (0 a 22) |
| 268 | SP_Pressao | Real | bar | `DB_IHM.SP.Pressao` (0 a 3,5; PSH-103 a 3,8) |
| 272 | SP_Vazao | Real | unid. VPT10 | `DB_IHM.SP.Vazao` (faixa depende da unidade, D4) |
| 276 | SP_Temp_C | Real | °C | `DB_IHM.SP.Temp_C` (0 a 68; TSH-104 a 70) |
| 280 | SP_Bomba_Man | Real | % | `DB_IHM.SP.Bomba_Man_Pct` (0 a 100) |
| 284 | SP_Aquecedor_Man | Real | % | `DB_IHM.SP.Aquecedor_Man_Pct` (0 a 100) |
| 288 | SP_Valvula_Man | Real | % | `DB_IHM.SP.Valvula_Man_Pct` (0 a 100) |
| 292 | SP_Arrefecimento | Real | % | `DB_IHM.SP.Arrefecimento_Pct` (0 a 100) |
| 296 | SP_FV105_Abertura | Real | % | `DB_IHM.SP.FV105_Abertura_Pct` (0 a 100) |
| 300–319 | **reserva de escrita** (20 bytes) | | | |

### 4.4 Como os comandos do BluePlant entram na lógica (FC12)

1. **Watchdog:** `VidaBP` parado por `DB_OP.Param.Tempo_Vida_BP_ms` (5000) → `BP_Comunicacao_OK = 0`: pulsos
   recebidos são descartados (zerados sem executar). **Proposta (D14):** os equipamentos e malhas cujo último
   comando veio do BluePlant (FC12 guarda um bit "origem BluePlant" por comando, que a IHM apaga ao mexer) são
   desligados. A OP automática **não** é afetada.
2. **Prioridade IHM × BluePlant:** os dois escrevem os **mesmos** bits de `DB_IHM.Cmd`; vale o último comando
   (igual a dois painéis). A IHM tem o botão **"Somente local"** (`DB_OP.Cmd.Somente_Local`, só a IHM escreve): com
   ele, o BluePlant só lê. Em modo automático, comandos manuais dos dois são ignorados (seção 3.4).
3. **Pulsos:** Liga → bit := 1, Desliga → bit := 0 em `DB_IHM.Cmd`; depois o FC12 zera o pulso. Com Liga e Desliga
   juntos, vale o Desliga. Como entram em `DB_IHM.Cmd` **antes** do FC6, passam pelos mesmos intertravamentos,
   pelo zeramento em emergência/corte e pela regra de uma malha só na bomba.
4. **Setpoints:** a cada ciclo o FC12 compara cada `SP_*` da área de escrita com o último valor que ele mesmo deixou
   lá. Mudou → confere a faixa (`DB_OP.Param.BP_*_Min/Max`; NaN conta como fora) → dentro: copia para
   `DB_IHM.SP.*`; fora: não copia e liga `Retorno_SP_Fora_Da_Faixa`. Em todos os casos o FC12 reescreve a área com o
   valor vigente de `DB_IHM.SP.*`: o BluePlant lê de volta o valor aceito, e uma mudança feita na IHM aparece no
   BluePlant. No 1º ciclo (`FirstScan`) a área é preenchida com `DB_IHM.SP.*` (o BluePlant não começa com zeros).
5. **Leitura:** o FC12 copia para a área de leitura os valores do ciclo anterior (um ciclo de atraso, sem efeito).

**Como ficou na implementação (2026-12-05):**

- Watchdog (D14 decidida): `VidaBP` parado por 5 s (constante `TEMPO_VIDA_BP_MS` no FC12, em vez de
  `DB_OP.Param`) → `BP_Comunicacao_OK = 0` e os pulsos **e setpoints** recebidos são só descartados; **nada é
  desligado**. No arranque o BluePlant começa "fora" até a vida andar.
- "Somente local": `DB_IHM.Cmd.Somente_Local` (bit 1.3). Comando ou setpoint ignorado por ele liga
  `Retorno_Cmd_Recusado_Local`; o próximo aceito desliga.
- Faixas dos setpoints: constantes no FC12 (nível 0–22 L, pressão 0–3,5 bar, vazão 0–6000 **provisória** até D4,
  temperatura 0–65 °C (era 68; rodada 2), valores em % 0–100). NaN conta como fora. `Retorno_SP_Fora_Da_Faixa` fica ligado até o
  próximo setpoint aceito.
- Pulsos de produção (262.0–262.5) só são zerados até a sequência existir. `Retorno_Cmd_Recusado_Auto` fica 0.
- Memória do FC12 na área `Interno` do DB30 (bytes 320–363).

---

## 5. Mudanças nos blocos existentes (mínimas)

| Bloco | Mudança |
|---|---|
| OB1 | 3 redes novas: FC12 (primeira), FB3/DB31 (antes do FC6), FC11 (última) |
| FC6 | **Seção 3 nova "Modo automático":** zera os `DB_IHM.Cmd` de equipamentos e malhas e trata as seletoras como cortadas (pedem rearme). **Seção 6:** pedido efetivo = IHM/BluePlant OU seletora OU `DB_OP.Req.*` (`PID_Pressao`, `PID_Temp`, `PID_Valvula`, `Arrefecimento`, `Dreno`), sempre E a mesma permissão. **Seção 10 nova "Setpoints das malhas":** `SP_Nivel/Pressao/Vazao/Temp` := `DB_OP.Req.SP_*` com OP em curso, senão `DB_IHM.SP.*`. **Seção 9:** bits novos 2 e 3 de `Alarmes_W2` a partir de `DB_OP.Alarme` |
| FC5 | Só se `Param.B1_Na_Transferencia = FALSE` (D2): `Hab_PID_Valvula` deixa de ligar a B1 durante a transferência da sequência. Opcional: torre azul piscando com OP em curso |
| FC1, FC2, FC7, FC8, FC10, FB1, FB2, OB30, DB_IHM | sem mudança |
| IHM | Depois, em outra tarefa: tela `07_Producao` (modo, iniciar/retomar, parar após, abortar, confirmar devolução, somente local, pedido disponível, OP/etapa/rodada/tempos, MES e BluePlant OK) |

**Achado no programa atual:** `SP_Nivel`, `SP_Pressao`, `SP_Vazao` e `SP_Temp` (%MD50–%MD62), que o OB30 usa como
setpoint, **não são escritos por nenhum bloco**, e os `DB_IHM.SP.Nivel_L/Pressao/Vazao/Temp_C` que a IHM escreve
**não são copiados** para eles: hoje o setpoint digitado na IHM não chega às malhas. A seção 10 nova do FC6 corrige
isso (D18). **Corrigido em 2026-12-05** (seção 10 do FC6, ainda só com `DB_IHM.SP.*`).

**Feito em 2026-12-05:** OB1 com FC12 (primeira rede), FC13 e FC11 (últimas); FC6 seção 10. OB30 não foi tocado
(CyclicTime conferido: 100 ms).

---

## 6. Configuração de hardware e do projeto

1. PLC_1 → Propriedades → *Protection & Security* → *Connection mechanisms*: marcar **"Permit access with PUT/GET
   communication from remote partner"** (sem isso o gateway e o BluePlant recebem 16#8104). Carregar a
   configuração de hardware. **(2026-12-05: pendente, passo manual: o Openness do TIA V21 não expõe esse atributo.)**
2. DB `MES` e `DB_BluePlant`: *Attributes* → **desmarcar "Optimized block access"** (o `MES.db` já declara).
   Compilar e conferir os deslocamentos na vista do DB contra o contrato (MES) e contra a seção 4 (BluePlant).
3. *System memory byte* (%MB1, `FirstScan`) e *Clock memory byte* (%MB0, `Clock_10Hz`) já estão ligados (os tags
   existem); a proposta usa os dois.
4. FB3: marcar **Retain** só nas variáveis da cópia da OP em curso (D13); a CPU 1215C tem 10 kB retentivos.
5. Recursos de conexão (CPU → *Diagnostics* → *Connection resources*): IHM KTP700, gateway do MES, BluePlant, TIA
   (PG) e PM5340 (MB_CLIENT, ID 22) ao mesmo tempo. Conferir que sobra conexão S7/PUT-GET de servidor para os dois
   clientes externos.
6. BluePlant: driver **Siemens S7 TCP/IP**, IP 10.0.100.20, porta 102, rack 0, slot 1, DB30; o PC do BluePlant na
   mesma rede 10.0.100.x. O MES acha o DB `MES` sozinho pela assinatura (número livre).
7. Aviso para o guia de instalação: com PUT/GET ligado, qualquer cliente da rede lê e escreve na CPU.

---

## 7. Dúvidas para o usuário

**Respostas (2026-12-05), aplicadas na 2ª parte:** D1 opção C; D2 a B1 fica ligada na transferência (PIC-103 repõe
o TQ-01); D3 canal 1 (U1, R3) = TE-105b reservatório, canal 2 (U2, R4) = TE-105a TQ-02, nomes do programa e da IHM
seguem o P&ID; D4 vazão em L/min (VPT10 a configurar em L/min; fator 1,0; MB_Simulador × 0,06); D5 calibração antiga
até medir; D6 PTT-106 fora (código 9 reservado); D7 chaves de nível NA (1 = há água), alarmes 4 e 8 só nas etapas em
que são falha; D8 códigos 12–14 propostos (contrato não mudado); D9 pausa e espera o operador; D10 espera fixa de
10 s, OP publicada no fim da devolução; D11 manual = pausa, seletoras ignoradas no automático; D12 o operador drena
depois de abortar; D13 OP publicada como abortada no arranque (Retain); D16 a B1 repõe o TQ-01 no resfriar; D17
depois; D20 ganhos atuais.

1. **D1 Gatilho [ABERTA no ROTEIRO]:** opção A (automático direto), B (um toque por batelada) ou C (produção
   habilitada, recomendada)?
2. **D2 Hidráulica da transferência:** a B1 fica ligada na transferência (PIC-103 segura a pressão e repõe o TQ-01,
   misturando água fria; a sequência reaquece quando cai 2 °C) ou fica desligada (o TQ-01 esvazia pelo colchão de
   ar e a B1 repõe entre as rodadas, como o simulador)? O colchão de ar do TQ-01 dá para empurrar 10 L?
3. **D3 TE-105a/b × TT105a/b (nomes trocados):** no P&ID e no contrato, TE-105a = TQ-02 e TE-105b = reservatório; no
   `DB_IHM`/FC8, canal 1 (TT105a) = reservatório e canal 2 (TT105b) = TQ-02. A proposta segue o **sinal físico**
   (TQ-02 = canal 2, reservatório = canal 1, seção 2.2). Confirmar no campo qual PT100 está em cada canal e decidir
   qual lado renomeia (os tags do CLP/IHM ou nada, ficando só a nota).
4. **D4 Unidade da vazão do VPT10:** o `SP.Vazao` inicial é 900 (L/h?). O MES manda L/min (1–6). Qual a unidade
   configurada no transmissor, para fixar o `Param.Fator_Vazao`?
5. **D5 Nível do TQ-02 em litros:** offset −270 e fator 0,046913 são da máquina antiga; o `VolumeProduzido` e a
   qualidade dependem disso. Já dá para calibrar?
6. **D6 PTT-106 (Alarme 9):** não há PTT-106 no programa nem no AL1306. Existe na bancada? Se não, tirar o código ou
   deixar reservado?
7. **D7 LSL-104 e LSL-101:** aceitar publicar só nas etapas em que são falha (LSL-104 com OP no TQ-01; LSL-101 na
   etapa aguardar)? Qual o sentido do contato do LSL-101 (%I0.4)?
8. **D8 Paradas sem código no contrato** (instrumento PA ruim, conflito de malhas, timeout de etapa): criar códigos
   12+ em `codigos.ts` (decisão 9) ou deixar só no `Motivo_Parada` do BluePlant/IHM?
9. **D9 Reação a alarme/emergência:** pausar e esperar o operador retomar ou abortar (proposta), ou abortar a OP
   automaticamente? Retomar sozinho quando o alarme some?
10. **D10 Aguardar e devolver:** espera fixa (10 s) ou confirmação do operador antes de esvaziar o TQ-02? Publicar a
    OP concluída no fim da devolução (como o simulador, proposta) ou no fim da transferência?
11. **D11 Manual no meio da OP:** pausar (proposta) ou abortar? Seletoras S1–S4 ignoradas em automático, ok?
12. **D12 OP abortada:** a água que ficou no TQ-02 é drenada pelo operador (proposta) ou a sequência drena sozinha?
13. **D13 Queda de energia:** publicar a OP perdida como abortada no arranque (proposta, com Retain) ou deixar o
    registro manual no MES?
14. **D14 BluePlant [DECIDIDA 2026-12-05: último comando vale, "Somente local" em DB_IHM.Cmd, na queda só descarta os pulsos, vida 1 s / limite 5 s]:** "último comando vale" + botão "Somente local" na IHM, ok? Na queda do BluePlant, desligar o
    que ele ligou (proposta) ou só descartar os pulsos? Vida a cada 1 s e tempo-limite de 5 s, ok?
15. **D15 MB_Simulador [FEITO 2026-12-05: DB41 + FC13]:** o DB `MB_Simulador` (de onde o MES lê TIT-104, LIT-101, PIT-103, FIT-102 ao vivo) não existe
    no PLC_1. Sem ele a tela Bancada do MES fica sem esses valores. Criar nesta mesma fase?
16. **D16 Resfriar:** a FV-105 manda a água do TQ-01 pelo trocador para o **reservatório**, então resfriar exige a B1
    repondo o TQ-01 (proposta). Confere?
17. **D17 Potência do resistor:** o projeto elétrico diz TZ-104 = **1000 W**; a estimativa do MES (`ciclo.ts`, decisão
    10) usa ≈ 3 kW (1,4 s/°C/L). Com 1 kW seria ≈ 4,2 s/°C/L. Atualizar já ou só depois de medir?
18. **D18 Setpoints das malhas [FEITO 2026-12-05]** (achado da seção 5): confirmar que os `SP_*` devem vir de `DB_IHM.SP` fora da OP.
19. **D19 Números [usados 2026-12-05: DB30, DB40 MES, DB41 MB_Simulador, FC11, FC12, FC13; DB31/DB32/FB3 reservados]:** DB30 `DB_BluePlant`, DB31 `DB_Sequencia_OP`, DB32 `DB_OP`, DB40 `MES`, FB3, FC11, FC12. Ok?
20. **D20 Malhas em automático:** os ganhos do `PID_PRESSAO`, `PID_TEMPERATURA` e `PID_Valvula` são da máquina
    antiga; a sequência depende deles estarem sintonizados (auto-tune antes da prova).
