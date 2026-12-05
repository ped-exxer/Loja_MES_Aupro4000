# Análise do programa do PLC_1 e da HMI_1 (AUPRO4000_V21) frente ao hardware novo

Exportado em 03/12/2026 por Openness (somente leitura), do projeto aberto
`D:\PRODUTOS\AUPRO4000\Programas Maicon\AUPRO4000_V21\AUPRO4000_V21.ap21`.

Arquivos desta pasta:

- `blocks/*.xml`: os 11 blocos em SimaticML; `blocks_txt/*.txt`: os mesmos, legíveis (redes LAD com operandos).
- `sources/*.db`: fontes externas dos 5 DBs globais. Os FCs/OBs são LAD, então não têm fonte SCL (só XML).
- `plc_tags.tsv` (nome, tipo, endereço, comentário), `tags/Default tag table.xml`, `misc/watch_Watch table_1.xml`.
- `hw_addresses.txt`: endereços I/Q de todos os módulos; `hmi/`: o que a HMI_1 tem.
- Nenhum bloco é protegido (know-how). Não há tipos de dados (UDT) nem constantes de usuário.
- Os 6 objetos tecnológicos PID não exportaram (o Openness recusa `Export` em DB de objeto tecnológico); só os nomes.

## 1. Estrutura do programa

Tudo em LAD, sem FB próprio. Nenhum endereço absoluto dentro dos blocos: tudo passa pela tabela de tags.

| Bloco | O que faz |
|---|---|
| OB1 Main | Chama, nesta ordem: FC6 `FC CMD PROC`, FC5 `FC ACIONAMENTOS`, FC2 `FC CONV ENT`, FC1 `FC CONV SAI ANALOG`. Rede 5 vazia. |
| OB30 Cyclic interrupt (100 ms) | 5 malhas PID (abaixo). |
| FC6 CMD PROC | Modo AUT/MAN do fluxo (pelos bytes `HAB CTL *` do `DB COMANDOS IHM`) e corte dos `HAB *` em emergência / LSH101 / falta de LSL105 / PSH103 e (temperatura) emergência / falta de LSL104 / TSH104. |
| FC5 ACIONAMENTOS | Saídas digitais: marcha do inversor FY102 (`%Q0.0`), resistor TZ104 (`%Q0.1`), solenoide VY01 (`%Q0.2`), bomba B2 (`%Q0.3`), sinaleiros (`%Q0.5`–`%Q1.0`); status e setpoint da VVP10. |
| FC2 CONV ENT | Nível: `NIVEL_TANQUE = NIVEL_REAL − 270`, `NIVEL_LITROS = NIVEL_TANQUE × 0,046913`. Temperatura: `EA TT104` (`%IW64`, entrada analógica da CPU) normalizada 5528..27648 → 0..100 °C em `PV_Temp`. |
| FC1 CONV SAI ANALOG | Velocidade da bomba: `POT_BOMBA` (0–100 %) → `SA FY102` (`%QW64`, saída analógica da CPU, 0..27648), ou 27648 fixo em manual. Potência do resistor: `POT_AQUECEDOR` → `SA TZ104` (`%QW66`), ou 27648 em manual. Também copia valores para o `DB ESPELHAMENTOS`, que ninguém lê. |

Malhas no OB30 (instâncias de objeto tecnológico):

| Rede | Habilitação | Instrução / DB | Entrada (PV) | Setpoint | Saída |
|---|---|---|---|---|---|
| 1 | `Hab_PID_Temp` | PID_Temp / `PID_TEMPERATURA` (DB6) | `PV_Temp` (de `%IW64`) | `SP_Temp` | `POT_AQUECEDOR` (OutputHeat) |
| 2 | `Hab_PID_Nivel` e não Pressão/Vazão | PID_Compact / `PID_NIVEL` (DB7) | `NIVEL_LITROS` | `SP_Nivel` | `POT_BOMBA` |
| 3 | `Hab_PID_Vazao` e não Nível/Pressão | PID_Compact / `PID_VAZÃO` (DB5) | `VAZAO_REAL` | `SP_Vazao` | `POT_BOMBA` |
| 4 | `Hab_PID_Pressao` e não Nível/Vazão | PID_Compact / `PID_PRESSAO` (DB10) | `PRESSAO_REAL` | `SP_Pressao` | `POT_BOMBA` |
| 5 | `Hab_PID_Valvula` | PID_Compact / `PID_Valvula` (DB11) | `VAZAO_REAL` | `SP_Vazao` | `MV_Valvula` |

`PID_VAZAO` (DB8, sem til) existe mas não é chamado: duplicata órfã de `PID_VAZÃO`.

Quem comanda: as habilitações e setpoints (`Sup_Hab_*`, `Hab_PID_*`, `SP_*`, `%M46.x`, `%M47.0`, `%M14.0`, `%MD50`..)
não são escritos por nenhum bloco. Eram escritos de fora (supervisório / IHM antiga por PUT/GET). O `DB COMANDOS IHM`
só é zerado pelo programa; também era escrito de fora. Os DBs `ESPELHAMENTOS`, `AUX GERAL` (OUT CTL *), `PARAMETROS`
(ganhos/escalas) e `PULSO` são restos: escritos e nunca usados, ou nunca escritos.

## 2. Endereços de E/S

Hardware atual (de `hw_addresses.txt`): DI `%I0.0`–`%I1.5`, DQ `%Q0.0`–`%Q1.1`, AI `%IW64`/`%IW66`, AQ `%QW64`/`%QW66`
(da CPU 1215C); Profibus:

| Escravo (DP) | Entradas | Saídas |
|---|---|---|
| VPT10_VAZAO (12) | IB69–73 (Real + status) | — |
| VPT11_PRESSAO (10) | IB74–78 | — |
| VPT11_NIVEL (11) | IB79–83 | — |
| VVP10_VALVULA (14) | IB84–88 READBACK (Real + status), IB89–90 POS_D | QB68–72 SP (Real + status) |
| VTT10_TEMPERATURA (13) | IB91–95 (Real + status) | — |
| FY102 G120 (3), telegrama 1 | IW96 ZSW1, IW98 NIST_A | QW73 STW1, QW75 NSOLL_A |
| FY105 G120 (4), telegrama 1 | IW100 ZSW1, IW102 NIST_A | QW77 STW1, QW79 NSOLL_A |

Tags com endereço e situação:

| Tag | Endereço | Usado em | Situação |
|---|---|---|---|
| `VAZAO_REAL` | %ID69 | OB30 (PID vazão e válvula) | OK (VPT10). Status IB73 não é lido. |
| `PRESSAO_REAL` | %ID74 | OB30 | OK (VPT11_PRESSAO). Status IB78 não é lido. |
| `NIVEL_REAL` | %ID79 | FC2 | OK (VPT11_NIVEL). Status IB83 não é lido. Offset −270 e fator 0,046913 L/unidade vêm da máquina antiga: conferir. |
| `POS_REAL_VALV` | %ID84 | nenhum bloco (só watch table) | OK no HW, sem uso. POS_D (IB89–90) sem tag. |
| `SP_POS_VALV` | %QD68 | FC5 | OK (SP da VVP10). |
| `STATUS_VALV` | %QB72 | FC5 | OK (status do SP; recebe 16#80 e nunca volta a 0). |
| `EA TT104` | %IW64 | FC2 → `PV_Temp` | **Máquina antiga**: temperatura por entrada analógica 4–20 mA. Agora vem do VTT10 em %ID91 (Real, °C) + status %IB95, que **não tem tag** e não é lido. |
| `SA FY102` | %QW64 | FC1 | **Máquina antiga**: referência de velocidade analógica do inversor. O FY102 agora recebe a referência pelo Profibus (QW75). |
| `SD FY102` | %Q0.0 | FC5 | Marcha por contato. No G120 em DP, a marcha é o STW1 (QW73); a saída só serve se estiver ligada a uma DI do inversor (conferir na elétrica). Folha 4: "liga B1 pelo inversor". |
| `SD VEL FIX FY102` | %Q0.4 | nenhum | Folha 4: liga a B1 a 60 Hz direto na rede (bypass). Sem lógica. |
| `ED FL INV FY102` / `ED FL INV B2` | %I1.2 / %I1.3 | nenhum | Falhas por contato (folha 4: falha B1 / falha M1). Com DP, a falha vem também no ZSW1 bit 3. |
| `SD B2`, `ED CM LG B2`, `Sup_Hab_Bomba2` | %Q0.3, %I0.1, %M46.1 | FC5 | "Bomba de arrefecimento B2" da máquina antiga. Nesta bancada: folha 4 / simulador tratam %Q0.3 como "liga arrefecimento" (permissão da FV-105); o arrefecimento real é o ventilador M1 no **FY105**, que o programa não conhece. |
| `SA TZ104` | %QW66 | FC1 | Saída analógica para o TY-104. Válido se o SSR continuar na AQ da CPU (pendência: projetista fala em DP). |
| `ED RESERVA 2` | %I1.5 | nenhum | Folha 4: FSL-102 (fluxostato da B1). Sem uso. |
| `ED LSL101` | %I0.4 | nenhum | Sem uso. |
| Demais DI/DQ | %I0.0–%I1.4, %Q0.1–%Q1.0 | FC5/FC6 | Batem com a folha 4. |

Sobreposições: nenhuma tag antiga cai em IB91–95, IW96–103 ou QW73–80; não há conflito com os escravos novos. A
watch table tem uma linha com `%QD72` absoluto (sobrepõe QB72 status da VVP10 e QB73–75 = STW1 do FY102 e metade do
NSOLL): apagar essa linha antes de usar "modify" nela.

## 3. Como o programa antigo tratava cada equipamento

- **Inversores**: só o FY102, por fio: marcha em `%Q0.0` e velocidade analógica em `%QW64` (0..27648 = 0..100 %
  de `POT_BOMBA`). Nada de telegrama, nada de leitura de estado/velocidade. FY105 não existe no programa.
- **Vivace (VPT10/VPT11)**: lê só o Real (já em unidade de engenharia, configurada no transmissor); o byte de status
  PA (bom ≥ 16#80) é ignorado. Nível convertido em litros por offset/fator; vazão e pressão usadas diretas.
- **VTT10**: não existia; a temperatura vinha da AI da CPU.
- **VVP10 (eSP + RB + POS_D)**: `SP_POS_VALV` (QD68) recebe `MV_Valvula` **só** com `Sup_Hab_Valvula`; com
  `Hab_PID_Valvula` sem `Sup_Hab_Valvula` o setpoint fica congelado no último valor (erro do programa antigo). Status
  QB72 = 16#80 fixo ao habilitar. O readback (`POS_REAL_VALV`) não é usado.
- **Modbus (MB_CLIENT para o PM5300) e IO-Link**: não há nada no programa. Também não existem o DB `MES` nem o DB
  `MB_Simulador` que a Loja/MES espera (`docs/programa-clp.md`, `docs/instrumentos-notas.md`).

## 4. HMI_1 (KTP700 Basic)

O Openness exportou a HMI: ela está **vazia**. Só `Screen_1` sem objetos, tabela de tags padrão com 0 tags e
**nenhuma conexão** com o PLC_1. Não há nada para quebrar; a IHM terá de ser feita do zero (com a conexão HMI_1 ↔
PLC_1 em PN/IE_1). Alarmes HMI (classic) não têm API de exportação no Openness; como não há tags, também não há
alarmes de bit.

O que a máquina antiga usava como "IHM" escrevia direto nas memórias (`Sup_Hab_*`, `Hab_PID_*`, `SP_*`) e no
`DB COMANDOS IHM`; são esses os tags a ligar na IHM nova.

## 5. Adaptações propostas

Tags novas (tabela padrão; memórias livres a partir de %MD92):

| Tag | Tipo | Endereço |
|---|---|---|
| `TEMP_REAL` | Real | %ID91 |
| `TEMP_STATUS` / `VAZAO_STATUS` / `PRESSAO_STATUS` / `NIVEL_STATUS` / `VALV_RB_STATUS` | Byte | %IB95 / %IB73 / %IB78 / %IB83 / %IB88 |
| `POS_D_VALV` | Word | %IW89 |
| `FY102_ZSW1` / `FY102_NIST` | Word / Int | %IW96 / %IW98 |
| `FY102_STW1` / `FY102_NSOLL` | Word / Int | %QW73 / %QW75 |
| `FY105_ZSW1` / `FY105_NIST` | Word / Int | %IW100 / %IW102 |
| `FY105_STW1` / `FY105_NSOLL` | Word / Int | %QW77 / %QW79 |
| `SP_FY102_PCT`, `SP_FY105_PCT` | Real | %MD92, %MD96 |

Por bloco:

1. **FB novo `FB G120 TLG1`** (LAD ou SCL, com instâncias `DB FY102` e `DB FY105`). Entradas: `Run`, `Ack`,
   `SpeedPct` (Real, %), `ZSW1`, `NIST`; saídas: `STW1`, `NSOLL`, `Pronto` (ZSW1.0), `EmOperacao` (ZSW1.2),
   `Falha` (ZSW1.3), `Alarme` (ZSW1.7), `VelocPct` (NIST × 100 / 16384). Lógica: `STW1 = 16#047F` com Run,
   `16#047E` sem Run, bit 7 (16#0080) por pulso em `Ack`; `NSOLL = SpeedPct × 16384 / 100` (16#4000 = 100 % de
   p2000; limitar 0..16384). No inversor: p0922 = 1 e endereço DP (p0918) 3 / 4. (Se a biblioteca
   `DriveLib_S7_1200_1500` estiver disponível, o `SINA_SPEED` faz o mesmo.)
2. **OB1**: usar a rede 5 (hoje vazia) e uma rede 6 para chamar o FB duas vezes, **depois** do FC1 (que calcula a
   velocidade): FY102 com `Run := "SD FY102"`, `SpeedPct := "SP_FY102_PCT"`, `ZSW1/NIST/STW1/NSOLL` = tags do FY102;
   FY105 com `Run := "SD B2"` (renomear para `SD M1 FY105`, ver pendência), `SpeedPct := "SP_FY105_PCT"`.
3. **FC1**: rede 3 trocar a saída `"SA FY102"` (Scale_X 0..27648) por um MOVE de `POT_BOMBA` para `SP_FY102_PCT`;
   rede 4 (manual 100 %) mover `100.0` para `SP_FY102_PCT` em vez de 27648 para `SA FY102`. Excluir/arquivar a tag
   `SA FY102` (%QW64) se a AQ0 não estiver mais ligada. Rede 1 (`DB ESPELHAMENTOS`) pode ser removida.
4. **FC2**: rede 3 trocar Normalize/Scale_X de `EA TT104` por MOVE `TEMP_REAL` → `PV_Temp` (o VTT10 já dá °C).
   Habilitar o PID só com `TEMP_STATUS` ≥ 16#80; idem para nível/vazão/pressão com os respectivos status (bloquear
   `Hab_PID_*` ou levar o PID a manual se o status for ruim).
5. **FC5**: rede 1 continua gerando a marcha (`SD FY102`), que agora vira `Run` do FB; manter `%Q0.0` só se a elétrica
   ligar essa saída a uma DI do G120. Rede 5 (sinaleiro H1) passar a usar `EmOperacao` do `DB FY102`. Acrescentar as
   falhas do ZSW1 nas condições de corte do FC6 (rede 2) junto com `ED FL INV FY102` / `ED FL INV B2`.
   Redes 10/11: corrigir para `SP_POS_VALV := MV_Valvula` quando `Hab_PID_Valvula` **ou** `Sup_Hab_Valvula` (hoje só
   com `Sup_Hab_Valvula`).
6. **OB30**: sem mudança de estrutura. Apagar o TO órfão `PID_VAZAO` (DB8). Reajustar os PIDs (os ganhos eram da
   máquina antiga; os ganhos em `DB PARAMETROS` não são usados pelos PID_Compact).
7. **FY105 / M1**: o programa antigo não tem controle de arrefecimento. Mínimo: ligar o M1 com o mesmo comando de
   `SD B2` e velocidade fixa (`SP_FY105_PCT` = 100) ou por parâmetro da IHM. O previsto na Loja/MES
   (`docs/programa-clp.md` 4.2) é resfriar com FV-105 aberta + M1.
8. **HMI_1**: criar a conexão HMI_1 ↔ PLC_1 (S7 PN, 10.0.100.21 → 10.0.100.20) e as telas com: `Sup_Hab_Bomba1/2`,
   `Sup_Hab_Aquecedor`, `Sup_Hab_Valvula`, `Sup_Hab_Solenoide`, `Hab_PID_*`, `SP_*` (entrada), `PV_Temp`,
   `NIVEL_LITROS`, `VAZAO_REAL`, `PRESSAO_REAL`, `POS_REAL_VALV`, `POT_BOMBA`, `POT_AQUECEDOR`, `MV_Valvula`, o
   estado/velocidade/falha dos dois G120 (do `DB FY102`/`DB FY105`, que precisam ficar visíveis à HMI) e os
   `ED *` de segurança como alarmes de bit (emergência, LSH101, LSL104/105, PSH103, TSH104, falhas dos inversores).
9. **Integração Loja/MES** (fora do programa antigo): importar `docs/clp/MES.db`, criar o `MB_Simulador`, habilitar
   PUT/GET na CPU; IO-Link (-A2) e PM5300 (Modbus TCP) ainda nem estão na configuração de hardware.

Pendências para o usuário/elétrica:

- `%Q0.0`/`%Q0.4` ainda estão ligados ao FY102 (DI de marcha / bypass 60 Hz)? `%QW64` ainda tem cabo?
- `%Q0.3` / `%I0.1` / `%I1.3`: são do M1/FY105 ("arrefecimento") ou de outra carga? Define o `Run` do FY105.
- TY-104 (resistor) continua na AQ `%QW66`?
- O nível usa `VPT11_NIVEL` (VIPI10F6 = VPT11-P) e a vazão `VPT10_VAZAO`; as notas internas dizem LIT-101 = VPT10.
  Conferir qual transmissor está em cada malha e as unidades configuradas (offset −270 / fator 0,046913 do nível).
