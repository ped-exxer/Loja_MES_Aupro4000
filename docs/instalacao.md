# Guia de instalação

A AUPRO4000 roda **offline**, no **PC do equipamento** (o PC da bancada), que roda tudo. São **dois sistemas, em
dois endereços**: a **Loja** (vitrine, pedidos, faturas, catálogo) e o **MES** (fila, bancada, qualidade, indicadores,
configuração da bancada), mais o **supervisório BlueplantX** (a supervisão do processo). Uma instalação atende uma
bancada.

**Um `instalar.bat` instala tudo no PC do equipamento**: Loja, MES, gateway, banco e supervisório, com uma permissão
de administrador só, e cria na área de trabalho os atalhos **AUPRO4000 Loja**, **AUPRO4000 MES** e **AUPRO4000
Supervisório**. Supervisório num PC separado é a exceção (`instalar.bat -SoSupervisorio`, seção 2.3).

Para a aula em si (o que preparar, o roteiro, os experimentos com o simulador e os problemas comuns), veja o
[Guia da aula](guia-aula.md), em PDF em [pdf/AUPRO4000 - Guia da aula.pdf](<pdf/AUPRO4000 - Guia da aula.pdf>).

O supervisório BlueplantX (licença, partida, portas, problemas) tem guia próprio: [Instalação do supervisório](supervisorio.md), em PDF em [pdf/AUPRO4000 - Instalação do supervisório.pdf](<pdf/AUPRO4000 - Instalação do supervisório.pdf>).

```
 navegador ──▶ Loja :8080 ──HTTP──▶ MES :8081 ──HTTP──▶ gateway (127.0.0.1:4000) ──S7 PUT/GET (porta 102)──▶ CLP
                  │                    │
                  └─ base "loja"       └─ base "mes"        (um MariaDB em 127.0.0.1:3306, um usuário para cada base)
```

**Instalação padrão: serviços do Windows, sem Docker.** Um pacote offline (um zip) traz tudo: o programa, o Node 24,
o MariaDB, o WinSW e os instaladores do .NET 10 que o supervisório precisa. O `instalar.bat` instala quatro serviços que sobem sozinhos com o Windows e o supervisório (o
BlueplantX é instalado à parte, antes). O **Docker Compose** continua como alternativa (seção 2.9).

| Serviço do Windows | O quê | Porta |
|---|---|---|
| `AUPRO4000-MariaDB` | o banco: bases `loja` e `mes`, um usuário para cada | 127.0.0.1:3306 (só neste PC) |
| `AUPRO4000-Gateway` | o único que fala com o CLP (driver S7 ou simulado); só o MES fala com ele | 127.0.0.1:4000 (só neste PC) |
| `AUPRO4000-MES` | API e tela do MES | 8081 (rede) |
| `AUPRO4000-Loja` | API e tela da Loja | 8080 (rede) |

| Pasta | O quê |
|---|---|
| `C:\Program Files\AUPRO4000` | o programa (`app`, `runtime\node`, `runtime\mariadb`, `runtime\winsw`, `servicos`, `icones`, scripts e `.bat`). A atualização troca tudo aqui |
| `C:\ProgramData\AUPRO4000\mariadb` | os dados do banco (a atualização não mexe) |
| `C:\ProgramData\AUPRO4000\config\aupro4000.env` | portas e senhas do banco desta instalação (geradas na primeira vez; só administradores leem) |
| `C:\ProgramData\AUPRO4000\logs` | logs dos serviços e do instalador |
| `C:\ProgramData\AUPRO4000\backup` | backups (`backup.bat`, migração do Docker) |

## 1. O que precisa

- Windows 10/11 (64 bits) e uma conta com permissão de **administrador** para instalar (a janela do Windows pede uma
  vez). Não precisa de Docker, de Node nem de internet no PC da escola.
- O **pacote de instalação** (`AUPRO4000-instalador-v<versão>-<data>-<commit>.zip`, uns 145 MB), montado no PC de desenvolvimento
  (seção 2.1).
- Portas livres: 8080 (Loja) e 8081 (MES) para a rede; 3306 e 4000 só neste PC (se estiverem ocupadas, o instalador
  escolhe a próxima livre).
- Rede com a CPU S7-1200 da bancada (só para usar a bancada física; com o simulador, não precisa).
- Para o supervisório: o **BlueplantX 10.1.5** (Altus) instalado antes. Sem ele, o `instalar.bat` instala o resto,
  avisa e termina com o código 3; depois de instalar o BlueplantX, basta rodar o `instalar.bat` de novo. Sem licença
  de Runtime, o supervisório roda em **avaliação** e para a cada ~4 horas ([supervisorio.md](supervisorio.md)).
- O **.NET 10 (x64)** que o Runtime do BlueplantX usa **vem no pacote** (desde a v1.0.3): se faltar no PC, o
  `instalar.bat` instala sozinho, sem internet (passo 8). Não precisa instalar à parte.
- O PC fica ligado durante a aula: é ele que serve a Loja e o MES para os outros computadores da sala.

## 2. Instalar no Windows (serviços)

### 2.1 Montar o pacote (no PC de desenvolvimento, uma vez por versão)

Na pasta do projeto, com o Node 24 e internet:

```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\montar-pacote.ps1
```

1. Baixa (só na primeira vez; fica em `dist\downloads`) o **Node 24** portátil (zip do nodejs.org, conferido pelo
   `SHASUMS256.txt` e pela assinatura digital do `node.exe`), o **MariaDB LTS** (zip do mariadb.org) e o **WinSW**
   (GitHub), os dois conferidos pelo SHA-256 fixado no script, e os instaladores x64 do **.NET 10** que o Runtime
   do supervisório precisa: o **Windows Desktop Runtime** (traz também o .NET Runtime) e o **ASP.NET Core
   Runtime**, da versão 10.0.x mais recente do `releases.json` oficial da Microsoft (cada um conferido pelo SHA-512
   publicado nele e pela assinatura digital da Microsoft). Sem internet, usa a cópia do `releases.json` guardada em
   `dist\downloads`.
2. `npm ci` e build das duas telas (Vite).
3. Copia só o necessário: o back-end `.ts` (sem os testes), as telas compiladas, as dependências de produção, o
   `node.exe`, o MariaDB sem os arquivos de desenvolvimento, o WinSW, os instaladores do .NET 10 (em
   `runtime\dotnet-instaladores`, com o `SHA512SUMS.txt`), os `.bat` e scripts, a solução do
   supervisório, os ícones dos atalhos (`icones\`, gerados por `scripts\gerar-icones.ps1`) e os manuais em PDF.
4. Grava `VERSAO.txt` no pacote (versão, data e commit) e gera
   `dist\AUPRO4000-instalador-v<versão>-<data>-<commit>.zip` (ex.: `AUPRO4000-instalador-v1.0.0-2026.12.05-c10d0a7.zip`,
   com `-modificado` no fim se havia mudança não commitada) e mostra o tamanho (uns 145 MB, dos quais uns 68 MB são
   os instaladores do .NET).
5. Só depois de o zip novo ficar pronto, apaga de `dist\` os zips `AUPRO4000-instalador-*.zip` anteriores e as pastas
   `dist\pacote\AUPRO4000-*` antigas: fica sempre só o pacote mais novo (o zip e a sua pasta). O cache dos downloads
   (`dist\downloads`: Node, MariaDB, WinSW e .NET) é mantido, para não baixar de novo. Se a montagem falhar, nada é apagado.

**Versão do produto.** A fonte única é o campo `"version"` do `package.json` da raiz (versão semântica `x.y.z`; a
primeira entregue ao equipamento é a `1.0.0`; os `package.json` dos workspaces ficam em `0.0.0` e não contam). Antes
de montar um pacote novo para entregar:

1. Suba a versão no `package.json` da raiz: o último número para correções (`1.0.1`), o do meio para funções novas
   (`1.1.0`), o primeiro para mudanças que quebram o que já existe (`2.0.0`). O jeito mais simples é
   `npm version patch --no-git-tag-version` (ou `minor`/`major`), que atualiza também o `package-lock.json`.
2. Commite (`Versão 1.0.1`, por exemplo) e só depois monte o pacote, para o nome sair com o commit limpo, sem
   `-modificado`.

O `instalar.bat` mostra a versão no início (`AUPRO4000 v1.0.0 (2026.12.05, c10d0a7)`) e, se já houver uma instalação,
de qual para qual está atualizando (`atualizando de v1.0.0 para v1.0.1`); a versão instalada fica em
`C:\ProgramData\AUPRO4000\instalacao.json` (campos `versao`, `pacote`, `data` e `commit`). `-Versao x.y.z` no
`montar-pacote.ps1` usa outra versão sem mexer no `package.json` (só para testes).

Opções: `-SemBuild` (usa o build que já existe), `-SoBaixar` (só baixa e confere). Nada disso vai para o git
(`dist\` está no `.gitignore`). Para trocar a versão do Node, do MariaDB ou do WinSW, mude a versão e o SHA-256 no
começo do script. O .NET acompanha sozinho a última versão 10.0.x (a versão usada fica no `VERSAO.txt`, `dotnet=`).

### 2.2 Instalar: `instalar.bat`

No PC do equipamento: instale antes o BlueplantX 10.1.5 (para o supervisório), copie o zip, **extraia** (botão
direito → Extrair tudo), entre na pasta e dê dois cliques no **`instalar.bat`**. A janela do Windows pede permissão de administrador **uma vez**; confirme. A instalação roda numa
janela minimizada e tudo aparece na janela do `instalar.bat`, passo a passo (`== 1. ...`), com o resultado em `OK:`
(verde), `ATENÇÃO:` (amarelo) ou `ERRO:` (vermelho):

1. **Pacote.** Confere que a pasta é um pacote (`runtime\node`, `runtime\mariadb`, `runtime\winsw`, `app`) e mostra a
   versão. Rodado na pasta do projeto (sem pacote), para e explica como montar o pacote.
2. **Configuração.** Cria `C:\ProgramData\AUPRO4000\config\aupro4000.env` na primeira vez, com as portas e **senhas
   novas** para o banco (aleatórias; o arquivo só é lido por administradores). Se já existe, **mantém** (senhas e
   ajustes). Portas, nesta ordem: o parâmetro `-PortaLoja`/`-PortaMes`, a configuração, o `.env` da pasta do pacote,
   o padrão (8080 e 8081).
3. **Serviços em execução e portas.** Numa atualização, para a Loja, o MES e o gateway. Confere se as portas estão
   livres; se não, diz qual programa as ocupa (o Docker da instalação antiga, por exemplo: `parar.bat -Docker`, ou
   `instalar.bat -MigrarDoDocker`, seção 2.8).
4. **Programa.** Copia para `C:\Program Files\AUPRO4000` (`-Destino` muda). O MariaDB só é copiado quando a versão
   muda.
5. **Banco.** Na primeira vez, cria a base em `C:\ProgramData\AUPRO4000\mariadb` (`mariadb-install-db`) e o serviço
   `AUPRO4000-MariaDB`, só em `127.0.0.1`. Depois roda o `docker\banco\01-bases.sql` (o mesmo do Docker: bases
   `loja` e `mes`, um usuário para cada) e grava as senhas da configuração. Os dados que já estão lá **ficam**.
6. **Serviços da Loja, do MES e do gateway** (WinSW, conta LocalService): partida automática, depois do banco,
   reinício automático em falha (5 s, 10 s, 30 s), logs em `C:\ProgramData\AUPRO4000\logs`. Inicia os três e espera
   o MES e a Loja responderem em `/api/saude` (até 3 minutos cada).
7. **Firewall.** Cria ou atualiza as regras `AUPRO4000-Loja` e `AUPRO4000-MES` (entrada, TCP, perfis **Domínio**,
   **Privado** e **Público**; nomes fixos, não duplicam: rodar de novo atualiza a porta e os perfis). O perfil
   Público entra porque a rede Wi-Fi da bancada fica classificada como Pública no Windows.
8. **Supervisório BlueplantX** (`8.1` a `8.6`, o mesmo do [guia do supervisório](supervisorio.md)): confere o
   BlueplantX 10.1 e o **.NET 10 (x64)** (`Microsoft.NETCore.App`, `Microsoft.AspNetCore.App` e
   `Microsoft.WindowsDesktop.App` 10.x, pelo `dotnet --list-runtimes`); se faltar algum, instala em silêncio os
   instaladores do pacote (`/install /quiet /norestart`, logs `dotnet-*.log` em `C:\ProgramData\AUPRO4000\logs`),
   confere de novo e segue (se ainda faltar, para com erro). Depois copia a solução (se houver outra diferente, pergunta **antes** da janela de administrador e
   guarda a antiga com data e hora), cria o atalho na **Inicialização de todos os usuários** (sobe o Runtime na
   sessão do usuário e abre as telas; sem serviço do Windows, porque sem licença de Runtime o BlueplantX não roda
   como serviço), libera a porta 3101 e testa a rede até o CLP. Um serviço `TStartup-AUPRO4000_Supervisorio` de uma
   instalação anterior é removido. Sem o BlueplantX, pula e avisa.
9. **Atalhos na área de trabalho** (a Área de Trabalho Pública, `C:\Users\Public\Desktop`: valem para todos os
   usuários). Rodar de novo recria, sem duplicar:

   | Atalho | Abre | Ícone |
   |---|---|---|
   | **AUPRO4000 Loja** (`.url`) | `http://localhost:8080/` no navegador padrão | `icones\loja.ico` (L sobre o roxo Exxer) |
   | **AUPRO4000 MES** (`.url`) | `http://localhost:8081/` no navegador padrão | `icones\mes.ico` (M) |
   | **AUPRO4000 Supervisório** (`.lnk`, só com o supervisório instalado) | as telas do BlueplantX; se o Runtime estiver parado (depois de ligar o PC ou das ~4 h da avaliação), sobe o Runtime antes; se as telas já estiverem abertas, traz para a frente | `icones\supervisorio.ico` (S) |

   Os ícones ficam em `C:\Program Files\AUPRO4000\icones`; as portas são as da instalação.
10. **Endereços.** Neste PC e na rede (um par por placa de rede).

Termina com **código 0** quando a Loja e o MES responderam e o supervisório ficou instalado, **1** em erro (a
mensagem diz o passo; se só o supervisório falhou, a Loja e o MES ficam instalados), **3** quando a Loja e o MES
ficaram instalados mas falta o supervisório (BlueplantX não instalado) e o código do Windows quando a permissão de
administrador é negada. O log de cada instalação fica em
`C:\ProgramData\AUPRO4000\logs\instalar-<data-hora>.log`.

Na pasta instalada ficam os mesmos `.bat`: `abrir.bat` (abre as duas telas), `parar.bat`, `backup.bat`,
`desinstalar.bat` e o próprio `instalar.bat` (refaz os serviços sem copiar nada). Rodar o `instalar.bat` de novo é
seguro: atualiza, completa o que faltou (o supervisório, por exemplo) e não duplica serviços, regras nem atalhos.

### 2.3 Opções do `instalar.bat`

| Opção | O que faz |
|---|---|
| (nenhuma) | A instalação completa do PC do equipamento acima (Loja, MES, banco, supervisório, atalhos) |
| `-SemSupervisorio` | Só a Loja, o MES, o gateway e o banco (e os atalhos da Loja e do MES) |
| `-SoSupervisorio` | Só o supervisório, num **PC separado** da Loja/MES ([supervisorio.md](supervisorio.md)); com `-ServidorLojaMes <ip>` mostra, testa e cria atalhos da Loja e do MES desse PC. O `instalar-supervisorio.bat` é o mesmo que `instalar.bat -SoSupervisorio` |
| `-ComServico` | Supervisório com o Runtime como serviço do Windows (só com a licença de Runtime ativada; se o serviço não abrir a porta 3101 em 90 s, volta para o modo sem serviço) |
| `-Substituir` | Troca a solução do supervisório sem perguntar (a antiga é guardada com data e hora) |
| `-SemAtalhos` | Não cria os atalhos na área de trabalho |
| `-Docker` | O modo Docker Compose (seção 2.9), na pasta do projeto (sem supervisório e sem atalhos) |
| `-PortaLoja <n>`, `-PortaMes <n>` | Portas da Loja e do MES (1 a 65535). Na instalação nativa ficam gravadas na configuração |
| `-Destino <pasta>` | Pasta do programa (padrão `C:\Program Files\AUPRO4000`) |
| `-MigrarDoDocker` | Traz os dados da instalação Docker (seção 2.8) |
| `-Restaurar <pasta>` | Importa `loja.sql` e `mes.sql` dessa pasta (um backup) no MariaDB, **substituindo** as bases |
| `-SemFirewall` | Não mexe no firewall, nem da Loja/MES nem do supervisório (quando a TI cuida dele, ou só este PC usa os sistemas) |
| `-WhatIf` | Só mostra o que seria feito (não pede administrador, não muda nada); vale em todos os modos, inclusive `-Docker` |

Exemplos: `instalar.bat -WhatIf`, `instalar.bat -PortaLoja 8090 -PortaMes 8091`, `instalar.bat -SemSupervisorio`,
`instalar.bat -SoSupervisorio -ServidorLojaMes 10.0.100.101`. `-Servidor` e `-Supervisorio` (nomes antigos) ainda
são aceitos: o primeiro é o mesmo que sem opção, o segundo o mesmo que `-SoSupervisorio`.

### 2.4 Portas e configuração

- Padrão: **Loja na 8080** e **MES na 8081** (as duas abertas para a rede). O gateway (4000) e o banco (3306) ficam
  só em `127.0.0.1`: ninguém de fora os alcança.
- Para trocar: `instalar.bat -PortaLoja 8090 -PortaMes 8091` (fica gravado), ou edite
  `C:\ProgramData\AUPRO4000\config\aupro4000.env` (como administrador) e rode o `instalar.bat` de novo. As regras do
  firewall acompanham.
- Na configuração também ficam (opcionais) `CLP_DRIVER`, `CLP_IP`, `CLP_RACK`, `CLP_SLOT`, `CLP_DB_MES` e
  `CLP_DB_PROCESSO` (o padrão de uma instalação nova, seção 3) e `MES_URL_PUBLICA`/`LOJA_URL_PUBLICA` (o endereço dos
  botões do topo). Numa instalação nova, o instalador os copia do `.env` da pasta do pacote, se houver.
- As senhas do banco (`SENHA_BANCO_ROOT`, `SENHA_BANCO_LOJA`, `SENHA_BANCO_MES`) são geradas na primeira vez. Não as
  troque só no arquivo: o banco continuaria com as antigas.
- O `abrir.bat` lê as portas de `C:\ProgramData\AUPRO4000\instalacao.json` (sem senha), que o instalador grava.

### 2.5 Acesso dos outros computadores da sala

1. No fim do `instalar.bat`, anote o endereço "Na rede" da placa ligada à rede da sala, por exemplo
   `Loja http://192.168.0.50:8080    MES http://192.168.0.50:8081 (Ethernet)`.
2. Nos outros computadores, abra esses endereços no navegador. Cada tela tem no topo o nome do sistema ("AUPRO4000 ·
   Loja" ou "AUPRO4000 · MES") e um botão para abrir o outro, no mesmo endereço com a porta do outro.
3. Se não abrir em outro computador mas abre neste:
   - **Regras não criadas:** confira em "Firewall do Windows com Segurança Avançada" → Regras de Entrada as regras
     **AUPRO4000 Loja** e **AUPRO4000 MES**, habilitadas, com a porta certa. Sem elas, rode o `instalar.bat` de novo.
   - **Antivírus ou firewall de terceiros**, ou isolamento de clientes na rede Wi-Fi: libere as duas portas nele.
   - O IP do PC mudou (DHCP): rode o `abrir.bat`/`instalar.bat -WhatIf` para ver o endereço atual, ou peça à TI um IP
     fixo.
4. Se precisar de outro endereço nos botões do topo (um nome na rede, por exemplo), defina `MES_URL_PUBLICA` e
   `LOJA_URL_PUBLICA` na configuração (seção 2.4).

### 2.6 Parar, atualizar, desinstalar

- **Parar:** `parar.bat` para a Loja, o MES, o gateway e o banco, nessa ordem (pede administrador; `-SoApp` deixa o
  banco no ar). Os dados ficam. Os serviços continuam com partida automática: voltam quando o Windows reiniciar;
  para subir já, `instalar.bat` (da pasta instalada ou do pacote) ou `services.msc`.

  | Mensagem | Código |
  |---|---|
  | `OK: parado.` / `OK: nada para parar` | 0 |
  | `ERRO: não pararam: ...` (ou permissão negada) | 1 |
- **Depois de reiniciar o PC:** os quatro serviços sobem sozinhos, sem ninguém entrar no Windows (o banco primeiro;
  a Loja, o MES e o gateway dependem dele).
- **Atualizar** para uma versão nova: extraia o pacote novo e rode o `instalar.bat` dele. Ele para os serviços,
  troca o programa, refaz os serviços e sobe tudo de novo; o **banco e a configuração ficam** (o MariaDB só é
  trocado se a versão do pacote for outra, e aí o instalador roda o `mariadb-upgrade`). Faça um `backup.bat` antes.
- **Desinstalar:** `desinstalar.bat` para e remove os quatro serviços, as regras do firewall, os três atalhos da
  área de trabalho e a pasta do programa.
  **Os dados ficam** em `C:\ProgramData\AUPRO4000` (banco, configuração, logs, backups): instalar de novo reaproveita
  tudo. Para apagar também os dados, sem volta: `desinstalar.bat -ApagarDados` (pede para digitar `APAGAR`).
  `-WhatIf` mostra o que seria feito. O supervisório não é tocado (`parar-supervisorio.bat -Remover` tira a
  partida automática dele; o `abrir-supervisorio.bat` continua abrindo as telas).

### 2.7 Logs e serviços

- `C:\ProgramData\AUPRO4000\logs`:
  - `AUPRO4000-Loja.out.log` e `.err.log` (o mesmo para `MES` e `Gateway`): o que o processo escreve; trocados a
    cada 10 MB, os 5 últimos guardados. `AUPRO4000-<serviço>.wrapper.log`: partidas, paradas e reinícios (WinSW).
  - `mariadb.err`: o log do MariaDB.
  - `instalar-<data-hora>.log`, `parar-...`, `desinstalar-...`, `backup-...`: cada execução dos `.bat`.
- `services.msc` mostra os quatro como **AUPRO4000 ...**. Num PowerShell como administrador:
  `Get-Service AUPRO4000-*`, `Restart-Service AUPRO4000-MES`.
- Se o processo da Loja, do MES ou do gateway cair, o serviço volta sozinho em 5 s (depois 10 s e 30 s; a contagem
  zera em 1 hora). O MES reconcilia com o CLP ao voltar (como no reinício do contêiner).

### 2.8 Migrar do Docker para os serviços

Num PC que já roda a Loja e o MES no Docker, com o Docker Desktop aberto e os contêineres no ar:

```
instalar.bat -MigrarDoDocker
```

Antes de instalar, ele exporta as bases `loja` e `mes` do contêiner `banco` para
`C:\ProgramData\AUPRO4000\backup\docker-<data-hora>\` (`loja.sql`, `mes.sql`), para os contêineres
(`docker compose down`, **sem apagar o volume** `loja-mes-aupro4000_dados-banco` (o nome é o do projeto antigo; o projeto Compose hoje é
`aupro4000`), que fica como segurança) e, depois de
criar o banco, importa as duas bases antes de subir a Loja e o MES. A configuração da bancada (driver, IP, DBs) vem
junto, na base do MES. Se a exportação falhar, nada é mudado. Para voltar ao Docker: `desinstalar.bat` e
`instalar.bat -Docker` na pasta do projeto (o volume continua lá).

### 2.9 Alternativa: Docker Compose

Para quem prefere contêineres (ou no Linux). Precisa do **Docker Desktop** (Windows, com WSL 2; marque "Start Docker
Desktop when you sign in") ou do Docker com o Compose (Linux), e de internet na primeira subida (imagens).

- **No Windows, pela pasta do projeto:** `instalar.bat -Docker`. Confere o Docker Desktop (inicia se estiver parado,
  espera até 4 minutos), cria o `.env` a partir do `.env.example` se não existir (portas: parâmetro > variável de
  ambiente > `.env` > 8080/8081; o `.env` não é reescrito), roda `docker compose up -d --build`, espera a Loja e o
  MES, libera o firewall (as mesmas regras, nos três perfis; pede administrador só para isso; `-SoFirewall [-WhatIf]` faz só essa parte) e mostra os
  endereços. Parar: `parar.bat -Docker` (`docker compose down`; os dados ficam no volume).
- **Pela linha de comando** (Windows ou Linux), na pasta do projeto: `docker compose up -d --build`. Outras portas:
  `PORTA_LOJA`/`PORTA_MES` (no `.env` ou na variável de ambiente). `docker compose ps` mostra os quatro serviços
  (`loja`, `mes`, `gateway`, `banco` com MySQL 8.4) como `healthy`. Parar: `docker compose down`; apagar os dados
  também: `docker compose down -v` (sem volta).
- Os contêineres têm `restart: unless-stopped` e voltam quando o Docker Desktop inicia.
- No Docker, `CLP_*`, `PORTA_*` e `*_URL_PUBLICA` vão no `.env` (ver `.env.example`); senhas fixas no
  `docker-compose.yml` e no `docker/banco/01-bases.sql`.
- Teste completo com o simulador: `npm run ponta-a-ponta -- http://localhost:8080 http://localhost:8081` (precisa
  do Node 24 e **reinicia a aula**: use antes da aula). Ele para o contêiner `mes` por alguns segundos para conferir
  que a Loja recusa pedidos sem o MES; `--sem-docker` pula isso (use com a instalação nativa). Pilha com outro nome
  de projeto: `COMPOSE_PROJECT_NAME`.

**Se o MES cair**, a Loja continua no ar: mostra o catálogo com um aviso e **recusa os pedidos** com uma mensagem
clara (nada fica gravado pela metade). Quando o MES volta, a Loja retoma de onde parou (faturas e andamento).

### 2.10 Problemas na instalação

| Mensagem ou sintoma | O que fazer |
|---|---|
| `ERRO: esta pasta não é um pacote de instalação` | Rodou o `instalar.bat` na pasta do projeto: monte o pacote (seção 2.1) e use o do zip, ou `instalar.bat -Docker` |
| `ERRO: a permissão de administrador foi negada` | Rode de novo e clique **Sim** na janela do Windows (precisa de uma conta de administrador) |
| `ERRO: a porta 8080 (Loja) está em uso por ...` | Outro programa usa a porta. `wslrelay`/`com.docker...`: é o Docker (`parar.bat -Docker` ou `-MigrarDoDocker`). Outro: feche-o ou use `-PortaLoja`/`-PortaMes` |
| `ERRO: o MariaDB não respondeu` | Veja `C:\ProgramData\AUPRO4000\logs\mariadb.err` |
| `ERRO: MES não respondeu em http://localhost:8081/api/saude` (ou a Loja) | Veja `AUPRO4000-MES.err.log` e `.out.log` em `C:\ProgramData\AUPRO4000\logs` |
| `ERRO: a pasta C:\ProgramData\AUPRO4000\mariadb não está vazia e não tem my.ini` | Sobrou uma base incompleta: mova a pasta para outro lugar e instale de novo |
| A página abre neste PC, mas não nos outros | Seção 2.5 |
| `ATENÇÃO: o BlueplantX 10.1 não está instalado` (código 3) | A Loja e o MES ficaram instalados. Instale o BlueplantX 10.1.5 e rode o `instalar.bat` de novo |
| "ERRO: falta o .NET 10 (...) e o instalador (...) não está em ..." | Rodou um `instalar.bat` que não é o do pacote v1.0.3 ou mais novo (ou a pasta `runtime\dotnet-instaladores` sumiu): extraia o zip de novo e rode o `instalar.bat` de dentro dele |
| "ERRO: o instalador ...-runtime-...exe terminou com código ..." ou "depois de instalar, ainda falta o .NET 10" | Veja `dotnet-*.log` em `C:\ProgramData\AUPRO4000\logs`. Reinicie o PC (atualização do Windows pendente) e rode o `instalar.bat` de novo |
| Ao abrir o supervisório: "O .NET não está instalado neste PC" ou "Falta o .NET 10" | Rode o `instalar.bat` do pacote (v1.0.3 ou mais novo) de novo: ele instala o .NET 10 e depois abra pelo atalho |
| `ERRO: o supervisório não ficou instalado por completo` | Veja o passo 8 ([supervisorio.md](supervisorio.md), "Problemas comuns") e rode o `instalar.bat` de novo |
| O supervisório para depois de umas 4 horas | Licença de Runtime em avaliação: reabra pelo atalho **AUPRO4000 Supervisório** ([supervisorio.md](supervisorio.md)) |
| Atalho sem o ícone (ícone em branco) | O Windows guarda os ícones em cache: rode o `instalar.bat` de novo ou reinicie a sessão do Windows |
| Docker: `ERRO: o Docker Desktop não está instalado` / `não ficou pronto em 4 minutos` | Instale o Docker Desktop (WSL 2), abra uma vez e espere "Engine running"; ou use a instalação nativa |
| Docker: `ERRO: o docker compose falhou` | Leia as mensagens acima. "port is already allocated": troque as portas no `.env`. Sem internet na primeira subida, as imagens não baixam |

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
- **Padrão de outra instalação** (outra bancada, outro IP): antes da **primeira** subida, defina as variáveis
  `CLP_DRIVER`, `CLP_IP`, `CLP_RACK`, `CLP_SLOT`, `CLP_DB_MES` e `CLP_DB_PROCESSO` (ver `.env.example`): na
  instalação nativa, num `.env` na pasta do pacote ou na configuração (seção 2.4); no Docker, no `.env`.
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

- Só a **Loja** e o **MES** escutam na rede (8080 e 8081). O **gateway** e o **banco** escutam só em `127.0.0.1`
  (instalação nativa) ou só na rede interna do Compose (Docker).
- A Loja fala com o MES por HTTP (`MES_URL`: `http://127.0.0.1:8081` nos serviços, `http://mes:8081` no Docker);
  nunca com o gateway nem com a base do MES.
- O `gateway` é o único que fala com o CLP (ISO-on-TCP, porta 102). Na instalação nativa ele usa a rede do próprio
  PC. Se não conectar (veja a caixa "Gateway" na Configuração do MES):
  1. Confira se o PC alcança a CPU: `ping <ip-da-cpu>` (o PC precisa de um IP na rede da bancada, 10.0.100.x).
  2. No Docker: a rede padrão (`bridge`) do Docker Desktop já alcança a LAN do PC. No Linux, use a rede do host: no
     `docker-compose.yml`, acrescente `network_mode: host` ao serviço `gateway`, troque o `GATEWAY_URL` do `mes`
     para `http://host.docker.internal:4000` e acrescente `extra_hosts: ["host.docker.internal:host-gateway"]` ao
     `mes`.

## 6. Backup

**Instalação nativa:** `backup.bat` (pede administrador) exporta as duas bases para
`C:\ProgramData\AUPRO4000\backup\<data-hora>\loja.sql` e `mes.sql` (`-Pasta <pasta>` escolhe outra). Copie essa pasta
para fora do PC (pendrive, rede). Para restaurar, **substituindo** as bases atuais:

```
instalar.bat -Restaurar "C:\ProgramData\AUPRO4000\backup\<data-hora>"
```

O instalador importa as duas antes de subir a Loja e o MES. Os mesmos arquivos servem para levar os dados de um PC
para outro.

**Docker:** os dados ficam no volume `loja-mes-aupro4000_dados-banco` (o projeto Compose agora se chama `aupro4000`, mas o
volume manteve o nome antigo, para não perder os dados). Copie as duas bases:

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
Um backup do Docker (MySQL 8.4) importa no MariaDB da instalação nativa (`instalar.bat -Restaurar`), e o contrário
também.

No Docker, as bases e os usuários são criados na primeira subida por
[docker/banco/01-bases.sql](../docker/banco/01-bases.sql) (só quando o volume está vazio), com senhas fixas ali e no
`docker-compose.yml`. Troque-as nos dois lugares se o PC estiver numa rede compartilhada; com o volume já criado,
troque também no MySQL (`ALTER USER`) ou recrie o volume (`docker compose down -v`, que **apaga os dados**). Na
instalação nativa, as senhas já são geradas por instalação (seção 2.4).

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
