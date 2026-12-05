# Manual da aplicação: Loja, MES e programa do CLP da AUPRO4000

Para o professor e os alunos de automação que usam a bancada AUPRO4000, e para quem programa o CLP. Explica como
funcionam os três níveis da aplicação: a **Loja** (o ERP, onde o cliente compra), o **MES** (que organiza a produção e
entrega ao CLP um pedido por vez) e o **programa do CLP** S7-1200 da bancada. Mostra como eles conversam entre si,
com os endereços usados em cada ligação, e diz com franqueza o que já funciona e o que ainda está para ser feito.

A instalação está no [Guia de instalação](instalacao.md) e o roteiro de uma aula no [Guia da aula](guia-aula.md). Os
sensores e atuadores estão no [Manual dos instrumentos](instrumentos.md).

## Sumário

- [Visão geral](#visão-geral)
- [Instalação em resumo](#instalação-em-resumo)
- [A Loja (ERP)](#a-loja-erp)
- [O MES](#o-mes)
- [Comunicação entre a Loja e o MES](#comunicação-entre-a-loja-e-o-mes)
- [Comunicação entre o MES e o CLP](#comunicação-entre-o-mes-e-o-clp)
- [O programa do CLP](#o-programa-do-clp)
- [Fontes](#fontes)
- [Pendências](#pendências)

## Visão geral

### Os três níveis

A aplicação fecha, numa aula, o caminho de uma indústria 4.0 pelos níveis da norma ISA-95. O "produto" é uma
**batelada** de água aquecida: o cliente escolhe o volume e a temperatura, a bancada prepara a água no TQ-01 (10 L,
fechado, pressurizado e aquecido) e a transfere para o TQ-02 (25 L, aberto). Não há pagamento real nem entrega física.

| Nível | Sistema | O que faz |
|---|---|---|
| 4 (ERP) | **Loja** | Vitrine, pedidos, faturas, catálogo, certificado. Cada unidade vendida vira uma ordem de produção (OP) no MES |
| 3 (MES) | **MES** | Fila de OPs e sequenciamento, entrega ao CLP um pedido por vez, coleta dos resultados, inspeção automática, paradas, rastreabilidade, OEE |
| 2 (supervisão) | **Supervisório BlueplantX** | SCADA da bancada: sinóptico, malhas PID, comandos, tendências e alarmes de processo. Fica fora desta aplicação, com conexão S7 própria no DB30 `DB_BluePlant` |
| 1 (controle) | **CLP S7-1200** | Conduz a bancada: bomba, aquecedor, válvulas, malhas PID, intertravamentos, IHM |

Uma regra vale para o projeto inteiro: **o MES não comanda a bancada**. Ele não dá partida, não para e não aborta.
Ele só deixa disponível, numa área de memória do CLP, o próximo pedido da fila. Quando pegar esse pedido, como
conduzir a batelada e o que fazer num alarme são decisões do programa do CLP.

Outra divide o trabalho entre os níveis 3 e 2: **o MES vê a OP; o supervisório vê o processo**. A tela Bancada do MES
mostra só o progresso da OP (temperatura no TQ-01 e nível no TQ-02 contra a meta da receita); pressão, vazão,
malhas, tendências e alarmes de processo ficam no supervisório BlueplantX. O supervisório tem um DB só seu no CLP, o
**DB30 `DB_BluePlant`** (S7 direto, sem acesso otimizado): lê nos bytes 0–255 e escreve só nos bytes 256–319. Nunca
escreve no DB `MES` nem no `MB_Simulador`.

### Os quatro serviços

Tudo roda num PC da escola, offline, como **serviços do Windows** (instalação padrão, sem Docker): sobem sozinhos
com o Windows, voltam sozinhos se caírem e gravam logs em `C:\ProgramData\AUPRO4000\logs`. Uma instalação atende
uma bancada. O Docker Compose continua como alternativa, com os mesmos quatro papéis em contêineres (`loja`, `mes`,
`gateway`, `banco` com MySQL 8.4).

| Serviço do Windows | Porta no PC | O que é |
|---|---|---|
| `AUPRO4000-Loja` | 8080 (rede) | API do ERP e tela da Loja, num processo Node 24 |
| `AUPRO4000-MES` | 8081 (rede) | API do MES e tela do MES, num processo Node 24 |
| `AUPRO4000-Gateway` | 4000, só em 127.0.0.1 | O caminho do MES até o CLP. Tem um driver por "fábrica": simulado ou S7 |
| `AUPRO4000-MariaDB` | 3306, só em 127.0.0.1 | Um MariaDB com duas bases, `loja` e `mes`, cada uma com o seu usuário |

O programa fica em `C:\Program Files\AUPRO4000`; o banco, a configuração (portas e senhas), os logs e os backups,
em `C:\ProgramData\AUPRO4000`.

### Quem fala com quem

```
 navegadores ──HTTP──▶ loja :8080 ──HTTP (contrato /api/ordens/*)──▶ mes :8081
                           │                                            │    │
                           ▼                                            ▼    │ HTTP
                     base "loja" ◀─── banco (MariaDB) ───▶ base "mes"       │
                                                                             ▼
                                                                       gateway :4000
                                                                             │ S7 PUT/GET
                                                                             │ ISO-on-TCP, porta 102
                                                                             ▼
                                                     CLP S7-1200 (DB MES e DB MB_Simulador)
                                                                             ▲
                                              supervisório BlueplantX ─S7 própria (DB30 DB_BluePlant)
```

- A Loja fala **só com o MES**, por HTTP. Nunca com o gateway nem com a base do MES.
- O MES **não conhece a Loja**: não a chama. É a Loja que pergunta ao MES o que mudou (feed de mudanças).
- O MES fala com o CLP **só pelo gateway**, e **só o MES** fala com o gateway.
- O supervisório BlueplantX tem a sua **própria conexão S7** com a CPU (o S7-1200 aceita várias), no DB30
  `DB_BluePlant`. Não passa pelo gateway e nunca escreve no DB `MES` nem no `MB_Simulador`.
- Cada tela recebe avisos do seu próprio sistema por SSE (`/api/eventos`) e busca o resto pela API.

### O que já funciona e o que falta

Regra:

O MES já vem ligado à CPU da bancada (fábrica "Bancada (S7)", 10.0.100.20): o PLC_1 tem o DB `MES` (DB40) e o DB
`MB_Simulador` (DB41) com o PUT/GET liberado, e o MES lê os dois (estado, alarme, vida do CLP, variáveis de processo).
O que falta é do programa do CLP: a sequência da batelada e o aperto de mão com o MES. Até lá, o CLP **não pega**
pedidos: o MES escreve o pedido na área de escrita do DB `MES`, mas a OP não passa de "enviada".

| Parte | Situação |
|---|---|
| Loja, MES, contrato entre eles, sequenciamento, qualidade, OEE | Funcionando, testados com o simulador (teste de ponta a ponta) |
| Driver **S7** do gateway (biblioteca `nodes7`) | A fábrica padrão: conecta à CPU da bancada (10.0.100.20), acha os DBs 40 e 41 pela assinatura e lê o DB `MES` e o `MB_Simulador`. Também testado contra um servidor S7 de teste |
| Driver **simulado** do gateway (imita o programa do CLP) | Funcionando: selecionável na Configuração do MES para a aula sem bancada |
| Layout do DB `MES` e fonte para o TIA (`docs/clp/MES.db`) | Pronto, gerado do contrato |
| Programa do CLP da bancada (comandos, intertravamentos, PIDs, inversores, IHM, medidor de energia) | Escrito e compilado no projeto TIA; operação pela IHM. Em comissionamento (pendências no capítulo final) |
| No CLP: DB `MES` (DB40), DB `MB_Simulador` (DB41), PUT/GET | Carregados na CPU; o MES lê os dois |
| No CLP: sequência da batelada, aperto de mão | **Previsto, a implementar** (capítulo "O programa do CLP", seção "O que falta para ligar o CLP ao MES") |
| Simmaq 3DX como fábrica | Futuro, no projeto do Simmaq |

## Instalação em resumo

O detalhe está no [Guia de instalação](instalacao.md). No Windows, sem Docker:

1. No PC de desenvolvimento, `scripts\montar-pacote.ps1` gera o pacote offline
   (`dist\AUPRO4000-instalador-<versão>.zip`, uns 80 MB, com o Node 24, o MariaDB e o WinSW dentro).
2. No PC do equipamento (o PC da bancada, que roda tudo), extraia o zip e dê dois cliques no **`instalar.bat`**. Ele
   pede permissão de administrador uma vez, copia o programa para `C:\Program Files\AUPRO4000`, cria o banco (senhas
   geradas na hora), instala os quatro serviços, espera a Loja e o MES responderem, cria as regras de firewall
   **AUPRO4000-Loja** e **AUPRO4000-MES** (perfis Domínio, Privado e Público), instala o supervisório BlueplantX (se
   o BlueplantX 10.1 já estiver instalado; senão avisa, e basta rodar o `instalar.bat` de novo depois), cria na área
   de trabalho os atalhos **AUPRO4000 Loja**, **AUPRO4000 MES** e **AUPRO4000 Supervisório** e mostra os endereços na
   rede.
3. Os atalhos (ou o **`abrir.bat`**) abrem as telas; **`parar.bat`** para os serviços; **`backup.bat`** exporta as duas bases;
   **`desinstalar.bat`** remove os serviços e o programa (os dados ficam). Rodar o `instalar.bat` de um pacote novo
   atualiza, mantendo o banco e a configuração.

| Sistema | Neste PC | Nos outros computadores |
|---|---|---|
| Loja | `http://localhost:8080` | `http://<ip-do-pc>:8080` |
| MES | `http://localhost:8081` | `http://<ip-do-pc>:8081` |

Observações:

- Portas: `instalar.bat -PortaLoja <n> -PortaMes <n>` (ficam gravadas na configuração da instalação).
- As regras do firewall valem nos três perfis (Domínio, Privado e Público): a rede Wi-Fi da bancada fica como
  Pública no Windows, sem precisar mudar o perfil da rede.
- Outras opções do `instalar.bat`: `-SemSupervisorio` (só Loja, MES e banco), `-SoSupervisorio` (só o supervisório,
  num PC separado), `-SemAtalhos`, `-Docker` (o modo Docker Compose,
  na pasta do projeto), `-MigrarDoDocker` (traz os dados de uma instalação Docker), `-Restaurar <pasta>` (importa um
  backup), `-SemFirewall` e `-WhatIf` (só mostra o que faria).

## A Loja (ERP)

Endereço `http://<pc>:8080`. Menu: **Loja** (vitrine) · **Pedidos** · **Configuração**. Ninguém faz login: no pedido,
o cliente informa só o nome.

### Vitrine e pedido passo a passo

A vitrine mostra os produtos do catálogo à venda, com a previsão de entrega que o MES calcula ("Pronto por volta
de"). O pedido é montado em passos:

1. **Receitas prontas** (atalho): escolhe uma receita do catálogo e vai direto à quantidade.
2. **Volume** ("Quanta água?"): as opções das receitas ou **Outro valor**, de 2 a 20 L.
3. **Temperatura** ("Em que temperatura?"): as opções ou **Outro valor**, de 40 a 65 °C. Um valor fora das receitas
   vira o produto **Sob medida** (o cliente escolhe só volume e temperatura; vazão e pressão vêm do produto).
4. **Quantidade**: **Adicionar ao pedido**, até 10 unidades por pedido. Cada unidade é uma batelada e vira uma OP.
5. **Revisar**: dá para **Adicionar outro tipo**; em **Seu nome**, só o nome; **Confirmar pedido**. Não há pagamento.

Ao confirmar, a Loja grava o pedido numa transação que só termina depois que o MES emitiu as OPs. Se o MES não
responde, o pedido é recusado com uma mensagem clara e nada fica gravado pela metade. O carrinho, no topo, mostra as
unidades e abre a revisão.

### Acompanhamento

A página do pedido mostra cada item em **Na fila → Em produção → Inspeção → Aprovado**, com a posição na fila, a
previsão, a etapa da batelada (pressurizando, aquecendo, resfriando, envasando, aguardando, devolvendo) e a
temperatura e o volume **ao vivo**. A tela pergunta à Loja a cada 2 s, e a Loja pergunta o andamento ao MES.
Se a comunicação com o CLP cai, o item mostra "Comunicação perdida" no passo em que estava: **Na fila** se a OP
só estava disponível ao CLP (ele ainda não a tinha pegado), **Em produção** se o CLP já a tinha recebido.

### Pedidos e faturas

Menu **Pedidos** (o lado "vendas" do ERP):

- **Pedidos de venda**: cada pedido com os seus itens e o estado de cada OP. **Acompanhar** abre a página do pedido.
- **Cancelar item**: tira a OP da fila do MES. Se o CLP já está com ela disponível, o cancelamento fica pendente até
  o CLP confirmar que não a pegou.
- **Produzir de novo**: aparece no item reprovado, abortado ou recusado; emite uma OP nova que **substitui** a
  anterior (seção "Idempotência e `substitui`").
- **Faturas**: a fatura (fictícia, com o valor do catálogo) sai **só quando a batelada é aprovada**, uma por item.

### Certificado

**Ver certificado**, no item, abre o certificado da batelada: pedido × medido (volume e temperatura), tempos por
etapa, horários (pedido recebido, início e fim da produção), resultado da inspeção automática e a curva do processo.
**Imprimir / salvar em PDF** usa a impressão do navegador. Os dados vêm do dossiê da OP no MES.

### Catálogo

Em **Configuração → Catálogo**, o professor cadastra e edita os produtos: nome, descrição, preço, receita (volume,
temperatura, vazão de envase, pressão do TQ-01), tolerâncias da inspeção (ex.: ±2 °C e ±0,5 L), **Sob medida** e
**À venda**. Faixas aceitas, as mesmas que o MES e o CLP conferem:

| Atributo | Faixa |
|---|---|
| Volume no TQ-02 | 2 a 20 L |
| Temperatura do produto | 40 a 65 °C |
| Vazão de envase (FIC-102) | 1 a 6 L/min |
| Pressão de trabalho do TQ-01 (PIC-103) | 1,5 a 3 bar |

### Reiniciar a aula

**Configuração → Reiniciar a aula** é o botão do começo da aula. A Loja primeiro pede ao MES que apague as ordens e
os registros dele (`POST /api/admin/reiniciar` do MES) e marca o início da aula para o OEE; só se o MES responder, ela
apaga os pedidos, clientes e faturas dela. Se o MES não responder, nada é apagado. O catálogo e a configuração da
bancada ficam.

## O MES

Endereço `http://<pc>:8081`. Menu: **Fila** · **Bancada** · **Qualidade** · **Indicadores** · **Configuração**.

### Estados da OP

A OP nasce **na fila** só se a receita estiver dentro das faixas. Depois do envio ao CLP, os estados só mudam pelo que
o CLP informa (o MES não comanda a bancada):

```
 na fila ──enviar──▶ enviada ──CLP recebeu──▶ em produção ──CLP concluiu──▶ produzida
 produzida ──inspeção automática──▶ aprovada ou reprovada
 enviada ──CLP recusou──▶ recusada
 em produção ──CLP abortou──▶ abortada
 enviada ──retirar (o MES trocou o pedido antes do eco)──▶ na fila
 na fila ──cancelar──▶ cancelada
 enviada / em produção ──queda──▶ comunicação perdida ──volta──▶ estado anterior
```

| Estado | Quer dizer |
|---|---|
| Na fila | Esperando a vez. Pode ser reordenada ou cancelada |
| Enviada | Disponível ao CLP no DB `MES`; o CLP ainda não pegou. Só sai daqui pelo eco do CLP (ou retirada) |
| Em produção | O CLP pegou e aceitou (eco com `Resultado` = 0) |
| Produzida | O CLP publicou a OP concluída; a inspeção automática vem em seguida |
| Aprovada / Reprovada | Resultado da inspeção. Só registro: não muda nada na bancada |
| Recusada | O CLP pegou e recusou (`Resultado` > 0). Final |
| Abortada | O CLP publicou a OP como abortada, ou alguém a registrou como abortada (detalhe da OP). Final |
| Cancelada | Cancelada na fila. Final |
| Comunicação perdida | O CLP parou de responder com a OP enviada ou em produção. Volta ao estado anterior quando a comunicação volta. **Queda de comunicação nunca conclui uma OP** |

Estados finais: aprovada, reprovada, recusada, abortada e cancelada.

### Fila e sequenciamento

**Fila** mostra a fila de produção na ordem em que vai para o CLP, com início e fim previstos de cada OP, e a OP em
produção. A ordem é automática (`sequenciarFila`, em `packages/dominio`):

1. **Fixadas pelo PCP** primeiro, na ordem que o PCP deu (**Fixar em 1º** / **Soltar**).
2. **Prazo em risco**: o MES simula a ordem por temperatura com o tempo de ciclo estimado de cada OP; a que
   terminaria depois do prazo menos uma margem (padrão 5 min, na Configuração) passa na frente, a mais apertada
   primeiro.
3. **O resto por temperatura crescente**, a partir da temperatura do reservatório (TE-105b, lida do CLP): primeiro as
   que estão na mesma temperatura ou acima dela, depois recomeça das mais frias. Aquecer pelo resistor é rápido;
   resfriar pelo trocador é bem mais lento. E a água quente que volta ao reservatório adianta a próxima batelada.
4. Desempate pelo **volume** (menor primeiro) e, por fim, pela ordem de chegada.

Acima da fila, a linha **Sequenciando a partir de X °C** mostra a temperatura do reservatório (TE-105b) que o
sequenciamento está usando agora. Sem essa leitura (CLP sem resposta ou campo ainda não escrito), a linha avisa que o
sequenciamento parte da temperatura da OP em produção ou da última batelada.

Só se reordena ou cancela o que o CLP **ainda não recebeu**. **Nova OP manual** cria uma OP sem pedido da Loja
(origem `manual`), para testar a bancada ou repor uma batelada.

A estimativa do tempo de ciclo usa valores provisórios (`packages/dominio/src/ciclo.ts`): 60 s para pressurizar,
1,4 s por °C e por litro para aquecer, 8 s por °C e por litro para resfriar, 240 s para devolver, TQ-01 de 10 L
(pedido maior sai em rodadas: 15 L = 10 + 5). Precisam ser medidos na bancada.

### Bancada

**Bancada** é o painel da produção, do ponto de vista da OP (o processo em detalhe é do supervisório):

- Estado da comunicação: **Gateway conectado** / **Sem conexão com o CLP**, **CLP respondendo** / **CLP não
  responde**.
- **Estado do CLP** (ocioso, em produção, parado, em falha), a OP em produção, a etapa e a **próxima disponível ao
  CLP**.
- **Alarme**: o intertravamento ativo publicado pelo CLP (tabela de códigos mais adiante).
- **Fila retida**: o CLP recusou o último pedido porque a bancada está em falha (`Resultado` = 6); o próximo pedido
  só é oferecido ao CLP quando a falha passar.
- **Progresso da OP**: dois indicadores ao vivo, **TIT-104** (temperatura no TQ-01) e **LIT-101** (nível no TQ-02),
  cada um com uma barra de 0 % a 100 % até a meta da receita da OP em produção. A temperatura conta a partir de
  onde a OP partiu (a primeira leitura gravada dela) e diz o sentido, **Aquecendo** ou **Resfriando**: numa OP que
  precisa resfriar, a barra começa vazia e enche à medida que a água esfria. Enquanto a temperatura de partida não é
  conhecida, o TIT-104 mostra só o valor e a meta, sem barra. O nível parte do TQ-02 vazio, então a barra é o nível
  sobre a meta. Sem OP em produção, mostram só o valor, sem meta.
  O MES guarda uma amostra a cada 2 s na OP em produção (curva no detalhe da OP e no certificado).
- A linha **Detalhes do processo** aponta o supervisório BlueplantX, onde ficam pressão, vazão, malhas PID,
  tendências e alarmes de processo.
- **Paradas**: escolher o **Motivo** e **Apontar parada**, depois **Encerrar parada**. Com um alarme ativo, o motivo
  já vem sugerido. O tempo parado entra nos indicadores.
- **Últimos eventos** do MES.

### Qualidade

A inspeção é **sempre automática**: quando a batelada termina, o MES compara o medido com a receita e aprova se o
desvio de volume e o de temperatura estão dentro da tolerância do produto; senão, reprova. Não há inspeção manual: a
tela **Qualidade** só mostra pedido, medido, desvio, tolerância e resultado de cada batelada.

### Indicadores (OEE)

**Indicadores** calcula, desde o início da aula (o "Reiniciar a aula"):

| Indicador | Cálculo |
|---|---|
| Disponibilidade | (tempo planejado − tempo parado) ÷ tempo planejado |
| Desempenho | soma dos tempos de ciclo ideais das bateladas ÷ tempo operando |
| Qualidade | aprovadas ÷ inspecionadas |
| **OEE** | disponibilidade × desempenho × qualidade |

Mostra também produzidas, aprovadas, reprovadas, abortadas, ciclo médio, lead time médio, entregues no prazo e tempo
parado. **Exportar relatório (CSV)** baixa o relatório da aula (abre no Excel).

### Detalhe da OP

Clicar no número de uma OP abre o detalhe: receita, batelada (medidos e tempos por etapa), curva do processo e a
**rastreabilidade** (todos os eventos da OP com horário: criada, disponível ao CLP, CLP recebeu, alarmes, concluiu,
inspeção). Se o CLP perdeu a batelada (reset da CPU, por exemplo), a OP ficaria em produção para sempre: com o CLP
respondendo e sem estar com ela, **Registrar como abortada** resolve. É só registro.

### Configuração da bancada

A tela mostra só o essencial: **Fábrica** e, na bancada, o **IP da CPU**.

| Campo | Para quê |
|---|---|
| **Fábrica** | **Bancada (S7)** (padrão) ou **Simulador** (aula sem a bancada) |
| **IP da CPU** | Endereço da CPU S7-1200 (padrão 10.0.100.20); só com a fábrica Bancada |

**Salvar** grava na base do MES e troca a conexão do gateway na hora. Na bancada, antes de gravar, o MES procura
sozinho os DBs pela assinatura na CPU e grava os números achados (na bancada: DB MES 40, DB MB_Simulador 41). Se não
achar o DB MES, salva o resto, deixa os números dos DBs como estavam e mostra o erro ("DB MES não encontrado na CPU
10.0.100.20: confira o IP, o PUT/GET e o download do programa"); se a CPU não responder, avisa da mesma forma.

A seção **Avançado** (fechada; toque no título para abrir) guarda o resto:

| Campo | Para quê |
|---|---|
| Rack, Slot | Da CPU S7-1200: padrão rack 0, slot 1 |
| Número do DB MES | O DB com a assinatura do contrato (seção "O DB MES"): padrão 40; o salvar acha sozinho |
| Número do DB MB_Simulador | De onde vêm as variáveis de processo ao vivo: padrão 41 (vazio = sem ele) |
| Velocidade do simulador | 1 a 1000 vezes mais rápido que a bancada (padrão 20; só com a fábrica Simulador) |
| Margem de prazo em risco (min) | Usada no sequenciamento (padrão 5) |

Também no **Avançado**: **Procurar DBs pela assinatura** (só procura e preenche os dois DBs, sem gravar) e
**Restaurar a conexão padrão** (põe a conexão de fábrica de volta no formulário; vale depois de **Salvar**). O quadro
**Gateway** mostra a conexão em uso ("CPU
10.0.100.20 · rack 0 · slot 1 · DB MES 40 · DB MB_Simulador 41") e tem de mostrar "Gateway conectado", "Assinatura
do DB MES conferida" e "CLP respondendo" (o contador de vida do CLP andando). Só com a fábrica Simulador em uso, o quadro **Simulador: falhas para a aula** (**Congelar o CLP**, **Simular alarme
(PSH-103)**, **Abortar a batelada**, **Voltar ao normal**) aparece entre o **Gateway** e o **Reiniciar o MES**.
**Reiniciar o MES** apaga só as ordens
e os registros do MES (os pedidos da Loja ficam sem produção); para recomeçar a aula inteira, use "Reiniciar a aula"
na Loja.

O padrão vale para a instalação nova; as variáveis `CLP_DRIVER`, `CLP_IP`, `CLP_RACK`, `CLP_SLOT`, `CLP_DB_MES` e
`CLP_DB_PROCESSO` do `.env` mudam esse padrão (ver `.env.example`). Numa instalação que já existia, o MES troca uma
vez só a configuração que ainda estava no padrão antigo (Simulador, 192.168.0.1, DB 1) para a da bancada; a que alguém
já configurou fica como está.

## Comunicação entre a Loja e o MES

### O contrato HTTP

A Loja chama o MES pela variável `MES_URL` (no Compose, `http://mes:8081`, pela rede interna). Os formatos estão em
`packages/dominio/src/integracao.ts` e as rotas em `apps/mes/api/integracao.ts`. Um ERP de verdade poderia falar com o
MES por este mesmo contrato.

| Método e caminho | Corpo / resposta | Para quê |
|---|---|---|
| `POST /api/ordens` | `{ ordens: [{ origem, receita, tolerancias, prazo?, autor?, substitui? }] }` → `201 { numeros }` (`200` se todas já existiam); `422` com os erros por campo; `409 ordem_ativa` | Emitir as OPs de um pedido, todas ou nenhuma (uma transação no MES) |
| `POST /api/ordens/:numero/cancelar` | → `{ resultado: 'cancelada' \| 'pendente' }`; `409` se não pode | Cancelar (na fila: na hora; disponível ao CLP: depois da retirada) |
| `POST /api/ordens/prazos` | `{ receitas }` → `{ prazos }` | Previsão de entrega de cada receita, somando a fila da frente |
| `GET /api/ordens/andamento?numeros=1,2` | → `[{ numero, estado, prazo, posicaoFila, fimEstimado, etapa, processo, batelada, recusa, antesDaQueda }]` | Acompanhamento; `etapa` e `processo` (ao vivo) só da OP em produção; `antesDaQueda` = em comunicação perdida, o estado de antes da queda (`enviada` fica na fila, `em_producao` em produção) |
| `GET /api/ordens/:numero` | → dossiê (`ordem, batelada, avaliacao, inspecao, leituras, eventos`) ou `404` | Certificado |
| `GET /api/ordens/mudancas?desde=<cursor>` | → `{ mudancas: [{ id, numero, origem, estado, horario }], ultimo }` | Feed de mudanças |
| `POST /api/admin/reiniciar` | → `{ ok }` | "Reiniciar a aula" |

### O feed de mudanças

O MES não chama a Loja. Cada mudança de estado de uma OP vira uma linha no feed do MES, com um `id` crescente. A Loja
consulta `GET /api/ordens/mudancas?desde=<último id>` **a cada 1 s** e guarda o último `id` na base dela (tabela
`erp_integracao`). Assim, se um dos dois reiniciar, nada se perde: ela continua de onde parou.

- O que a Loja faz com cada mudança é idempotente: batelada **aprovada** vira fatura (uma por item) e a vitrine é
  avisada.
- Se o cursor da Loja passar do `ultimo` do MES (a base do MES foi recriada), ela recomeça do zero.

### Idempotência pela origem e `substitui`

Cada OP tem uma **origem**: o item de quem emitiu (`loja:item:<id do item>`), ou `manual`.

- **Emitir de novo não duplica.** Se já existe OP daquela origem, o MES devolve o número dela em vez de criar outra.
  Por isso a Loja pode repetir a emissão quando a resposta se perde (a primeira tentativa e mais duas, com 0,3 s e
  1 s de espera).
- **Produzir de novo** um item: a Loja manda `substitui` = número da OP anterior. O MES só cria a nova se a anterior
  estiver num estado final; senão responde `409 ordem_ativa`. Uma origem nunca tem duas OPs ativas.
- Se a Loja desistiu de um pedido e o MES chegou a criar a OP, ela aparece no feed sem item na Loja, e a Loja a
  **cancela**. Uma OP nova que a Loja não chegou a anotar no item é **adotada**.
- OPs manuais (origem `manual`) são sempre novas.

### MES fora do ar

A Loja responde `503 { erro: 'mes_fora_do_ar' }` e a tela traduz. A vitrine abre sem os prazos, com um aviso; os
pedidos são recusados (nada fica gravado); a lista de pedidos aparece sem o andamento. Quando o MES volta, a Loja
retoma pelo feed.

## Comunicação entre o MES e o CLP

### O gateway e os drivers

O MES conversa com o gateway por HTTP simples (`GATEWAY_URL=http://gateway:4000`), **a cada 0,5 s**: lê o DB `MES`
decodificado (`GET /leitura`) e grava a área de escrita (`PUT /escrita`). Outras rotas: `GET /saude`,
`PUT /configuracao`, `POST /procurar-db` e, só no simulado, `POST /simulador/falha`. O gateway abre **uma** conexão com
a CPU, e só o MES a usa (o supervisório BlueplantX tem a sua própria).

Cada "fábrica" é um driver do gateway com a mesma interface (`apps/gateway/src/driver.ts`); o MES não sabe qual está do
outro lado.

| Driver | Quando usar | Situação |
|---|---|---|
| `s7` | Bancada física: S7 PUT/GET pela biblioteca `nodes7` | Padrão. Conecta à CPU da bancada (10.0.100.20, DB40 e DB41) e lê; a escrita do pedido só terá efeito com a sequência da OP no CLP. Testado também contra o servidor S7 de teste (`apps/gateway/src/teste/servidor-s7.ts`) |
| `simulado` | Aula sem bancada, demonstração, testes. Imita o programa do CLP descrito neste capítulo (`apps/gateway/src/simulado.ts`), inclusive rodadas, resfriamento, alarmes e falhas | Funcionando (selecionável) |
| Simmaq 3DX | Bancada virtual: seria o mesmo driver `s7` apontado para o Simmaq | Futuro: o Simmaq ainda não expõe o DB `MES` |

### S7 PUT/GET: o que a CPU precisa

O protocolo S7 PUT/GET funciona em qualquer S7-1200/1500 sem licença e sem bloco de comunicação no programa do CLP: o
gateway lê e escreve um DB direto, por deslocamento de byte.

| Item | Valor |
|---|---|
| Transporte | ISO-on-TCP (RFC 1006), **porta 102** |
| Rack / slot | **0 / 1** (S7-1200) |
| IP da CPU | O do PLC_1 na PROFINET: 10.0.100.20 (seção "Redes e endereços") |
| Na CPU | Propriedades → Protection & Security → **"Permit access with PUT/GET communication from remote partner"** marcado, e a configuração de hardware carregada. Sem isso, toda leitura volta com o erro 16#8104 |
| DB `MES` | **Sem** "Optimized block access" (senão as variáveis não têm deslocamento em bytes) e **retentivo** (o DB inteiro): o eco (`EcoSeq`) e o fim da OP (`OpConcluida` e o bloco dela) sobrevivem à queda de energia. O número pode ser qualquer um: o MES acha o DB pela assinatura |
| Ordem dos bytes | Big-endian (a do S7). `Real` = float de 32 bits, `DInt` = inteiro de 32 bits |

Limites:

- O MES escreve **só** nos bytes 0–23 do DB `MES`, num pedido só. Nunca escreve no DB `MB_Simulador`.

### O DB MES

Tamanho mínimo: **102 bytes**. Três áreas: o MES escreve nos bytes 0–23, o CLP escreve nos bytes 32–95 e os bytes
96–101 são a assinatura (constante). A tabela abaixo foi gerada de `packages/contrato-clp/src/layout.ts`, o único lugar
com esses deslocamentos; se o layout mudar lá, esta tabela e o `MES.db` são gerados de novo. Endereço S7 absoluto:
troque `n` pelo número do DB (ex.: `DB100.DBW0`).

| Byte.bit | Endereço S7 | Tipo | Nome | Quem escreve | Descrição |
|---|---|---|---|---|---|
| 0.0 | DBn.DBW0 | Word | `VidaMes` | MES | Contador de vida do MES: soma 1 a cada 0,5 s |
| 2.0 | DBn.DBW2 | Word | `SeqPedido` | MES | Soma 1 cada vez que o MES troca o pedido disponível |
| 4.0 | DBn.DBD4 | DInt | `NumeroOp` | MES | OP disponível ao CLP; **0 = nenhum pedido** |
| 8.0 | DBn.DBD8 | Real | `SpVolume` | MES | Volume no TQ-02, L |
| 12.0 | DBn.DBD12 | Real | `SpTemperatura` | MES | Temperatura do produto, °C |
| 16.0 | DBn.DBD16 | Real | `SpVazao` | MES | Vazão de envase, L/min |
| 20.0 | DBn.DBD20 | Real | `SpPressao` | MES | Pressão de trabalho do TQ-01, bar |
| 24.0–31.7 | — | 4 × Word | `Reservado1` | ninguém | Reservado |
| 32.0 | DBn.DBW32 | Word | `VidaClp` | CLP | Contador de vida do CLP: soma 1 a cada ciclo (ou a cada 100 ms). Parado por 5 s = comunicação perdida |
| 34.0 | DBn.DBW34 | Word | `EcoSeq` | CLP | `SeqPedido` do último pedido que o CLP pegou para produzir ("recebi") |
| 36.0 | DBn.DBW36 | Int | `Resultado` | CLP | Do pedido pego: 0 aceito; > 0 recusado, com o motivo (tabela de códigos) |
| 38.0 | DBn.DBW38 | Int | `Estado` | CLP | Informativo: 0 ocioso, 1 em produção, 2 parada, 3 em falha |
| 40.0 | DBn.DBW40 | Int | `Etapa` | CLP | Informativo: 0 nenhuma, 1 pressurizar, 2 aquecer, 3 transferir, 4 aguardar, 5 devolver, 6 resfriar |
| 42.0 | DBn.DBD42 | DInt | `OpExecucao` | CLP | OP em produção; 0 = nenhuma |
| 46.0 | DBn.DBW46 | Word | `Alarme` | CLP | Intertravamento ativo (o de menor código); 0 = nenhum |
| 48.0 | DBn.DBD48 | DInt | `OpConcluida` | CLP | Última OP que terminou; os campos seguintes são dela. Gravado **por último** |
| 52.0 | DBn.DBW52 | Int | `ResultadoOp` | CLP | 1 concluída, 2 abortada |
| 54.0 | DBn.DBD54 | Real | `VolumeProduzido` | CLP | L no TQ-02 (LIT-101) no fim da transferência |
| 58.0 | DBn.DBD58 | Real | `TemperaturaProduto` | CLP | °C no TQ-02 (TE-105a) no fim da transferência |
| 62.0 | DBn.DBD62 | DInt | `TempoPressurizar` | CLP | ms |
| 66.0 | DBn.DBD66 | DInt | `TempoAquecer` | CLP | ms, soma das rodadas |
| 70.0 | DBn.DBD70 | DInt | `TempoTransferir` | CLP | ms, soma das rodadas |
| 74.0 | DBn.DBD74 | DInt | `TempoDevolver` | CLP | ms |
| 78.0 | DBn.DBD78 | DInt | `TempoResfriar` | CLP | ms pelo trocador (FV-105, M1), soma das rodadas; 0 se não precisou |
| 82.0 | DBn.DBD82 | Real | `TemperaturaTq02` | CLP | Ao vivo, a cada ciclo: °C no TQ-02 (TE-105a) |
| 86.0 | DBn.DBD86 | Real | `TemperaturaReservatorio` | CLP | Ao vivo, a cada ciclo: °C no reservatório (TE-105b) |
| 90.0–95.7 | — | 3 × Word | `Reservado2` | ninguém | Reservado para crescer |
| 96.0 | DBn.DBW96 | Word | `Assinatura` | constante | `16#4D45` ("ME"). Não mudar: o MES acha o DB por ela |
| 98.0 | DBn.DBD98 | Real | `AssinaturaValor` | constante | `4000.75`. Não mudar |

Observações:

- Todos os campos começam no bit 0 de um byte par; nenhum campo é um bit solto.
- O gateway lê o DB inteiro (102 bytes) num pedido e grava os 24 bytes da área de escrita num pedido só.
- `TemperaturaTq02` e `TemperaturaReservatorio` só chegam ao MES por aqui (não existem no `MB_Simulador`).

### O aperto de mão: SeqPedido e EcoSeq

O MES entrega **um pedido por vez**. "Recebeu" é o momento em que o CLP **pega o pedido para produzir**.

1. O MES grava o próximo pedido da fila (`NumeroOp` e os quatro setpoints) e soma 1 em `SeqPedido`, tudo num pedido
   só. A OP passa a **enviada**.
2. Quando o programa do CLP está livre para uma batelada nova e vê `SeqPedido ≠ EcoSeq` e `NumeroOp ≠ 0`, ele copia
   `SeqPedido` e os valores para a memória dele, confere que `SeqPedido` não mudou no meio da cópia, grava
   `Resultado` e ecoa a **cópia** em `EcoSeq`, tudo no mesmo ciclo.
3. O MES vê o eco: com `Resultado` = 0 a OP vai para **em produção**; com `Resultado` > 0, para **recusada**. Logo
   em seguida o MES grava o pedido seguinte, que fica esperando. O eco pode demorar minutos (o CLP só pega quando
   termina a batelada atual): não há tempo-limite para ele.
4. Antes do eco, o MES pode **trocar** o pedido disponível (o PCP reordenou, a Loja cancelou) gravando outro, ou
   `NumeroOp = 0`, com um `SeqPedido` novo. O eco diz qual o CLP pegou. Se a gravação nova foi confirmada e a leitura
   seguinte não traz o eco do antigo, o antigo **volta à fila** (o CLP copia e ecoa no mesmo ciclo, então não pode
   tê-lo pego depois).
5. Ao (re)conectar, o MES lê a própria área de escrita no CLP: se `SeqPedido ≠ EcoSeq`, aquele pedido ainda está
   esperando. Uma OP que o CLP diz ter (`OpExecucao`) ou ter terminado (`OpConcluida`) foi pega por ele: nunca
   volta à fila (seria produzida duas vezes), mesmo que o eco dela tenha sido sobrescrito. `SeqPedido` pula o 0.

O pseudocódigo do lado do CLP:

```
SE bancada livre E produção ligada E SeqPedido <> EcoSeq E NumeroOp <> 0 ENTÃO
    seq     := SeqPedido               // 1. copie o número do pedido primeiro
    receita := NumeroOp e Sp*          // 2. copie os valores
    SE SeqPedido = seq ENTÃO           // 3. o MES não trocou o pedido no meio da cópia?
        SE receita fora das faixas → Resultado := motivo (1 a 5)
        SENÃO SE bancada em falha  → Resultado := 6 (bancada em falha)
        SENÃO                        → Resultado := 0; OpExecucao := NumeroOp; começa a batelada
        EcoSeq := seq                  // 4. ecoe a CÓPIA, no mesmo ciclo
    FIM
FIM
```

Regras:

- Produção desligada pelo operador: o CLP **não pega** o pedido, nem com a bancada em falha; ele continua disponível
  ao CLP.
- Produção ligada e bancada em falha (intertravamento ativo): o CLP **pega e recusa** com `Resultado` = 6 (bancada em
  falha). A recusa por faixa (1 a 5) tem prioridade. A recusa é definitiva: a OP fica **recusada**, com o motivo, e
  na Loja o item pode ser produzido de novo (**Produzir de novo**).
- Depois de uma recusa 6, o MES **retém a fila** enquanto a bancada continuar em falha (`Alarme` ≠ 0 ou `Estado` =
  3): não oferece o pedido seguinte, para a fila não ser recusada inteira. Na primeira leitura sem falha, volta a
  oferecer. Por isso o CLP deve manter a falha publicada enquanto ela durar.
- O CLP confere as faixas de novo (dupla checagem), mesmo que o MES já tenha validado.

### Vida e queda de comunicação

- `VidaMes`: o MES soma 1 a cada 0,5 s. Se o MES parar, `VidaMes` para e o CLP percebe. O que fazer é do programa do
  CLP; a sugestão é **não pegar pedido novo** e terminar a batelada atual normalmente.
- `VidaClp`: se ficar parado por **5 s** (ou o gateway não responder por 5 s), o MES marca "comunicação perdida" e as
  OPs enviadas ou em produção vão para **comunicação perdida**. Quando volta, cada uma retorna ao estado anterior.

### Fim da batelada

No fim (concluída ou abortada), o CLP grava o bloco da OP concluída com **`OpConcluida` por último**: `ResultadoOp`,
`VolumeProduzido`, `TemperaturaProduto` e os cinco `Tempo*`, e só então `OpConcluida` := número da OP. Depois zera
`OpExecucao`, `Estado` e `Etapa`. O MES percebe a mudança de `OpConcluida`, registra a batelada, faz a inspeção
automática e aprova ou reprova. Gravar `OpConcluida` por último garante que, quando o MES vê o número novo, os valores
já são dessa OP.

### Códigos de Alarme e de Resultado

Proposta, a confirmar com o programa do CLP. Os números ficam só em `packages/contrato-clp/src/codigos.ts`, de onde
saem o simulador, o MES e os comentários do `MES.db`.

`Alarme` (Word, byte 46): o intertravamento **ativo agora**; com mais de um, o de menor código; 0 quando não há
nenhum. O MES registra o início e o fim de cada alarme na OP em produção e sugere o motivo da parada.

| Código | Nome no contrato | Intertravamento |
|---|---|---|
| 0 | `nenhum` | Sem alarme |
| 1 | `emergencia` | Botão de emergência (%I1.4) |
| 2 | `pressaoAltaTq01` | PSH-103: pressão alta no TQ-01 (3,8 bar) |
| 3 | `temperaturaAltaTq01` | TSH-104: temperatura alta no TQ-01 |
| 4 | `nivelBaixoTq01` | LSL-104: TQ-01 sem nível (resistência a seco) |
| 5 | `semVazaoB1` | FSL-102: bomba B1 sem vazão |
| 6 | `nivelBaixoReservatorio` | LSL do reservatório: sem água |
| 7 | `nivelAltoTq02` | LSH-101: TQ-02 cheio |
| 8 | `nivelBaixoTq02` | LSL-101: TQ-02 sem nível quando deveria ter produto |
| 9 | `faltaArInstrumento` | PTT-106: falta de ar de instrumento (reservado: o CLP ainda não lê o PTT-106) |
| 10 | `falhaInversorB1` | FY-102: falha do inversor da bomba B1 |
| 11 | `falhaInversorM1` | FY-105: falha do inversor do ventilador M1 |
| 12 | `instrumentoRuim` | Instrumento PROFIBUS PA das malhas da OP com status ruim |
| 13 | `conflitoMalhasB1` | Mais de uma malha pedindo a bomba B1 |
| 14 | `tempoLimiteEtapa` | A etapa passou do tempo-limite; fica até o operador retomar |

`Resultado` (Int, byte 36), do pedido que o CLP pegou:

| Código | Nome no contrato | Quando |
|---|---|---|
| 0 | `aceito` | Pedido aceito: a batelada começa |
| 1 | `foraDaFaixa` | Receita fora das faixas: mais de um campo, ou sem dizer qual |
| 2 | `volumeForaDaFaixa` | Só `SpVolume` fora de 2–20 L |
| 3 | `temperaturaForaDaFaixa` | Só `SpTemperatura` fora de 40–65 °C |
| 4 | `vazaoForaDaFaixa` | Só `SpVazao` fora de 1–6 L/min |
| 5 | `pressaoForaDaFaixa` | Só `SpPressao` fora de 1,5–3 bar |
| 6 | `bancadaEmFalha` | Produção ligada e bancada em falha quando o pedido foi pego (a faixa, 1–5, tem prioridade) |

### O DB MB_Simulador (mapa Modbus 40001–40066)

O `MB_Simulador` é o DB que o **Simmaq 3DX** (o simulador 3D da bancada) espera no CLP: o programa do CLP o publica por
Modbus TCP (`MB_SERVER`, holding registers) e o Simmaq lê. O mapa **não muda** e é definido no projeto do Simmaq 3DX
(`docs/05-comunicacao-modbus.md` de lá), como uma alocação estimada. O MES usa o mesmo DB por outro caminho: lê, por S7
PUT/GET, as quatro variáveis de processo do início do DB. **O MES nunca escreve nele.**

O registrador 4000n é o byte 2(n − 1) do DB (40001 = `DBW0`). Float32 em ordem ABCD (big-endian, a do S7). DB não
otimizado, 132 bytes com a assinatura.

| Registrador | Byte no DB | Tipo | Sinal | Tag | Unidade | Quem escreve | O MES usa |
|---|---|---|---|---|---|---|---|
| 40001 | 0 (DBD0) | Real | Nível do TQ-02 | LIT-101 | % | CLP | Sim (× 25 L ÷ 100) |
| 40003 | 4 (DBD4) | Real | Vazão | FIT-102 | m³/h | CLP | Sim (× 1000 ÷ 60 = L/min) |
| 40005 | 8 (DBD8) | Real | Pressão do TQ-01 | PIT-103 | bar | CLP | Sim |
| 40007 | 12 (DBD12) | Real | Temperatura do TQ-01 | TIT-104 | °C | CLP | Sim |
| 40009 | 16 (DBD16) | Real | Posição da válvula (retorno) | FV-102 | % | CLP | Não |
| 40011 | 20 (DBD20) | Real | Comando da válvula | FV-102 | % | CLP | Não |
| 40013 | 24 (DBD24) | Real | Frequência do inversor | FY-102 | Hz | CLP | Não |
| 40015 | 28 (DBD28) | Real | Frequência do inversor | FY-105 | Hz | CLP | Não |
| 40017 | 32 (DBD32) | Real | Potência ativa (medidor) | P1 | kW | CLP | Não |
| 40019 | 36 (DBW36) | Word | Palavra de estado (bits abaixo) | A1 | bits | CLP | Não |
| 40020 | 38 (DBW38) | Word | Contador de vida (+1 por segundo) | A1 | — | CLP | Não |
| 40021 | 40 (DBW40) | Word | Saídas digitais: bit n = %Q0.0…%Q1.1 da folha 4 | A1 | bits | CLP | Não |
| 40022 | 42 (DBW42) | Word | Acionamentos extras (bits abaixo) | A1 | bits | CLP | Não |
| 40023 | 44 (DBD44) | Real | Controle do resistor (%QW64 em %) | TZ-104 | % | CLP | Não |
| 40025 | 48 (DBD48) | Real | Controle da bomba B1 | B1 | % | CLP | Não |
| 40027 | 52 (DBD52) | Real | Comando da válvula | FV-105 | % | CLP | Não |
| 40029 | 56 (DBD56) | Real | Posição da válvula (retorno) | FV-105 | % | CLP | Não |
| 40031 | 60 (DBD60) | Real | Controle do ventilador M1 | FY-105 | % | CLP | Não |
| 40033 | 64 (DBD64) | Real | Nível do reservatório | LT-105 | % | CLP | Não |
| 40035 | 68 (DBD68) | Real | Vazão de retorno | FTIT-105 | m³/h | CLP | Não |
| 40037 | 72 (DBD72) | Real | Temperatura de retorno | FTIT-105 | °C | CLP | Não |
| 40039 | 76 (DBD76) | Real | Pressão do TQ-01 (IO-Link) | PTT-105 | bar | CLP | Não |
| 40041 | 80 (DBD80) | Real | Nível do TQ-02 (planta virtual) | LIT-101 | % | Simmaq | Não |
| 40043 | 84 (DBD84) | Real | Vazão (planta virtual) | FIT-102 | m³/h | Simmaq | Não |
| 40045 | 88 (DBD88) | Real | Pressão do TQ-01 (planta virtual) | PIT-103 | bar | Simmaq | Não |
| 40047 | 92 (DBD92) | Real | Temperatura do TQ-01 (planta virtual) | TIT-104 | °C | Simmaq | Não |
| 40049 | 96 (DBD96) | Real | Posição da FV-102 (planta virtual) | FV-102 | % | Simmaq | Não |
| 40051 | 100 (DBW100) | Word | Entradas de processo simuladas | A1 %I | bits | Simmaq | Não |
| 40052 | 102 (DBW102) | Word | Contador de vida do simulador | PC | — | Simmaq | Não |
| 40053 | 104 (DBD104) | Real | Nível do reservatório (planta virtual) | LT-105 | % | Simmaq | Não |
| 40055 | 108 (DBD108) | Real | Vazão de retorno (planta virtual) | FTIT-105 | m³/h | Simmaq | Não |
| 40057 | 112 (DBD112) | Real | Temperatura de retorno (planta virtual) | FTIT-105 | °C | Simmaq | Não |
| 40059 | 116 (DBD116) | Real | Pressão do TQ-01 (planta virtual) | PTT-105 | bar | Simmaq | Não |
| 40061 | 120 (DBD120) | Real | Posição da FV-105 (planta virtual) | FV-105 | % | Simmaq | Não |
| 40063 | 124 (DBW124) | Word | Entradas digitais que o programa usa | A1 %I | bits | CLP | Não |
| 40064 | 126 (DBW126) | Word | Assinatura: `21336` (16#5358, "SX") | — | — | constante | Sim (busca do DB) |
| 40065 | 128 (DBD128) | Real | Assinatura: `4000.25` | — | — | constante | Sim (busca do DB) |

Observações:

- A área 40041–40062 só é escrita pelo Simmaq no modo **planta virtual**, e só com o bit 11 da 40019 ligado pelo CLP.
- As faixas e unidades são as do **modelo do Simmaq 3DX** (estimadas lá), não medidas na bancada. O nível sai em % e a
  vazão em m³/h; o MES converte para litros (TQ-02 de 25 L) e L/min.
- Se o DB `MB_Simulador` não existir, o MES funciona assim mesmo: só fica sem as variáveis de processo ao vivo
  ("Sem variáveis de processo").

Palavra de estado (40019), bit 0 = o menos significativo do registrador:

| Bit | Significado | Bit | Significado |
|---|---|---|---|
| 0 | FY-102 em operação | 8 | FV-102 com status bom |
| 1 | FY-102 em falha | 9 | P1 (medidor) respondendo |
| 2 | FY-105 em operação | 10 | Malha em automático |
| 3 | FY-105 em falha | 11 | Planta virtual habilitada |
| 4 | LIT-101 com status bom (status PA ≥ 16#80) | 12 | LT-105 com status bom |
| 5 | FIT-102 com status bom | 13 | FTIT-105 com status bom |
| 6 | PIT-103 com status bom | 14 | PTT-105 com status bom |
| 7 | TIT-104 com status bom | 15 | FV-105 com status bom |

Acionamentos extras (40022): bit 0 liga o ventilador M1; 1 HS-01 (0 = FV-102 segue o FIC-102, 1 = o LIC-101);
2 PIC-103 em automático; 3 TIC-104 em automático; 4 FIC-102/LIC-101 em automático; 5 arrefecimento em automático;
8 coluna luminosa verde; 9 amarela; 10 vermelha; 11 sirene; 6, 7 e 12–15 reservados.

Entradas (40051 e 40063), 1 = condição ativa: bit 0 %I0.4 LSL-101; 1 %I0.5 LSH-101; 2 %I0.6 PSH-103; 3 %I0.7
TSH-104; 4 %I1.0 LSL-104; 5 %I1.1 LSL do reservatório; 6 %I1.2 falha B1; 7 %I1.3 falha M1; 8 %I1.5 FSL-102; 9–12
%I0.0–%I0.3 chaves do painel (na ordem do Simmaq: B1, M1, TZ104, VY01, ligação a confirmar); 13 %I1.4 emergência (só
na 40063); 14–15 reservados.

### Gerar o MES.db e importar no TIA

1. Na raiz do projeto: `npm run db-mes`. Gera `docs/clp/MES.db` (fonte SCL de DB, em ASCII) a partir de
   `packages/contrato-clp`. Não edite o arquivo à mão: se o layout mudar, mude o contrato e gere de novo.
2. No TIA Portal, no PLC_1: **External source files → Add new external file** → escolha o `MES.db` → clique com o
   botão direito → **Generate blocks from source**. Nasce o DB `"MES"`, já com `S7_Optimized_Access := 'FALSE'`,
   retentivo (sem `NON_RETAIN`; o eco (`EcoSeq`) e o fim da OP (`OpConcluida` e o bloco dela) sobrevivem à queda de energia), a assinatura nos valores iniciais e os
   códigos de `Alarme` e `Resultado` nos comentários.
3. O número do DB é livre (o TIA dá o próximo livre). Compile e carregue o PLC_1.
4. Na CPU: **Permit access with PUT/GET communication from remote partner**, e carregue a configuração de hardware.
5. No MES → Configuração: Fábrica **Bancada (S7)**, IP 10.0.100.20 (o padrão) → **Salvar**: o MES acha os DBs pela
   assinatura (na bancada: DB40 e DB41) e grava.

Como testar sem a Loja inteira (com o DB carregado): crie uma OP manual na Fila e veja `NumeroOp` e `SeqPedido` mudarem
numa tabela de observação do TIA; escreva à mão em `EcoSeq` o valor de `SeqPedido` (a OP vai para "em produção");
escreva o bloco da OP concluída (ela vai para "produzida"); escreva 2 em `Alarme` e depois 0 (a Bancada mostra o
alarme e os registros ganham início e fim).

## O programa do CLP

Descrição do programa do PLC_1 no projeto TIA Portal V21 da bancada (`AUPRO4000_V21.ap21`), na versão didática de
05/12/2026 (fontes SCL comentadas). O programa atual faz a **operação manual e em malha** da bancada pela IHM e pelas
seletoras do painel. Ele ainda **não** tem a sequência automática de batelada nem a ligação com o MES (seção "O que
falta para ligar o CLP ao MES").

### Hardware e redes

| Item | O que é |
|---|---|
| CPU (PLC_1) | CPU 1215C DC/DC/DC (6ES7215-1AG40-0XB0), firmware V4.7. DI %I0.0–%I1.5, DQ %Q0.0–%Q1.1, AI %IW64/%IW66, AQ %QW64/%QW66 (corrente) |
| Mestre PROFIBUS | CM 1243-5 (endereço DP 2), PROFIBUS_1 a 45,45 kbit/s |
| Acoplador DP/PA | Pepperl+Fuchs KFD2-BR-1.PA.1500 (transparente) e barramento de campo R2-SP-IC6 |
| IHM (HMI_1) | KTP700 Basic PN (6AV6647-0AA11-3AX0) |
| Mestre IO-Link (-A2) | ifm AL1306, na PROFINET |
| Medidor de energia | Schneider PM5340, Modbus TCP |
| Switch (-A4) | SCALANCE XB005, 5 portas |

PROFINET / Ethernet (rede 10.0.100.0):

| Equipamento | IP | Observação |
|---|---|---|
| Roteador | 10.0.100.1 | Lista de IPs da bancada |
| PC | 10.0.100.10 | Lista de IPs da bancada (o PC da Loja/MES pode ser outro na mesma rede) |
| CLP PLC_1 | 10.0.100.20 | S7 PUT/GET (porta 102) para o MES |
| IHM HMI_1 | 10.0.100.21 | Conexão `HMI_Connection_1` com o PLC_1 |
| Medidor PM5340 | 10.0.100.22 | Modbus TCP, porta 502, Unit ID 255 |
| IO-Link AL1306 | 10.0.100.23 | Nome PROFINET `al1306` |

PROFIBUS DP (PROFIBUS_1, mestre no endereço 2):

| Estação | Endereço DP | Equipamento | Entradas | Saídas |
|---|---|---|---|---|
| FY102 | 3 | Inversor G120 (CU240E-2 DP) da bomba B1, telegrama 1 | %IW96 ZSW1, %IW98 NIST_A | %QW73 STW1, %QW75 NSOLL_A |
| FY105 | 4 | Inversor G120 (CU240E-2 DP) do ventilador M1, telegrama 1 | %IW100 ZSW1, %IW102 NIST_A | %QW77 STW1, %QW79 NSOLL_A |
| VPT11_PRESSAO | 10 | Vivace VPT11 (PA): pressão do TQ-01, PIT-103 | %ID74 Real, %IB78 status | — |
| VPT10_NIVEL | 11 | Vivace VPT10 (PA): nível do TQ-02, LIT-101 | %ID79 Real, %IB83 status | — |
| VPT10_VAZAO | 12 | Vivace VPT10 (PA): vazão, FIT-102 | %ID69 Real, %IB73 status | — |
| VTT10_TEMPERATURA | 13 | Vivace VTT10 (PA): temperatura do TQ-01, TIT-104 | %ID91 Real (°C), %IB95 status | — |
| VVP10_VALVULA | 14 | Vivace VVP10 (PA): posicionador da FV-102 | %ID84 retorno (Real), %IB88 status | %QD68 setpoint (Real), %QB72 status |

Modbus TCP: o CLP é **cliente** (`MB_CLIENT`) do medidor PM5340. Não confunda com o `MB_Simulador`, em que o CLP seria
**servidor** (`MB_SERVER`) para o Simmaq 3DX: esse servidor ainda não existe no programa.

### Estrutura do programa

O OB1 chama os blocos nesta ordem, a cada ciclo:

```
OB1 Main
 ├─ FC6   comandos (IHM e seletoras), intertravamentos, qualidade dos instrumentos, alarmes
 ├─ FC5   saídas digitais, setpoint da FV-102, torre de sinalização
 ├─ FC2   entradas de processo (nível em litros, temperatura, pressão, vazão)
 ├─ FC8   escalas dos instrumentos IO-Link
 ├─ FC1   referências de velocidade (%) e saídas analógicas
 ├─ FC10  inversores G120 (chama o FB1 duas vezes)
 └─ FC7   medidor de energia PM5340 (chama o FB2)
OB30 Cyclic interrupt (100 ms): as malhas PID
```

Fica assim de propósito: primeiro o FC6 decide **o que pode ligar** (comandos efetivos `Sup_Hab_*` e `Hab_PID_*`),
depois os outros blocos só executam essas decisões. Nenhum bloco usa endereço absoluto: tudo passa pela tabela de tags
e pelo `DB_IHM`.

### Blocos

Tabela única para manter: se um bloco for renomeado no TIA, atualize só a coluna "Nome".

| Bloco | Nome | Função |
|---|---|---|
| OB1 | Main | Ciclo principal: chama FC6, FC5, FC2, FC8, FC1, FC10 e FC7, nessa ordem |
| OB30 | Cyclic interrupt | Interrupção cíclica de 100 ms com as 5 malhas PID |
| FC1 | FC_Saidas_Analogicas | Velocidade em % da bomba (`SP_FY102_PCT`) e do ventilador (`SP_FY105_PCT`), potência do aquecedor em %QW64 (0..27648 = 0..100 %), abertura da FV-105 pelo IO-Link |
| FC2 | FC_Entradas_Processo | Valores de processo: nível do TQ-02 em litros (offset e fator do `DB_IHM.Param`), temperatura do VTT10, pressão e vazão; cópia para a IHM |
| FC3 | FC_Modbus_Palavras_Real | Junta dois registradores Modbus num Real (IEEE 754); valor "não disponível" vira 0.0 |
| FC4 | FC_Decodifica_Fator_Potencia | Decodifica o fator de potência do PM5340 (codificação 4Q FP PF) |
| FC5 | FC_Acionamentos | Saídas digitais (permissões dos inversores, KM1 do aquecedor, dreno VY-01), setpoint da FV-102, torre de sinalização IO-Link |
| FC6 | FC_Comandos_Intertravamentos | Junta comandos da IHM e seletoras S1–S4 com os intertravamentos; rearme das seletoras; status PA; alarmes |
| FC7 | FC_Medidor_Energia | Chama o FB2 (instância `DB_PM5340`) e copia as medidas para `DB_IHM.Energia` |
| FC8 | FC_Escalas_IOLink | Escala provisória dos instrumentos IO-Link (LT-105, FTIT-105, PTT-105, TT-105a/b) para `DB_IHM.IOLink` |
| FC10 | FC_Inversores | Chama o FB1 para o FY102 e o FY105; reset de falha; estado dos inversores para a IHM |
| FB1 | FB_Inversor_G120 | Um inversor G120 pelo telegrama padrão 1: STW1/NSOLL, leitura de ZSW1/NIST, pulso de reset de 500 ms |
| FB2 | FB_Medidor_PM5340 | Leitura do PM5340 por Modbus TCP (`MB_CLIENT`), máquina de estados com 3 pedidos |
| DB20 | DB_IHM | Interface com a IHM: comandos, setpoints, status, alarmes, parâmetros, energia, IO-Link |
| DB12 | DB_FY102 | Instância do FB1 para o FY102 |
| DB13 | DB_FY105 | Instância do FB1 para o FY105 |
| DB1 | DB_PM5340 | Instância do FB2 |

As malhas do OB30 (objetos tecnológicos; números dos DBs do export de 03/12/2026):

| Malha | Instrução / DB | Mede (PV) | Setpoint | Atua em |
|---|---|---|---|---|
| Temperatura (TIC-104) | PID_Temp / `PID_TEMPERATURA` (DB6) | `PV_Temp` (VTT10) | `SP_Temp` | `POT_AQUECEDOR` |
| Nível (LIC-101) | PID_Compact / `PID_NIVEL` (DB7) | `NIVEL_LITROS` | `SP_Nivel` | `POT_BOMBA` |
| Vazão pela bomba | PID_Compact / `PID_VAZÃO` (DB5) | `VAZAO_REAL` | `SP_Vazao` | `POT_BOMBA` |
| Pressão (PIC-103) | PID_Compact / `PID_PRESSAO` (DB10) | `PRESSAO_REAL` | `SP_Pressao` | `POT_BOMBA` |
| Vazão pela válvula (FIC-102) | PID_Compact / `PID_Valvula` (DB11) | `VAZAO_REAL` | `SP_Vazao` | `MV_Valvula` (FV-102) |

Só uma malha pode comandar a bomba: se mais de uma entre nível, pressão e vazão for pedida, nenhuma roda e o alarme
`Conflito_PID_Bomba` aparece. Cada malha só roda com o instrumento dela em status bom (byte de status PA ≥ 16#80).

### Intertravamentos (FC6)

| Equipamento | Pode ligar quando | Também por fio |
|---|---|---|
| Bomba B1 (FY102) | Emergência OK **e** sem LSH-101 (TQ-02 cheio) **e** sem LSL-105 (reservatório baixo) **e** sem FSL-102 (contraseco) **e** sem PSH-103 (pressão alta) | Relés RA7 (LSH-101), RA8 (LSL-105) e RA9 (FSL-102) abrem a marcha do FY102 |
| Aquecedor TZ-104 | Emergência OK **e** sem TSH-104 (temperatura alta) **e** TQ-01 com nível (LSL-104) | Relé RA6 (TSH-104) abre a bobina do KM1 |
| Dreno VY-01 | Emergência OK; fechado enquanto a malha da válvula estiver ativa | — |
| Arrefecimento (FY105, M1) | Emergência OK | — |
| Válvula FV-102 | Emergência OK; manual só pela IHM | — |

Regras:

- Emergência (%I1.4 = 0): zera todos os comandos da IHM. Os inversores param por STO (fiação do relé de segurança);
  o CLP tira a marcha.
- Um intertravamento zera os comandos do equipamento cortado: para religar, é preciso um comando novo.
- Seletora do painel que ficou ligada durante um corte só volta a valer depois de ir a 0 (rearme; alarme
  `Rearme_Seletora`).

### DB_IHM (DB20)

DB não otimizado e não retentivo: depois de desligar o CLP, tudo volta aos valores iniciais (comandos em 0). É o
ponto único de troca com a IHM (conexão `HMI_Connection_1`, ciclo de 500 ms). Membros novos entram sempre no fim.

| Grupo | Quem escreve | Conteúdo |
|---|---|---|
| `Cmd` | IHM | Liga bomba, arrefecimento, aquecedor, dreno, FV-102 em manual; liga as 5 malhas PID; `Reset_Falhas` (pulso) |
| `SP` | IHM | Setpoints das malhas (nível L, pressão, vazão, temperatura °C) e valores de manual em % (bomba, aquecedor, FV-102, ventilador, FV-105) |
| `Status` | CLP | Emergência, permissões, equipamentos ligados, malhas ativas, status PA dos instrumentos, rearme das seletoras, PV e MV, estado dos dois inversores |
| `Alarme` | CLP | 18 alarmes (1 = ativo); os mesmos bits em `Alarmes_W1` (16) e `Alarmes_W2` (2) para os alarmes discretos da IHM |
| `Param` | valor inicial | Sentido dos contatos LSL-105, FSL-102 e falha dos inversores; offset e fator do nível; escala da FV-105 e dos IO-Link |
| `Energia` | CLP | V, A, kW, kVAR, kVA, FP, Hz, kWh e comunicação do PM5340 |
| `IOLink` | CLP | LT-105 (mm), FTIT-105 (L/h), PTT-105 (bar), TT-105a/b (°C) e validade de cada um |

O MES **não usa** o `DB_IHM`. Ele usará o DB `MES` e o `MB_Simulador`, quando existirem.

### Inversores G120 (telegrama 1)

O FB1 comanda cada inversor pelo telegrama padrão 1 (no inversor: p0922 = 1, endereço DP em p0918):

| Palavra | Sentido | Uso |
|---|---|---|
| STW1 | CLP → inversor | 16#047E = OFF1 (parado, pronto); 16#047F = ON (marcha); bit 7 = reconhecer falha (pulso de 500 ms) |
| NSOLL_A | CLP → inversor | Referência de velocidade: 16384 (16#4000) = 100 % de p2000 |
| ZSW1 | inversor → CLP | Bit 0 pronto, 2 em operação, 3 falha, 7 alarme, 9 controle pelo CLP (0 = sem comunicação) |
| NIST_A | inversor → CLP | Velocidade real, 16384 = 100 % |

Além do telegrama, as saídas %Q0.0 (FY102) e %Q0.3 (FY105) ligam a DI0 de cada inversor como **permissão de
hardware** (OFF2; no inversor `p0845[0] = r722.0`, porque com p0922 = 1 o p0844 fica preso em r2090.1). O CLP
liga a saída junto com a marcha; sem ela o inversor fica em OFF2. Depois que a permissão aparece, o inversor só
parte com uma nova borda de ON.

### Instrumentos IO-Link (AL1306)

| Porta | Equipamento | Endereço no CLP |
|---|---|---|
| X0.1 | LT-105, nível do reservatório | %ID200 (dados), %IB208 (PQI) |
| X0.2 | FTIT-105, vazão e temperatura do retorno | %ID220–%ID232, %IB236 |
| X0.3 | PTT-105, pressão do TQ-01 | %ID240, %IB248 |
| X0.4 | Conversor 2 × 0..10 V com dois conversores PT100 (TT-105a, TT-105b) | %IW260 (canal 1), %IW262 (canal 2), %IB268 |
| X0.5 | Torre luminosa de 5 segmentos | %QD280 (saída), %ID280, %IB288 |
| X0.6 | PTT-106, pressão do ar de instrumento | %ID300, %IB308 |
| X0.7 | Saída digital "HABILITA FY105" (RA5 → DI2 do FY105) | %Q320.0 (fica em 0: o FY105 vai pelo telegrama) |
| X0.8 | Conversor 4..20 mA: AO1 → FV-105, AO2 → AI0 do FY105 | %QW340 (FV-105), %QW342 (fica em 0) |

O bit 7 do PQI de cada porta diz se os dados são válidos. As escalas do FC8 são **provisórias** (0..27648 como ponto de
partida): falta confirmar o modelo ifm e a IODD de cada instrumento.

### Medidor de energia PM5340 (Modbus TCP)

O FB2 lê o PM5340 em 10.0.100.22, porta 502, **Unit ID 255**, pela interface PROFINET da CPU, conexão TCP ID 22, uma
leitura completa por segundo, com a função 03 (holding registers), um pedido de cada vez:

| Passo | Registradores Schneider | `MB_DATA_ADDR` | O que lê |
|---|---|---|---|
| 10 | 3000–3093 (94) | 43000 | Correntes, tensões, potências (3060 kW, 3068 kVAR, 3076 kVA), fator de potência (3084) |
| 20 | 3110–3111 (2) | 43110 | Frequência |
| 30 | 2700–2701 (2) | 42700 | Energia ativa entregue (kWh) |

Com `MB_MODE` = 0, `MB_DATA_ADDR` = 40000 + número do registrador Schneider. Cada valor é um Float32 em dois
registradores, palavra alta primeiro (FC3). A ligação é monofásica: tensão da fase A ao neutro (reg. 3028) e corrente
da fase A (reg. 3000). Se um passo demorar mais de 10 s, o FB2 marca erro e mantém a última leitura boa.

### Entradas e saídas da CPU

| Endereço | Tag | Sinal |
|---|---|---|
| %I0.0 | `ED CM LG FY102` | Seletora S1: liga a bomba B1 (manual) |
| %I0.1 | `ED CM LG TZ104` | Seletora S2: liga o aquecedor TZ-104 |
| %I0.2 | `ED CM LG VY01` | Seletora S3: abre o dreno VY-01 |
| %I0.3 | `ED CM LG ARREF FY105` | Seletora S4: arrefecimento (M1 e FV-105) |
| %I0.4 | `ED LSL101` | LSL-101, nível baixo do TQ-02 (sem uso no programa) |
| %I0.5 | `ED LSH101` | LSH-101, nível alto do TQ-02 (1 = alto) |
| %I0.6 | `ED PSH103` | PSH-103, pressão alta no TQ-01 |
| %I0.7 | `ED TSH104` | TSH-104, temperatura alta no TQ-01 |
| %I1.0 | `ED LSL104` | LSL-104, nível do TQ-01 (0 = sem nível) |
| %I1.1 | `ED LSL105` | LSL-105, nível baixo do reservatório (sentido a conferir) |
| %I1.2 | `ED FL INV FY102` | Falha do FY102 (contato NF do relé) |
| %I1.3 | `ED FL INV FY105` | Falha do FY105 |
| %I1.4 | `ED EMERGENCIA` | Relé de segurança RS1: 1 = segurança OK |
| %I1.5 | `ED FSL102` | FSL-102, contraseco da bomba B1 (sentido a conferir) |
| %Q0.0 | `SD FY102` | Permissão de marcha do FY102 (DI0) |
| %Q0.1 | `SD TZ104` | Contator KM1 do aquecedor |
| %Q0.2 | `SD VY01` | Solenoide de dreno VY-01 do TQ-02 |
| %Q0.3 | `SD FY105` | Permissão de marcha do FY105 (DI0) |
| %Q0.4 | `SD VEL FIX FY102` | DI2 do FY102 (60 Hz fixo): não usada, fica em 0 |
| %Q0.5–%Q1.1 | `SD RESERVA …` | Reservas (a sinalização é a torre IO-Link) |
| %QW64 | `SA TZ104` | AQ0: potência do aquecedor (tiristor TY-104), 0..27648 = 0..100 % |
| %QW66 | `SA FY102` | AQ1 para a AI0 do FY102: não usada, fica em 0 |
| %IW64 | `EA RESERVA IW64` | Reserva (sem cabo) |

### O que falta para ligar o CLP ao MES

Previsto, a implementar no projeto TIA (o responsável do projeto escreve; nada disso existe hoje):

1. **DB `MES`**: importar o `docs/clp/MES.db` (seção "Gerar o MES.db e importar no TIA") e ligar o PUT/GET na CPU.
2. **Sequência da batelada**: um bloco novo que, com a bancada livre e a produção ligada, pega o pedido pelo aperto
   de mão (em falha, recusa com `Resultado` = 6) e
   conduz as etapas (pressurizar com a B1 e o PIC-103; por rodada de até 10 L, aquecer pelo TIC-104 ou resfriar pela
   FV-105 e o M1 até a temperatura e transferir pelo FIC-102 na vazão pedida; aguardar; devolver pela VY-01),
   publicando `Estado`, `Etapa` e `OpExecucao`, e no fim o bloco da OP concluída com `OpConcluida` por último. O
   driver simulado (`apps/gateway/src/simulado.ts`) é a referência executável dessa sequência.
3. **Vida**: somar 1 em `VidaClp` a cada ciclo; vigiar `VidaMes` (parado por 5 s: não pegar pedido novo).
4. **Alarme**: traduzir os alarmes do `DB_IHM.Alarme` para o código do contrato (o de menor código ativo). Sugestão
   de correspondência, a confirmar: `Emergencia` → 1, `PSH103_Pressao_Alta_TQ01` → 2, `TSH104_Temp_Alta_TQ01` → 3,
   `LSL104_Nivel_Baixo_TQ01` → 4, `FSL102_Contraseco` → 5, `LSL105_Nivel_Baixo_TQ00` → 6, `LSH101_Nivel_Alto_TQ02` →
   7, `FY102_Falha` → 10, `FY105_Falha` → 11. LSL-101 (8) e PTT-106 (9) ainda não têm alarme no programa.
5. **Temperaturas ao vivo**: escrever a cada ciclo `TemperaturaTq02` (byte 82) e `TemperaturaReservatorio` (byte 86)
   a partir dos IO-Link TT-105a/b (FC8).
6. **`MB_Simulador`** (para o Simmaq 3DX e para as variáveis de processo do MES): criar o DB com o mapa
   40001–40066 e a assinatura, e o `MB_SERVER` na porta 502. Para o MES bastam os 4 primeiros Reais e a assinatura;
   o nível em % e a vazão em m³/h, como no mapa.

## Fontes

| Dado | De onde veio |
|---|---|
| Arquitetura, contrato Loja ↔ MES, estados da OP, sequenciamento, aperto de mão, decisões | `ROTEIRO.md`, `AGENTS.md` e o código (`packages/dominio`, `apps/loja/api`, `apps/mes/api`) |
| Tabela do DB `MES` (deslocamentos, tipos, assinatura, área de escrita e de leitura) | Gerada de `packages/contrato-clp/src/layout.ts`; conferida com `docs/clp/MES.db` |
| Códigos de `Alarme` e `Resultado` | `packages/contrato-clp/src/codigos.ts` (proposta, decisão 9 do ROTEIRO) |
| O que o programa do CLP precisa fazer para o MES | `docs/programa-clp.md` |
| Mapa 40001–40066 do `MB_Simulador` | Simmaq 3DX, `docs/05-comunicacao-modbus.md` (só leitura); o que o MES usa dele: `apps/gateway/src/s7.ts` |
| Drivers, intervalos (0,5 s, 2 s, 5 s) e rotas do gateway | `apps/gateway/src/*.ts`, `apps/mes/api/despacho.ts`, `apps/loja/api/mudancas.ts` e `cliente-mes.ts` |
| Telas (nomes de menus e botões) | Textos da interface em `apps/loja/web/src/i18n/pt.ts` e `apps/mes/web/src/i18n/pt.ts` |
| Instalador | `instalar.bat`, `parar.bat`, `abrir.bat`, `backup.bat`, `desinstalar.bat`, `scripts/instalar.ps1` (e os demais `scripts/*.ps1`), `scripts/montar-pacote.ps1`, `.env.example`, `docker-compose.yml` |
| Programa do CLP: blocos, chamadas do OB1, intertravamentos, `DB_IHM`, tags e endereços de E/S | Fontes SCL e export da versão didática do projeto TIA (`PRODUCAO\Programas Maicon\AUPRO4000_V21_Fontes\prog\didatico_depois\`: `sources\`, `blocks\`, `plc_tags.tsv`, `blocks_list.tsv`) |
| Malhas do OB30 e números dos DBs PID | Export do projeto TIA de 03/12/2026 (`PRODUCAO\Programas Maicon\AUPRO4000_V21_Fontes\export\ANALISE.md`) e `OB_30_Cyclic interrupt.xml` |
| Hardware, fiação, intertravamentos por fio, IPs | `PRODUCAO\Programas Maicon\AUPRO4000_V21_Fontes\export\PROJETO_ELETRICO.md` (projeto elétrico 208450 REV3 e lista de IPs da bancada) |
| Endereços PROFIBUS, IP do AL1306, acoplador DP/PA, velocidade do barramento | Registro da adaptação do projeto TIA (sessões de 03 e 04/12/2026) e log do Openness `PRODUCAO\Programas Maicon\AUPRO4000_V21_Fontes\prog\run_lote_leitura.log` |
| IHM: telas e conexão | `PRODUCAO\Programas Maicon\AUPRO4000_V21_Fontes\prog\hmi\telas\IHM_TELAS.md` |

## Pendências

| Pendência | Pergunta / o que fazer | Com quem |
|---|---|---|
| Integração do CLP com o MES | O DB `MES` e o PUT/GET já estão na CPU; implementar no PLC_1 a sequência da batelada, o aperto de mão, a vida e os alarmes (seção "O que falta para ligar o CLP ao MES") | Responsável pelo programa do CLP |
| Prova do driver S7 numa CPU real | Conectar, achar os DBs pela assinatura e ler já funcionam na CPU da bancada (DB40 e DB41); falta conferir o ciclo completo do pedido (depende da sequência da OP no CLP). Os códigos de erro do S7 (16#8104 e outros) vêm da literatura e não foram medidos | Responsável do projeto, na bancada |
| Códigos de `Alarme` e `Resultado` | Confirmar a tabela proposta e quando cada alarme atua (limites do PTT-106, quando o LSL-101 é falha); a correspondência sugerida com o `DB_IHM.Alarme` também | Responsável pelo programa do CLP |
| `MB_Simulador` no PLC_1 | Criar o DB e o `MB_SERVER`? Conferir as unidades do mapa (nível em %, vazão em m³/h) contra o que os Vivace publicam | Responsável pelo programa do CLP |
| TE-105a e TE-105b trocados | No programa do CLP, o canal 1 do conversor X0.4 (`TT105a`) é a temperatura do **reservatório** e o canal 2 (`TT105b`) a do **TQ-02**; no P&ID e no contrato, TE-105a = TQ-02 e TE-105b = reservatório. Qual é a ligação real e qual nome vale? | Projetista da bancada / responsável pelo CLP |
| Escravos PROFIBUS PA | Na última verificação registrada, os Vivace (endereços 10 a 14) estavam com erro e os valores em 0; os inversores (3 e 4) comunicavam. Conferir o estado atual | Responsável do projeto, na bancada |
| Sentido dos contatos | LSL-105, FSL-102 e falha dos inversores (`DB_IHM.Param`) ainda a conferir no campo | Responsável do projeto, na bancada |
| Escalas IO-Link e da FV-105 | Confirmar modelo ifm e IODD de cada instrumento; valores brutos da FV-105 (`FV105_Raw_0`/`_100`); ordem dos bits da torre; o AL1306 ainda precisava receber o nome PROFINET | Responsável do projeto |
| Nível do TQ-02 | Offset −270 e fator 0,046913 L herdados da máquina antiga | Responsável do projeto, na bancada |
| Tempos da estimativa de ciclo | Medir na bancada (aquecer, resfriar, pressurizar, devolver) e ajustar `packages/dominio/src/ciclo.ts`; a potência do resistor TZ-104 não é conhecida (decisão 10 do ROTEIRO, aberta) | Projetista da bancada |
| Números dos DBs PID | Os números (DB5, 6, 7, 10, 11) são do export de 03/12/2026; conferir depois da reorganização do programa | Responsável pelo programa do CLP |
