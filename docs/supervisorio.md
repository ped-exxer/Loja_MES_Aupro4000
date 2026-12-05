# Instalação do supervisório BlueplantX da AUPRO4000

Para quem prepara o laboratório: como instalar o **supervisório BlueplantX** (nível 2, a supervisão da bancada), como
ele sobe com o Windows e como reabri-lo. O caminho principal é **tudo no PC do equipamento**: a Loja, o MES, o banco
e o supervisório no mesmo PC, instalados de uma vez pelo `instalar.bat` (ver o [Guia de instalação](instalacao.md)).
O supervisório num PC separado também funciona e está no fim.

O supervisório vem no mesmo pacote de instalação da Loja e do MES (`AUPRO4000-instalador-<versão>.zip`, gerado
pelo `scripts\montar-pacote.ps1`) e também está neste repositório: a solução em
`supervisorio\AUPRO4000_Supervisorio.dbsln` e os scripts `abrir-supervisorio.bat` e `parar-supervisorio.bat` (na
raiz, com a pasta `scripts`).

## Sumário

- [Visão geral](#visão-geral)
- [O que precisa](#o-que-precisa)
- [Instalar no PC do equipamento](#instalar-no-pc-do-equipamento)
- [Partida automática e licença](#partida-automática-e-licença)
- [Portas e firewall](#portas-e-firewall)
- [Um só supervisório por CLP](#um-só-supervisório-por-clp)
- [Supervisório num PC separado](#supervisório-num-pc-separado)
- [Atualizar a solução](#atualizar-a-solução)
- [Problemas comuns](#problemas-comuns)
- [Fontes](#fontes)
- [Pendências](#pendências)

## Visão geral

### Tudo no PC do equipamento

```
 PC do equipamento (o PC da bancada)
 Loja :8080   MES :8081 ── gateway ──┐     Runtime do supervisório :3101 ── telas (TRichClient)
                                     │                   │
                                     │ S7 PUT/GET        │ S7 (conexão própria, DB30 DB_BluePlant)
                                     ▼ porta 102         ▼ porta 102
                                   CLP S7-1200  10.0.100.20  (rede 10.0.100.x/24)
```

- O supervisório **não depende** da Loja nem do MES: ele fala direto com o CLP, na sua própria conexão S7, no DB30
  `DB_BluePlant`. Nunca escreve no DB `MES` nem no `MB_Simulador`.
- Não há conflito de portas: Loja 8080, MES 8081, supervisório 3101.
- Na área de trabalho ficam três atalhos: **AUPRO4000 Loja**, **AUPRO4000 MES** e **AUPRO4000 Supervisório**.
- "O MES vê a OP; o supervisório vê o processo": sinóptico, malhas PID, acionamentos, energia, tendências e
  alarmes ficam no supervisório; a tela Bancada do MES mostra só o progresso da OP.

## O que precisa

| Item | O quê |
|---|---|
| Windows | 10 ou 11, 64 bits, com usuário que possa confirmar a janela de administrador (UAC) |
| BlueplantX | **10.1.5** (Altus), instalado em `C:\Program Files\Altus\BlueplantX` (a solução é .NET 10), **antes** do `instalar.bat` |
| .NET 10 (x64) | **Vem no pacote** (v1.0.3 ou mais novo): Windows Desktop Runtime e ASP.NET Core Runtime 10.0.x em `runtime\dotnet-instaladores`. O `instalar.bat` instala o que faltar, sem internet (passo 8.1) |
| Licença de Runtime | Opcional. Sem licença o BlueplantX roda em **avaliação**: o Runtime **para a cada ~4 horas** e não roda como serviço do Windows (seção "Partida automática e licença") |
| Rede | Placa na rede da bancada, **10.0.100.x**, máscara 255.255.255.0, com IP fixo livre |
| CLP | S7-1200 em 10.0.100.20, com **PUT/GET** ligado e o DB30 `DB_BluePlant` não otimizado (já está assim) |
| Monitor | **Full HD (1920 × 1080)** com escala do Windows em **100 %** (as telas foram desenhadas nesse tamanho) |
| Fonte | Nenhuma a instalar: sem a Altone, o supervisório usa Segoe UI (ver abaixo) |

IPs já usados na rede da bancada: 10.0.100.20 (CLP), 10.0.100.22 (medidor de energia PM5340) e 10.0.100.23 (mestre
IO-Link AL1306). Não repita nenhum deles.

Observação:

A fonte **Altone** da identidade Exxer **não** vai no pacote: o arquivo dela não traz licença, os metadados dizem
"All rights reserved" e a permissão de embutir (`fsType` 4) é só para ver e imprimir, não para instalar em outros
PCs (ver `docs/tools/manuais/README.md`, "Licença das fontes"). Sem ela o supervisório cai para a **Segoe UI**, que
já vem no Windows (testado). Se a Exxer tiver a licença da Altone para instalação, basta instalá-la no PC à mão.

## Instalar no PC do equipamento

1. Instale o BlueplantX 10.1.5 (e, se houver, ative a licença de Runtime).
2. Copie o pacote de instalação para o PC e extraia.
3. Ligue o PC na rede da bancada (10.0.100.x).
4. Dê dois cliques em **`instalar.bat`** e confirme a janela de administrador do Windows (uma vez só). Ele instala a
   Loja, o MES, o banco e o supervisório e cria os atalhos.
5. No fim, o supervisório (Runtime e telas) já está aberto. A cada vez que alguém entrar no Windows, ele sobe sozinho.

Sem o BlueplantX instalado, o `instalar.bat` instala o resto, avisa ("o BlueplantX 10.1 não está instalado") e
termina com o código 3. Depois de instalar o BlueplantX, **rode o `instalar.bat` de novo**: ele completa o
supervisório e os atalhos, sem mexer no que já está instalado.

### O que o instalador faz (passo 8)

| Passo | O quê |
|---|---|
| 8.1 BlueplantX e .NET 10 | Confere a instalação (`bp-10`), a versão 10.1.x e os programas usados; lembra da licença. Confere o .NET 10 x64 (`Microsoft.NETCore.App`, `Microsoft.AspNetCore.App` e `Microsoft.WindowsDesktop.App` 10.x, pelo `dotnet --list-runtimes` de `C:\Program Files\dotnet`): se faltar algum, instala em silêncio os instaladores do pacote (`/install /quiet /norestart`; logs `dotnet-*.log` em `C:\ProgramData\AUPRO4000\logs`), confere de novo e segue; se ainda faltar, para com erro. No `-SoSupervisorio`, pede a janela de administrador só se precisar instalar |
| 8.2 Solução | Copia `AUPRO4000_Supervisorio.dbsln` para `C:\Users\Public\Documents\Blueplant\Solutions`. Se já houver uma **igual**, mantém; se houver uma **diferente**, pergunta (antes da janela de administrador) e guarda a antiga como `AUPRO4000_Supervisorio.dbsln.antes-<data-hora>`. Com o supervisório rodando, não copia: pede para parar antes. Inclui a pasta nas pastas de busca do Solution Center (`MachineSettings\SearchPaths.txt`), para a solução aparecer no BlueplantX |
| 8.3 Partida automática | Atalho **AUPRO4000 Supervisório** na Inicialização **de todos os usuários** (`shell:common startup`) e o script de abertura em `C:\Users\Public\Documents\Blueplant\AUPRO4000` (com `solucao.txt`, o caminho completo da solução) |
| 8.4 Firewall e serviço | Com administrador: regra de firewall `AUPRO4000-Supervisorio`; remove um serviço `TStartup-AUPRO4000_Supervisorio` de instalação anterior (ou o instala, com `-ComServico`); sobe o supervisório na sessão do usuário e espera a porta 3101 abrir (até 180 s; se não abrir, mostra onde ver o log) |
| 8.5 Rede | Testa o CLP em 10.0.100.20, porta 102. Se não responder, diz se o PC tem IP na rede 10.0.100.x |
| 8.6 Como abrir | Atalho, `abrir-supervisorio.bat` e o endereço do cliente HTML5 |

Depois vem o passo 9: os atalhos **AUPRO4000 Loja**, **AUPRO4000 MES** e **AUPRO4000 Supervisório** na Área de
Trabalho Pública (`C:\Users\Public\Desktop`, para todos os usuários), com os ícones da Exxer (letras L, M e S sobre o
roxo) em `C:\Program Files\AUPRO4000\icones`.

Os dados de execução (histórico de tags `.dbHistorian`, de alarmes `.dbAlarm`, usuários `.dbRuntimeUsers` e
retentivos `.dbRetentive`) **não** vão no pacote: o Runtime cria cada um na primeira partida, ao lado da solução.

### Opções do `instalar.bat` para o supervisório

| Opção | O quê |
|---|---|
| `-ComServico` | Runtime como serviço do Windows (sobe antes de alguém entrar). **Só com a licença de Runtime ativada**; se a porta 3101 não abrir em 90 s, o serviço sai e volta o modo padrão |
| `-SemSupervisorio` | Não instala o supervisório (só Loja, MES e banco) |
| `-SemFirewall` | Não mexe no firewall (só o cliente local vai usar o supervisório) |
| `-Substituir` | Substitui a solução diferente sem perguntar (a antiga é guardada com data e hora) |
| `-SemAtalhos` | Não cria os atalhos na área de trabalho |
| `-WhatIf` | Só mostra o que seria feito: não copia, não cria atalho, não instala serviço nem regra |

Refazer a instalação é seguro: a solução igual fica, os atalhos e a regra do firewall são refeitos, sem duplicar.

## Partida automática e licença

### Padrão: sem serviço, na sessão do usuário

- Ao entrar no Windows, o atalho **AUPRO4000 Supervisório** da Inicialização roda o
  `C:\Users\Public\Documents\Blueplant\AUPRO4000\abrir-supervisorio.ps1`: se o Runtime não estiver no ar, sobe o
  `TStartup.exe /solution:"<caminho completo>\AUPRO4000_Supervisorio.dbsln" /profile:0` (0 = Production, porta 3101)
  e depois abre as telas (cliente `TRichClient`). Antes, põe a pasta do .NET (`C:\Program Files\dotnet`) no PATH:
  o TStartup chama o `dotnet` (.NET 10) pelo PATH e, sem ele, fica parado sem abrir a porta. Só uma cópia do script
  roda por vez. O que ele fez (e, se falhar, os logs do BlueplantX) fica em
  `C:\Users\Public\Documents\Blueplant\AUPRO4000\abrir-supervisorio.log`.
- O supervisório existe enquanto o usuário estiver logado. Fechar as telas não para o Runtime.
- É o padrão porque, **sem licença de Runtime**, o BlueplantX não sobe como serviço do Windows: o serviço inicia,
  mas a porta 3101 nunca abre (o Runtime em avaliação precisa da sessão do usuário).

Regra:

Sem licença de Runtime, o BlueplantX roda em **modo de avaliação**: o Runtime **para depois de ~4 horas** de cada
partida. Para voltar, dê dois cliques no atalho **AUPRO4000 Supervisório** da área de trabalho: ele sobe o Runtime de
novo e abre as telas. Não há reinício automático: quem reabre é o operador. Para a aula inteira sem paradas, ative a
licença de Runtime.

### Com licença: `-ComServico`

Com a licença de Runtime ativada, `instalar.bat -ComServico` instala o Runtime como serviço do Windows
`TStartup-AUPRO4000_Supervisorio` (pelo `TManageServices.exe` do BlueplantX, perfil Production): ele sobe com o PC,
antes de alguém entrar, e continua no ar se o usuário sair. O atalho da Inicialização só abre as telas. Se o serviço
não abrir a porta 3101 em 90 s (sem licença, por exemplo), o instalador o remove e volta ao modo padrão.

À mão, num PowerShell aberto como administrador (os registros de erro ficam em
`C:\Users\Public\Documents\Blueplant\TraceLogs`):

```
cd "C:\Program Files\Altus\BlueplantX"
.\TManageServices.exe /installtstartup /solution:"C:\Users\Public\Documents\Blueplant\Solutions\AUPRO4000_Supervisorio.dbsln" /profile:0 /silent
Start-Service TStartup-AUPRO4000_Supervisorio
# para remover:
.\TManageServices.exe /uninstalltstartup /solution:"AUPRO4000_Supervisorio" /silent
```

### Abrir e parar

- **Abrir** (ou reabrir depois das ~4 h da avaliação): atalho **AUPRO4000 Supervisório** da área de trabalho, ou
  `abrir-supervisorio.bat`. Se as telas já estiverem abertas, o atalho as traz para a frente.
- **Parar:** `parar-supervisorio.bat` para o serviço, se houver, e fecha o Runtime e as telas (o Designer fica
  aberto). O atalho da Inicialização continua: o supervisório volta no próximo login.
- **Tirar a partida automática:** `parar-supervisorio.bat -Remover` (remove o serviço, os atalhos da Inicialização e
  da área de trabalho e o script de abertura; a solução fica). Com `-RemoverFirewall`, remove também a regra do
  firewall. `-WhatIf` só mostra o que faria.

## Portas e firewall

| Porta | Para quê | Regra criada |
|---|---|---|
| **TCP 3101** (entrada) | Runtime do perfil Production: cliente Rich de outro PC, cliente **HTML5** no navegador (`http://<ip>:3101/html5/`) e o MCP do Runtime | `AUPRO4000-Supervisorio`, perfis **Domínio**, **Privado** e **Público** |
| TCP 102 (saída) | S7 até o CLP | nenhuma (saída é liberada pelo Windows) |
| TCP 8080 e 8081 | Loja e MES | `AUPRO4000-Loja` e `AUPRO4000-MES`, criadas pelo mesmo `instalar.bat` |

- No BlueplantX 10.1.5, o cliente HTML5 é servido pelo próprio Runtime na **mesma porta** do perfil (3101); não
  precisa de IIS nem do TWebServices. A porta HTTPS (3111) não é usada (está desligada na solução), e a 10108
  (TWebServices, Solution Center remoto) também não.
- Se nenhum outro PC vai abrir o supervisório, a regra não faz falta (`-SemFirewall`); ela não atrapalha o uso local.
- A regra vale também no perfil **Público**: a rede Wi-Fi da bancada fica classificada como Pública no Windows, e
  não é preciso mudar o perfil da rede. Rodar o instalador de novo atualiza uma regra antiga para os três perfis.

## Um só supervisório por CLP

Regra:

Deixe **um só supervisório ligado ao CLP** da bancada. Dois Runtimes da mesma solução escrevem os dois a vida do
BluePlant (`VidaBP`), mandam pulsos de comando e reconhecem alarmes no mesmo DB30: o CLP não distingue quem mandou, e
um esconde a queda do outro. Para ver o supervisório em outro PC, **não** instale outro: abra o cliente HTML5
(`http://<ip-do-PC-do-equipamento>:3101/html5/`) ou um cliente Rich apontado para o PC do equipamento.

### Parar o supervisório de outro PC

Se o supervisório também estiver em outro PC (o de desenvolvimento, por exemplo), pare o de lá depois que o do PC do
equipamento estiver no ar:

1. No outro PC, `parar-supervisorio.bat`. Ele para o serviço, se houver, e fecha o Runtime e as telas abertos pelo
   BlueplantX ou pelo `TStartup.exe`; o Designer fica aberto.
2. Se o Designer estiver rodando a solução (botão Run), pare por ele (Runtime → Startup → Stop).
3. Para não voltar no próximo login: `parar-supervisorio.bat -Remover`.
4. Confira: nada escutando na porta 3101 do outro PC (o `parar-supervisorio.bat` confere no fim).

O Designer pode continuar no outro PC para editar a solução; editar não liga ao CLP. Só o **Run** liga.

## Supervisório num PC separado

Para quando o supervisório fica num PC e a Loja/MES em outro. No PC do supervisório (com o BlueplantX 10.1.5),
na pasta do pacote extraído:

```
instalar.bat -SoSupervisorio -ServidorLojaMes 10.0.100.101
```

(ou `instalar-supervisorio.bat -ServidorLojaMes 10.0.100.101`, que é o mesmo). Ele faz os passos 1 a 6 acima, com o
atalho na Inicialização **do usuário** e os atalhos na área de trabalho **do usuário**: **AUPRO4000 Supervisório** e,
com `-ServidorLojaMes`, **AUPRO4000 Loja** e **AUPRO4000 MES** apontando para `http://<ip>:8080` e `:8081` (testa os
dois em `/api/saude`). Pede administrador só para o firewall e o serviço. Outras portas: `-PortaLoja`/`-PortaMes`.
**Não** rode o `instalar.bat` sem opção nesse PC: ele instalaria a Loja e o MES também.

Use o IP do PC da Loja/MES na **rede que os dois PCs têm em comum** (na sala da bancada, a 10.0.100.x).

## Atualizar a solução

1. No PC de desenvolvimento, altere a solução no Designer e confira no Runtime.
2. Copie o `.dbsln` atualizado (de `C:\Users\Public\Documents\Blueplant\Solutions`) para `supervisorio\` do
   repositório. Copie com o Runtime parado ou sem gravação em andamento no Designer, e confira que a cópia abre.
3. Monte o pacote novo. No PC do equipamento: `parar-supervisorio.bat` e depois o `instalar.bat` do pacote novo. Ele
   vê que a solução mudou, pergunta, guarda a antiga com data e hora e copia a nova.

Para voltar à anterior: pare, renomeie o `.antes-<data-hora>` para `AUPRO4000_Supervisorio.dbsln` e abra de novo
pelo atalho (ou rode o instalador com `-Substituir` depois de colocar a antiga em `supervisorio\`).

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| O supervisório para depois de umas 4 horas | Licença em **avaliação** | Reabra pelo atalho **AUPRO4000 Supervisório** da área de trabalho. Para não parar, ative a licença de Runtime |
| Com `-ComServico`, "o Runtime não subiu como serviço" | Sem licença de Runtime, o BlueplantX não roda como serviço | Normal sem licença: o instalador volta ao modo padrão (sem serviço). Ative a licença e rode `instalar.bat -ComServico` de novo |
| Tags com qualidade ruim (Bad, "?" ou valores parados) e "Comunicação com o CLP" em falha | Sem rede até o CLP, ou PUT/GET desligado na CPU, ou DB30 otimizado | `ping 10.0.100.20`; IP do PC na 10.0.100.x; no TIA, PUT/GET ligado e DB30 `DB_BluePlant` não otimizado. O instalador testa a porta 102 |
| Comandos não fazem nada e aparece "Comando recusado: IHM em Somente local" | A IHM da bancada está em **Somente local** | Tire o Somente local na IHM; o CLP ignora os comandos do supervisório enquanto ele estiver ligado (de propósito) |
| Alarme aparece mas não toca | Por projeto: os grupos `Falhas` e `Avisos` não têm som | Normal. As falhas pedem reconhecimento na tela Alarmes |
| As telas não abrem no login | O Runtime não subiu em 3 minutos (licença, solução) | Veja a mensagem; dê dois cliques no atalho da área de trabalho; confira os TraceLogs |
| "Supervisório rodando neste PC" ao instalar | Não se troca a solução com o Runtime no ar | `parar-supervisorio.bat` e instale de novo |
| Outro PC não abre `http://<ip>:3101/html5/` | Firewall (sem a regra, ou regra antiga sem o perfil Público) | Rode o instalador de novo, sem `-SemFirewall` |
| Telas cortadas ou com barras | Monitor diferente de Full HD ou escala diferente de 100 % | Configurações do Windows → Tela: 1920 × 1080, escala 100 % |
| A vida do BluePlant no CLP "pisca" ou comandos chegam em dobro | Dois supervisórios ligados ao CLP | Pare um deles (seção "Um só supervisório por CLP") |
| `ATENÇÃO: o BlueplantX 10.1 não está instalado` | BlueplantX ausente | Instale o BlueplantX 10.1.5 e rode o `instalar.bat` de novo |
| Ao abrir o supervisório: "O .NET não está instalado neste PC" ou "Falta o .NET 10" | O PC não tem o .NET 10 x64 (o BlueplantX não o instalou) e a instalação foi feita com um pacote anterior à v1.0.3 | Rode o `instalar.bat` do pacote v1.0.3 ou mais novo (zip extraído): ele instala o .NET 10 sozinho. Depois abra pelo atalho |
| "ERRO: falta o .NET 10 (...) e o instalador (...) não está em ..." | `instalar.bat` rodado fora do pacote (pasta do projeto ou `C:\Program Files\AUPRO4000`) | Rode o `instalar.bat` de dentro do zip extraído |
| "ERRO: o instalador ...-runtime-...exe terminou com código ..." | A instalação do .NET falhou | Veja `dotnet-*.log` em `C:\ProgramData\AUPRO4000\logs`; reinicie o PC e rode o `instalar.bat` de novo |

## Fontes

| Dado | De onde veio |
|---|---|
| Serviço `TStartup-<Solução>`, `TManageServices.exe` (`/installtstartup`, `/uninstalltstartup`, `/silent`, precisa de administrador) | Documentação do BlueplantX/FrameworX 10.1.5: "TManageServices CLI", "Runtime Startup Reference", "IT Deployment RunBook" |
| Porta 3101 do perfil Production, cliente HTML5 na mesma porta (`/html5/`), TWebServices na 10108 | "Runtime Startup Reference", "Web Server Configuration Reference" |
| Cliente Rich `TRichClient.exe /ip1: /port1:` | "Redundancy Reference" e "Runtime Startup Reference" |
| Configuração da solução: perfil Production na porta 3101, HTTPS desligado, CLP 10.0.100.20 rack 0 slot 1 (S7-1200), bancos SQLite ao lado da solução, grupos de alarme sem som | Exportação da própria solução (Designer MCP, `get_solution_export_files`) em 05/12/2026 |
| Sem licença de Runtime (BlueplantX 10.1.5.2120 em avaliação), o serviço `TStartup-AUPRO4000_Supervisorio` inicia mas a porta 3101 não abre; avaliação para o Runtime a cada ~4 h | Teste de campo num PC de teste, em 05/12/2026 |
| .NET 10 que o Runtime do BlueplantX 10.1 usa (`Microsoft.NETCore.App`, `Microsoft.AspNetCore.App` e `Microsoft.WindowsDesktop.App` 10.x, x64) | Runtimes instalados no PC de desenvolvimento onde o supervisório roda; teste de campo no PC do equipamento (v1.0.1: sem `dotnet.exe`, o Runtime não sobe), em 05/12/2026 |
| Instaladores do .NET 10 e SHA-512 | `releases.json` oficial do canal 10.0 (`dotnetcli.blob.core.windows.net/dotnet/release-metadata/10.0/releases.json`) |
| Licença da fonte Altone | `docs/tools/manuais/README.md`, "Licença das fontes" (metadados dos `.ttf`) |
| IPs da rede da bancada | Projeto elétrico e lista de IPs da bancada |

## Pendências

| Pendência | O que fazer | Com quem |
|---|---|---|
| Instalação completa testada de verdade | O `instalar.bat` unificado foi testado em simulação (`-WhatIf`) e os atalhos numa pasta de teste; conferir na primeira instalação no PC do equipamento: supervisório subindo no login, atalhos com os ícones, reabrir pelo atalho depois que a avaliação parar | Responsável do laboratório |
| Telas abertas pelo TStartup | Conferir se o `TStartup /profile:Production` já abre as telas sozinho (o script de abertura espera 30 s antes de abrir outro cliente) | Responsável do laboratório |
| Cliente de outro PC | Conferir o HTML5 (`http://<ip>:3101/html5/`) de outro PC; a solução tem o IP do perfil em 127.0.0.1 e não foi testado se o Runtime atende pela rede | Responsável do laboratório |
| Licença do BlueplantX | Ativar a licença de Runtime no PC do equipamento (sem ela, avaliação: para a cada ~4 h e sem serviço) | Exxer / Altus |
| Licença da Altone | Se houver licença de instalação, instalar a fonte à mão no PC do equipamento | Quem cuida da identidade visual da Exxer |
