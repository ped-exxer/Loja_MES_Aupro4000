# Guia de instalação

A AUPRO4000 roda **offline**, num PC da escola na mesma rede da bancada. São **dois sistemas, em dois endereços**:
a **Loja** (vitrine, pedidos, faturas, catálogo) e o **MES** (fila, bancada, qualidade, indicadores, configuração da
bancada). Uma instalação atende uma bancada.

Para a aula em si (o que preparar, o roteiro, os experimentos com o simulador e os problemas comuns), veja o
[Guia da aula](guia-aula.md), em PDF em [pdf/AUPRO4000 - Guia da aula.pdf](<pdf/AUPRO4000 - Guia da aula.pdf>).

O supervisório BlueplantX (no PC da bancada, com o `instalar-supervisorio.bat`) tem guia próprio:
[Instalação do supervisório](supervisorio.md), em PDF em [pdf/AUPRO4000 - Instalação do supervisório.pdf](<pdf/AUPRO4000 - Instalação do supervisório.pdf>).

```
 navegador ──▶ Loja :8080 ──HTTP──▶ MES :8081 ──HTTP──▶ gateway ──S7 PUT/GET (porta 102)──▶ CLP
                  │                    │
                  └─ base "loja"       └─ base "mes"        (um MySQL, um usuário para cada base)
```

## 1. O que precisa

- Windows 10/11 com o **Docker Desktop** (com WSL 2), ou Linux com o Docker e o Compose.
- No Docker Desktop, deixe marcado **"Start Docker Desktop when you sign in"** (Settings → General). Assim, quando o PC
  liga e alguém entra no Windows, o Docker sobe e a Loja e o MES voltam sozinhos (seção 2.5).
- Rede com a CPU S7-1200 da bancada (só para usar a bancada física; com o simulador, não precisa).
- O PC fica ligado durante a aula: é ele que serve a Loja e o MES para os outros computadores da sala.

## 2. Instalar no Windows: o instalador

Na pasta do projeto há três arquivos para dar dois cliques:

| Arquivo | O que faz |
|---|---|
| **`instalar.bat`** | Instala e sobe a Loja e o MES, libera o acesso da rede e mostra os endereços. Serve também para **atualizar** e para **subir de novo** depois do `parar.bat` |
| **`abrir.bat`** | Abre a Loja e o MES no navegador deste PC |
| **`parar.bat`** | Para a Loja e o MES (`docker compose down`). Os dados ficam guardados |

O `instalar.bat` só chama o `scripts\instalar.ps1` (PowerShell, com `-ExecutionPolicy Bypass`, sem mudar a política
do PC), repassa a ele as opções da linha de comando e, no fim, espera uma tecla para a janela não fechar antes de
você ler o resultado. O `abrir.bat` chama o `scripts\abrir.ps1` e o `parar.bat`, o `scripts\parar.ps1`. Nenhum dos
três entra nas imagens Docker.

### 2.1 O que o instalador faz, passo a passo

A janela mostra cada passo com `== 1. ...`, `== 2. ...`, e o resultado em `OK:` (verde), `ATENÇÃO:` (amarelo) ou
`ERRO:` (vermelho).

1. **Docker Desktop.** Procura o comando `docker` e o `Docker Desktop.exe` em `C:\Program Files\Docker\Docker\`.
   - Nenhum dos dois: para com "o Docker Desktop não está instalado" e explica o que fazer (baixar em
     docker.com/products/docker-desktop, instalar com WSL 2, reiniciar o PC, abrir o Docker Desktop uma vez e rodar o
     `instalar.bat` de novo).
   - Instalado mas parado (`docker info` não responde): inicia o Docker Desktop e espera ele ficar pronto, conferindo a
     cada 5 s, por até **4 minutos**. Se não ficar, para e pede para abrir o Docker Desktop, esperar "Engine running" e
     rodar de novo.
2. **Configuração (`.env`).** Se não existe `.env` na pasta do projeto, cria a partir do `.env.example` (Loja na
   8080, MES na 8081). Se já existe, **não mexe**. Depois resolve as portas, sempre nesta ordem (a mesma no
   `-SoFirewall`): o parâmetro `-PortaLoja`/`-PortaMes`, depois a variável de ambiente `PORTA_LOJA`/`PORTA_MES`
   (se estiver definida na sessão, o `docker compose` também dá preferência a ela), depois o `.env`, e por fim o
   padrão (8080 e 8081). A janela mostra de onde veio cada uma (`parâmetro`, `variável de ambiente`, `.env` ou
   `padrão`). Porta que não é um número de 1 a 65535, ou a Loja e o MES na mesma porta, encerra com **ERRO**.
   Porta passada por parâmetro vale para a subida (o instalador a põe como variável de ambiente só do processo, e o
   `docker compose` a usa no lugar do `.env`, que **não é reescrito**) e para o firewall.
3. **Contêineres.** Roda `docker compose up -d --build` (na primeira vez baixa as imagens e compila: alguns minutos).
   Se falhar, para e lembra que uma porta em uso se resolve trocando `PORTA_LOJA`/`PORTA_MES` no `.env`. Depois espera
   o MES e a Loja responderem em `http://localhost:<porta>/api/saude`, até **3 minutos** cada.
4. **Firewall do Windows.** Cria (ou atualiza) duas regras de entrada, TCP, "permitir", nos perfis **Privado** e
   **Domínio**: `AUPRO4000-Loja` (porta da Loja) e `AUPRO4000-MES` (porta do MES). Os nomes são fixos: rodar de novo
   **não duplica** as regras, só religa e atualiza a porta. Mexer no firewall exige administrador:
   - se o `instalar.bat` já foi aberto como administrador, faz direto;
   - senão, abre a janela do Windows pedindo permissão (UAC) e espera até 3 minutos a resposta. A janela elevada
     roda o mesmo script só com o firewall (`-SoFirewall`);
   - permissão negada ou erro: mostra **ATENÇÃO** e o comando para rodar num PowerShell aberto como administrador
     (seção 2.2). A Loja e o MES continuam funcionando neste PC; só os outros computadores não chegam.

   Em seguida confere o perfil das redes: cada rede marcada como **Pública** ganha um aviso ("as regras não valem
   nela") com o comando para torná-la Privada (seção 2.4).
5. **Endereços.** Mostra os endereços neste PC (`http://localhost:8080` e `:8081`) e um par de endereços por IP da
   máquina (IPv4, sem 127.x, 169.254.x e as placas virtuais do Docker, WSL, Hyper-V, VirtualBox e VMware), com o nome
   da placa de rede.

O instalador termina com **código 0** quando a Loja e o MES responderam, e **1** quando um deles não respondeu, o
Docker faltou ou o `docker compose` falhou. O passo do firewall roda mesmo que a Loja ou o MES demorem a responder.

### 2.2 Opções do `scripts\instalar.ps1`

Dá para passar as opções ao `instalar.bat` (ele as repassa) ou rodar o script direto:

| Opção | O que faz |
|---|---|
| (nenhuma) | Os cinco passos acima |
| `-SemFirewall` | Pula o passo 4 (não pede administrador). Útil quando o firewall é gerido pela TI ou quando só este PC vai usar a Loja e o MES |
| `-SoFirewall` | Faz **só** o passo 4, sem conferir o Docker nem subir nada. As portas vêm na mesma ordem do passo 2 (sem `-PortaLoja`/`-PortaMes`, valem as do `.env`). Precisa de PowerShell como administrador; sem ele, termina com ERRO (código 1) |
| `-SoFirewall -WhatIf` | Só mostra as portas resolvidas e o que seria feito nas regras, sem mudar nada. Não precisa de administrador |
| `-PortaLoja <n>`, `-PortaMes <n>` | Portas da Loja e do MES (1 a 65535), em todos os modos. Na instalação normal valem para a subida e para o firewall, **sem reescrever o `.env`**: na próxima vez sem elas, volta a valer o `.env`. Para trocar de vez, mude o `.env` |

Exemplos:

```
instalar.bat -SemFirewall
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\instalar.ps1 -SoFirewall -PortaLoja 8080 -PortaMes 8081
```

O segundo é o comando que o instalador mostra quando a permissão de administrador é negada (com o caminho completo do
script e as portas em uso). Rode num PowerShell aberto como administrador, na pasta do projeto. As portas são
opcionais: sem elas, o `-SoFirewall` usa as do `.env` (ou 8080/8081). Ele nunca cria regra com porta inválida.

### 2.3 Portas e `.env`

- Padrão: **Loja na 8080** e **MES na 8081** (as duas portas publicadas no PC). O `gateway` e o `banco` não publicam
  porta nenhuma: ficam só na rede interna do Docker.
- Para trocar (porta já usada por outro programa, por exemplo), edite o `.env` na pasta do projeto:

  ```
  PORTA_LOJA=8090
  PORTA_MES=8091
  ```

  e rode o `instalar.bat` de novo: ele sobe nas portas novas e **atualiza as regras do firewall** para elas. O `.env`
  é desta máquina e fica fora do git; o `.env.example` é só o modelo.
- O `abrir.bat` lê as portas do `.env` (sem `.env`, usa 8080 e 8081). Ele não confere se a Loja e o MES estão no ar:
  se a página não abrir, rode o `instalar.bat`.

### 2.4 Acesso dos outros computadores da sala

1. No fim do `instalar.bat`, anote o endereço "Na rede" da placa ligada à rede da sala, por exemplo
   `Loja http://192.168.0.50:8080    MES http://192.168.0.50:8081 (Ethernet)`.
2. Nos outros computadores, abra esses endereços no navegador. Cada tela tem no topo o nome do sistema ("AUPRO4000 ·
   Loja" ou "AUPRO4000 · MES") e um botão para abrir o outro, no mesmo endereço com a porta do outro.
3. Se não abrir em outro computador mas abre neste:
   - **Rede Pública:** o Windows marca algumas redes como Públicas, e as regras do instalador (Privado e Domínio) não
     valem nelas. O instalador avisa e mostra o comando. Num PowerShell como administrador:
     `Set-NetConnectionProfile -InterfaceIndex <n> -NetworkCategory Private` (o `<n>` vem no aviso). Só faça isso
     numa rede de confiança (a do laboratório), nunca numa rede aberta.
   - **Regras não criadas:** confira em "Firewall do Windows com Segurança Avançada" → Regras de Entrada as regras
     **AUPRO4000 Loja** e **AUPRO4000 MES**, habilitadas, com a porta certa. Sem elas, rode o comando da seção 2.2.
   - **Antivírus ou firewall de terceiros**, ou isolamento de clientes na rede Wi-Fi: libere as duas portas nele.
   - O IP do PC mudou (DHCP): rode o `instalar.bat` de novo para ver o endereço atual, ou peça à TI um IP fixo.
4. Se precisar de outro endereço nos botões do topo (um nome na rede, por exemplo), defina `MES_URL_PUBLICA` e
   `LOJA_URL_PUBLICA` no `.env`.

### 2.5 Parar, ligar de novo e atualizar

- **Parar:** `parar.bat` (`docker compose down`). Os contêineres são removidos, mas os dados ficam no volume
  `loja-mes-aupro4000_dados-banco`. Para subir de novo, `instalar.bat`. Antes ele confere se o Docker responde e,
  depois, se os contêineres saíram mesmo:

  | Mensagem | Código |
  |---|---|
  | `OK: parado.` | 0 |
  | `OK: nada para parar` (a Loja e o MES não estavam no ar) | 0 |
  | `ATENÇÃO: o Docker não está rodando` (ou não está instalado): já está tudo fora do ar | 2 |
  | `ERRO: o docker compose down falhou` (ou algum contêiner continuou) | 1 |
- **Depois de reiniciar o PC:** os contêineres têm `restart: unless-stopped` e voltam sozinhos quando o Docker Desktop
  inicia (por isso o "Start Docker Desktop when you sign in"). Isso vale se eles estavam no ar: depois do
  `parar.bat` não há contêiner para voltar, e é preciso rodar o `instalar.bat`.
- **Atualizar** para uma versão nova do projeto: troque os arquivos da pasta (mantenha o seu `.env`) e rode o
  `instalar.bat`. O `--build` refaz as imagens com o código novo; o banco e os dados continuam.
- **Desinstalar:** `parar.bat`; para apagar também os dados, `docker compose down -v` (apaga o volume do banco, não
  tem volta). As regras de firewall saem num PowerShell como administrador:
  `Remove-NetFirewallRule -Name AUPRO4000-Loja, AUPRO4000-MES`.

### 2.6 Problemas na instalação

| Mensagem ou sintoma | O que fazer |
|---|---|
| `ERRO: o Docker Desktop não está instalado.` | Instale o Docker Desktop (com WSL 2), reinicie o PC, abra o Docker Desktop uma vez e rode o `instalar.bat` de novo |
| `ERRO: o Docker não ficou pronto em 4 minutos.` | Abra o Docker Desktop, espere "Engine running" (a primeira partida do WSL 2 pode demorar) e rode de novo. Se ele mostrar erro de WSL ou de virtualização, resolva no Docker Desktop antes |
| `ERRO: o docker compose falhou` | Leia as mensagens acima dele. "port is already allocated": troque `PORTA_LOJA`/`PORTA_MES` no `.env`. Sem internet na primeira instalação, as imagens não baixam: a primeira subida precisa de internet; depois, não |
| `ERRO: MES não respondeu em http://localhost:8081/api/saude` (ou a Loja) | Rode `docker compose ps` e `docker compose logs mes` (ou `loja`). Na primeira subida o MySQL demora: rode o `instalar.bat` de novo |
| `ATENÇÃO: o firewall não foi configurado` | Permissão de administrador negada ou sem resposta em 3 minutos. Rode o comando mostrado (seção 2.2) num PowerShell como administrador, ou ignore se só este PC vai usar |
| `ATENÇÃO: a rede '...' está como Pública` | Seção 2.4 |
| A página abre neste PC, mas não nos outros | Seção 2.4 |
| `parar.bat`: `ATENÇÃO: o Docker não está rodando` | O Docker Desktop já estava parado: não há nada no ar para parar |
| `ERRO: porta inválida para PORTA_LOJA (...)` (ou `PORTA_MES`) | O valor indicado entre parênteses (parâmetro, variável de ambiente ou `.env`) não é um número de 1 a 65535: corrija-o |

### 2.7 Sem o instalador (Linux, ou pela linha de comando)

Na pasta do projeto:

```
docker compose up -d --build
```

| Sistema | Endereço | Quem usa |
|---|---|---|
| Loja | **http://localhost:8080** | clientes (vitrine), vendas, professor (catálogo, reiniciar a aula) |
| MES | **http://localhost:8081** | PCP (fila), bancada, qualidade, indicadores, professor (configuração da bancada) |

Nos outros computadores da sala: `http://<ip-do-pc>:8080` e `http://<ip-do-pc>:8081` (no Linux, libere as portas no
firewall da distribuição, se houver).

- Outras portas: variáveis `PORTA_LOJA` e `PORTA_MES` (PowerShell: `$env:PORTA_LOJA='8090'; $env:PORTA_MES='8091';
  docker compose up -d --build`). Para não repetir a cada subida, copie `.env.example` para `.env` na raiz e troque
  as portas lá: o `docker compose` lê o `.env` sozinho (ele fica fora do git, é desta máquina). O link de um sistema
  para o outro usa o mesmo endereço da página com a porta do outro; se precisar de outro endereço (um nome na rede,
  por exemplo), defina `MES_URL_PUBLICA` e `LOJA_URL_PUBLICA`.
- Parar: `docker compose down`. Os dados ficam no volume `loja-mes-aupro4000_dados-banco`. O nome do projeto Compose
  (`loja-mes-aupro4000`) é fixo no `docker-compose.yml` e não depende do nome da pasta.
- Conferir: `docker compose ps` mostra os quatro serviços (`loja`, `mes`, `gateway`, `banco`) como `healthy`.
  `http://localhost:8080/api/saude` mostra a Loja, a base dela e se o MES responde; `http://localhost:8081/api/saude`
  mostra o MES, a base dele e se o gateway responde.
- Teste completo com o simulador: `npm run ponta-a-ponta -- http://localhost:8080 http://localhost:8081`. Precisa do
  Node 24 instalado e **reinicia a aula**: use antes da aula, não durante. Ele para o contêiner `mes` por alguns
  segundos (para conferir que a Loja recusa pedidos sem o MES) e sobe de novo; sem docker à mão, `--sem-docker`.
  Se a pilha foi subida com outro nome de projeto (`docker compose -p <nome> up`), informe o mesmo nome na variável
  `COMPOSE_PROJECT_NAME` ao rodar o teste.

**Se o MES cair**, a Loja continua no ar: mostra o catálogo com um aviso e **recusa os pedidos** com uma mensagem
clara (nada fica gravado pela metade). Quando o MES volta, a Loja retoma de onde parou (faturas e andamento).

## 3. Primeira configuração

Sem login e sem papel.

**No MES → Configuração** (a bancada):

- A tela mostra só **Fábrica**, **IP da CPU** (só na bancada) e **Salvar**; rack, slot, números dos DBs, velocidade
  do simulador e margem de prazo ficam na seção **Avançado**, fechada (toque no título para abrir).
- **Fábrica: Bancada (S7)** já vem configurada com a CPU da bancada: IP **10.0.100.20** (rack 0, slot 1, DB MES
  **40** e DB MB_Simulador **41**). A caixa "Gateway" tem que mostrar "Gateway conectado", "Assinatura do DB MES
  conferida" e "CLP respondendo", e a linha "CPU 10.0.100.20 · rack 0 · slot 1 · DB MES 40 · DB MB_Simulador 41".
- **Outro IP:** troque o IP e clique em **Salvar**. O MES procura sozinho os DBs pela assinatura na CPU, grava os
  números achados e o gateway troca na hora. Se não achar o DB MES, salva o resto, deixa os DBs como estavam e mostra
  "DB MES não encontrado na CPU …: confira o IP, o PUT/GET e o download do programa". Rack e slot diferentes do
  padrão ficam no **Avançado**, que também tem **Procurar DBs pela assinatura** (só procura, sem gravar) e
  **Restaurar a conexão padrão** (põe de volta no formulário a conexão de fábrica; vale depois de **Salvar**).
- **Fábrica: Simulador**: para a aula sem a bancada (aprender, demonstrar, testar). A velocidade (no **Avançado**,
  padrão 20×) faz uma batelada de ~15 min durar menos de 1 min. Escolha, **Salvar**; para voltar à bancada, escolha
  "Bancada (S7)" e **Salvar**.
- **Padrão de outra instalação** (outra bancada, outro IP): antes da **primeira** subida, defina no `.env` as
  variáveis `CLP_DRIVER`, `CLP_IP`, `CLP_RACK`, `CLP_SLOT`, `CLP_DB_MES` e `CLP_DB_PROCESSO` (ver `.env.example`).
  Elas só mudam o padrão: com a base do MES já criada, quem manda é a tela de Configuração.
- **Instalação que já existia** (de antes de a bancada virar o padrão): na primeira partida da versão nova, o MES troca
  sozinho a configuração que ainda estava no padrão antigo, nunca mexido (Simulador, 192.168.0.1, DB 1), para a
  conexão com a CPU da bancada. Se alguém já tinha configurado outra coisa, fica como estava. Isso acontece uma vez só.
- **Reiniciar o MES** apaga só as ordens e os registros do MES (os pedidos da Loja ficam sem produção).

**Na Loja → Configuração**:

- **Catálogo**: produtos, preços, receitas e tolerâncias.
- **Reiniciar a aula** apaga os pedidos, clientes e faturas da Loja e manda o MES apagar as ordens e os registros
  dele (marca o início da aula, para o OEE). O catálogo e a configuração da bancada ficam. Se o MES não responder,
  nada é apagado. É este o botão do começo da aula.

## 4. A CPU da bancada

Veja [programa-clp.md](programa-clp.md). Em resumo:

- Propriedades da CPU → Protection & Security → **"Permit access with PUT/GET communication from remote partner"**
  marcado, e a configuração de hardware carregada. Sem isso, toda leitura volta com o erro 16#8104.
- O DB `MES` ([clp/MES.db](clp/MES.db)) importado, **sem** "Optimized block access" e retentivo (como o arquivo
  declara).
- Para o MES (e a vitrine) mostrarem temperatura e nível ao vivo, informe também o número do DB `MB_Simulador` (o
  "Procurar" acha os dois). Na CPU da bancada: DB `MES` = DB40 e DB `MB_Simulador` = DB41 (os padrões).

## 5. Rede

- Só a **Loja** e o **MES** publicam portas no PC (8080 e 8081). O `gateway` e o `banco` ficam só na rede interna do
  Compose.
- A Loja fala com o MES pela rede interna (`MES_URL=http://mes:8081`); nunca com o gateway nem com a base do MES.
- O `gateway` é o único que fala com o CLP (ISO-on-TCP, porta 102). No Docker Desktop, a rede padrão (`bridge`) já
  alcança a LAN do PC. Se o gateway não conectar (veja a caixa "Gateway" na Configuração do MES):
  1. Confira se o PC alcança a CPU: `ping <ip-da-cpu>`.
  2. No Linux, use a rede do host: no `docker-compose.yml`, acrescente `network_mode: host` ao serviço `gateway`,
     troque o `GATEWAY_URL` do `mes` para `http://host.docker.internal:4000` e acrescente
     `extra_hosts: ["host.docker.internal:host-gateway"]` ao `mes`. O healthcheck do gateway continua valendo.

## 6. Backup

Os dados ficam no volume Docker `loja-mes-aupro4000_dados-banco` (`dados-banco` no `docker-compose.yml`; um MySQL
com as duas bases). Copie as duas:

```
docker compose exec -T banco mysqldump -uloja -ploja loja > backup-loja.sql
docker compose exec -T banco mysqldump -umes -pmes mes > backup-mes.sql
```

Para restaurar (com os sistemas parados, para não gravarem no meio):

```
docker compose stop loja mes
docker compose exec -T banco mysql -uloja -ploja loja < backup-loja.sql
docker compose exec -T banco mysql -umes -pmes mes < backup-mes.sql
docker compose start mes loja
```

Restaure as duas do mesmo momento: a Loja guarda o número das OPs e o ponto onde parou no feed de mudanças do MES.

As bases e os usuários são criados na primeira subida por [docker/banco/01-bases.sql](../docker/banco/01-bases.sql)
(só quando o volume está vazio). As senhas estão fixas ali e no `docker-compose.yml` (instalação offline e local).
Troque-as nos dois lugares se o PC estiver numa rede compartilhada; com o volume já criado, troque também no MySQL
(`ALTER USER`) ou recrie o volume (`docker compose down -v`, que **apaga os dados**).

## 7. Supervisório BlueplantX: MCP para o Claude Code

O BlueplantX (Altus) traz servidores MCP para o Claude Code. O **`configurar-mcp-blueplant.bat`** (na raiz) registra
dois deles no **escopo de usuário**: valem para qualquer pasta do PC e não dependem deste repositório. Para outro PC,
basta copiar o `.bat` e o `scripts\configurar-mcp-blueplant.ps1` (mantendo a pasta `scripts`) e dar dois cliques.

| Registro | Servidor | O que faz |
| --- | --- | --- |
| `blueplantx` | `RuntimeMCP.exe` (10.1.5+; antes, `TMCPServerStdio.exe`) | **Lê** o projeto rodando no Runtime: tags, alarmes, histórico. Comece pelo `runtime_connect`. |
| `blueplantx-designer` | `DesignerMCP.exe` (10.1.5+, sem argumentos) | Controla o **Designer aberto** e **edita o projeto** (ler e gravar objetos, telas, ações do Designer, capturas de tela, busca na documentação). As mudanças valem na hora, sem salvar. Comece pelo `list_solutions` ou `open_solution`. |

Os dois ficam em `C:\Program Files\Altus\BlueplantX\bp-10\net10.0` (precisam do .NET 10). O `ConsoleMCP` (edição
por arquivos JSON, sem o Designer) não é registrado.

Pré-requisitos:

- BlueplantX instalado (o script procura o `RuntimeMCP.exe` e o `TMCPServerStdio.exe` em `C:\Program Files\Altus` e
  `C:\Program Files (x86)\Altus`, usa o mais novo e passa os argumentos certos para cada um; o `DesignerMCP.exe` é
  procurado na mesma pasta).
- Claude Code instalado (comando `claude` no terminal).
- `blueplantx`: um projeto **rodando no Runtime** (porta 3101 no perfil Production; 3201 no Development) e um usuário
  com permissão de leitura. Sem o Runtime, as ferramentas não trazem dados.
- `blueplantx-designer`: o projeto **aberto no Designer**. Ele grava no projeto de verdade: peça ao Claude para ler
  antes de mudar e faça backup do projeto antes de alterações grandes.

**Atenção:** ligue cada servidor em **um só cliente** no mesmo PC (o Claude Code **ou** o Claude Desktop com as
extensões `.mcpb`). Dois clientes no mesmo servidor abrem processos duplicados, que ficam órfãos se a sessão cair.

Opções (no `.bat` ou no `.ps1`): `-Caminho "<...>\RuntimeMCP.exe"`, `-Host` (padrão `localhost`), `-Porta`
(3101), `-Usuario` (`guest`), `-Senha` (vazia) e `-SemDesigner` (não registra o `blueplantx-designer` e remove o
registro anterior). Rodar de novo substitui os registros anteriores, sem duplicar (por exemplo, depois de atualizar o
BlueplantX, que muda a pasta). A senha fica só na configuração do Claude Code do usuário
(`%USERPROFILE%\.claude.json`), nunca no repositório. Depois de registrar, reinicie o Claude Code. Para conferir:
`claude mcp get blueplantx` e `claude mcp get blueplantx-designer`; para remover:
`claude mcp remove <nome> --scope user`.
