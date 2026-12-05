# Leitura do medidor PM5340 por Modbus TCP (S7-1200)

Bloco `FB_PM5340_MODBUS` em SCL. Ele lê o medidor Schneider PowerLogic PM5340 (IP 10.0.100.22, porta 502) a partir da CPU 1215C DC/DC/DC FW V4.7 (IP 10.0.100.20), no TIA Portal V21.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `FB_PM5340_MODBUS.scl` | FC `FC_PM5340_Palavras_Real`, FC `FC_PM5340_Decodifica_FP` e o FB `FB_PM5340_MODBUS` (todos com acesso otimizado) |
| `DB_PM5340.db` | DB de instância `DB_PM5340` |
| `Exemplo_Chamada_OB1.scl` | Trecho de chamada para colar no OB1 |

Como importar: Fontes externas > Adicionar arquivo novo externo > `FB_PM5340_MODBUS.scl` > Gerar blocos a partir da fonte. Depois faça o mesmo com `DB_PM5340.db`, ou arraste o FB para o OB1 e deixe o TIA criar o DB. Por fim, compile.

## Fonte dos registradores

Lista oficial da Schneider: **"PM51xx_PM53xx_PMC Register List_v2011_v2021_R01.xls"**, publicada no FAQ FA234017:
<https://www.se.com/us/en/faqs/FA234017/>. Link direto do arquivo:
<https://se.my.site.com/ckmContent/sfc/servlet.shepherd/document/download/069Kj00000TH2LXIA1>.
Todos os registradores abaixo estão marcados como "Y" na coluna PM5340_41 da lista.

| Registrador Schneider (base 1) | Endereço Modbus no telegrama (N-1) | `MB_DATA_ADDR` (MB_MODE 0) | Grandeza | Tipo | Unidade | Saída do FB |
|---|---|---|---|---|---|---|
| 3000 | 2999 | 43000 | Current A | FLOAT32 | A | `I1_A` |
| 3010 | 3009 | 43010 | Current Avg | FLOAT32 | A | `I_Med_A` |
| 3020 | 3019 | 43020 | Voltage A-B | FLOAT32 | V | (fica no buffer, não vai para saída) |
| 3026 | 3025 | 43026 | Voltage L-L Avg | FLOAT32 | V | `V_LL_Med_V` |
| 3028 | 3027 | 43028 | Voltage A-N | FLOAT32 | V | `V_AN_V` |
| 3036 | 3035 | 43036 | Voltage L-N Avg | FLOAT32 | V | `V_LN_Med_V` |
| 3060 | 3059 | 43060 | Active Power Total | FLOAT32 | kW | `P_kW` |
| 3068 | 3067 | 43068 | Reactive Power Total | FLOAT32 | kVAR | `Q_kVAR` |
| 3076 | 3075 | 43076 | Apparent Power Total | FLOAT32 | kVA | `S_kVA` |
| 3084 | 3083 | 43084 | Power Factor Total | 4Q_FP_PF | – | `FP`, `FP_Capacitivo` |
| 3110 | 3109 | 43110 | Frequency | FLOAT32 | Hz | `Freq_Hz` |
| 2700 | 2699 | 42700 | Active Energy Delivered (Into Load) | FLOAT32 | kWh | `Energia_kWh` |

Cada FLOAT32 ocupa 2 registradores, com a palavra alta primeiro.

Sobre a energia: a lista também traz o registrador 3204, "Active Energy Delivered (Into Load)", só que em **INT64 e em Wh**. O FB usa o 2700, que é **FLOAT32 em kWh** e mais simples de converter. Como o FLOAT32 tem cerca de 7 dígitos significativos, a resolução cai quando o acumulado fica grande (acima de ~10 000 kWh a precisão já é de décimos). Numa bancada didática isso não é problema.

### Pedidos feitos pelo FB

São 3 pedidos, um de cada vez:

| Passo | Registradores | Quantidade | Observação |
|---|---|---|---|
| 10 | 3000–3093 | 94 | bloco contínuo; todos os registradores existem na lista |
| 20 | 3110–3111 | 2 | os registradores 3094–3109 não aparecem na lista, por isso o FB não os lê |
| 30 | 2700–2701 | 2 | energia em kWh |

### Endereçamento (o "menos um")

A Schneider numera os registradores a partir de **1**, mas o endereço que vai no telegrama Modbus começa em **0**, então o registrador N tem endereço N − 1. No `MB_CLIENT`, com `MB_MODE = 0`, o valor 40001 corresponde ao endereço 0 (função 03, holding register). Por isso:

`MB_DATA_ADDR = 40000 + registrador Schneider` → 43000 lê o registrador 3000, que tem endereço 2999.

Se preferir, dá para usar `MB_MODE = 103` (função 03 com endereço direto) e `MB_DATA_ADDR = 2999`, que dá o mesmo resultado. Se as leituras vierem "deslocadas" (por exemplo, a corrente aparecendo no lugar de outra grandeza ou valores absurdos), é sinal de que o endereço está errado por 1.

### Fator de potência (formato 4Q FP PF)

O fator de potência do PM5300 não vem como valor direto. Ele vem codificado num FLOAT32 de −2 a +2, conforme a aba "Data Types" da lista. A FC `FC_PM5340_Decodifica_FP` faz a conversão:

| Valor do registrador x | Quadrante | FP real | Tipo |
|---|---|---|---|
| 0 < x < 1 | Q1 | x | indutivo (atrasado) |
| 1 < x < 2 | Q4 | 2 − x | capacitivo (adiantado) |
| −1 < x < 0 | Q3 | x | indutivo |
| −2 < x < −1 | Q2 | −2 − x | capacitivo |
| x = ±1 | – | x | unitário |

O FP negativo indica potência ativa no sentido inverso.

### Valor "não disponível"

Quando uma grandeza não existe na ligação configurada, o medidor devolve `16#FFC0_0000` (NaN). Isso acontece, por exemplo, com as tensões fase-fase numa ligação monofásica F-N. A FC `FC_PM5340_Palavras_Real` troca qualquer NaN ou infinito por **0.0**.

## Premissas

- **Unit ID 255.** É fixo no PM5340 ligado direto na Ethernet e não pode ser alterado (FAQ Schneider FA341569: <https://www.se.com/us/en/faqs/FA341569/>). O FB grava `MB_UNIT_ID := 16#FF` na instância do `MB_CLIENT`.
- **Medição monofásica.** Pelo projeto elétrico, só a corrente I1 tem TC. Por isso as grandezas "média" e "total" devem bater com as da fase A. Mesmo assim, o FB lê as médias e os totais, como pedido.
- **Período.** `Periodo_ms = 1000` é o intervalo entre ciclos de leitura. Cada ciclo faz 3 pedidos.
- **Watchdog.** Se um passo passar de 10 s sem `DONE` nem `ERROR`, o FB volta ao passo 0 com `Status = 16#FFFF`. O tempo de resposta do `MB_CLIENT` (`RCV_TIMEOUT`) fica em 2 s.
- **Valores em caso de erro.** As saídas guardam a última leitura boa. Para saber se o valor está atualizado, confira `Comunicacao_OK`.
- **Habilita = FALSE** fecha a conexão TCP (`DISCONNECT`).
- **Interface_HW = 64.** É o valor típico do ID de hardware de "Local~PROFINET_interface_1". Confira em Variáveis do CLP > Constantes do sistema e ajuste na chamada, se for outro.
- **ID_Conexao = 1.** Não pode repetir em outro `MB_CLIENT`, `TSEND_C` ou `TRCV_C` da mesma CPU.

## Passos de teste

1. **Rede.** Do PC da bancada, rode `ping 10.0.100.22` (medidor) e `ping 10.0.100.20` (CLP). Confira no display do PM5340 (Maint > Setup > Comm > Ethernet) se o IP, a máscara e o Modbus TCP estão ativos.
2. **(Opcional) Teste fora do CLP.** Use um cliente Modbus TCP no PC (Modbus Poll, QModMaster etc.) com IP 10.0.100.22, porta 502, unit ID 255, função 03, endereço 2999 e quantidade 2, em formato Float "big-endian" (ABCD). O resultado deve ser a corrente da fase A.
3. **Carregar o CLP.** Importe, compile e carregue o FB, as FCs, o DB e a chamada no OB1.
4. **Monitorar** o `DB_PM5340` online:
   - `Comunicacao_OK` deve ficar TRUE em até ~2 s, com `Erro = FALSE` e `Status = 16#0000`;
   - se `Erro = TRUE`, anote `Status`. `16#80C8` costuma indicar que o medidor não respondeu no tempo (IP, porta, cabo, unit ID). Os códigos `16#838x` são exceções Modbus devolvidas pelo medidor, em geral endereço ou quantidade inválidos. Consulte a ajuda do `MB_CLIENT` no TIA para o significado exato. `16#FFFF` é o watchdog do próprio FB.
5. **Comparar com o display.** Com carga ligada, compare `I1_A`, `V_AN_V`, `P_kW`, `FP` e `Freq_Hz` com a tela do medidor. Os valores devem coincidir, a menos da atualização de ~1 s. A `Energia_kWh` deve bater com o "Energy > Wh/kWh Del" do display.
6. **Teste de falha.** Desconecte o cabo do medidor. `Comunicacao_OK` deve cair e `Erro` deve subir. Ao reconectar, a leitura deve voltar sozinha.
