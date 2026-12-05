# Instalação do supervisório BlueplantX da AUPRO4000

Para quem prepara o laboratório: como instalar o **supervisório BlueplantX** (nível 2, a supervisão da bancada) no
**PC da bancada**, deixá-lo subir sozinho com o Windows e abrir a Loja e o MES pelo navegador. O caminho principal é
o de **dois PCs**: a Loja e o MES num PC servidor (serviços do Windows, ver o [Guia de instalação](instalacao.md)) e o supervisório
num PC ao lado da bancada. O caso "tudo no mesmo PC" também funciona e está no fim.

O supervisório vem no mesmo pacote de instalação da Loja e do MES (`AUPRO4000-instalador-<versão>.zip`, gerado
pelo `scripts\montar-pacote.ps1`) e também está neste repositório: a solução em
`supervisorio\AUPRO4000_Supervisorio.dbsln` e os scripts `instalar-supervisorio.bat`, `abrir-supervisorio.bat` e
`parar-supervisorio.bat` (na raiz, com a pasta `scripts`). O **instalador único** instala o supervisório com
`instalar.bat -Supervisorio` (a mesma coisa que o `instalar-supervisorio.bat`, com as mesmas opções).

## Sumário

- [Visão geral](#visão-geral)
- [O que precisa](#o-que-precisa)
- [Instalar no PC da bancada](#instalar-no-pc-da-bancada)
- [Partida automática](#partida-automática)
- [Portas e firewall](#portas-e-firewall)
- [Loja e MES pelo navegador](#loja-e-mes-pelo-navegador)
- [Um só supervisório por CLP](#um-só-supervisório-por-clp)
- [Tudo no mesmo PC](#tudo-no-mesmo-pc)
- [Atualizar a solução](#atualizar-a-solução)
- [Problemas comuns](#problemas-comuns)
- [Fontes](#fontes)
- [Pendências](#pendências)

## Visão geral

### Os dois PCs

```
 PC servidor (serviços do Windows)            PC da bancada (BlueplantX)
 Loja :8080   MES :8081 ── gateway ──┐        Runtime do supervisório :3101 ── telas (TRichClient)
        ▲                            │                      │
        └──── navegador do PC da     │ S7 PUT/GET           │ S7 (conexão própria, DB30 DB_BluePlant)
              bancada (opcional)     ▼ porta 102            ▼ porta 102
                                   CLP S7-1200  10.0.100.20  (rede 10.0.100.x/24)
```

- O supervisório **não depende** da Loja nem do MES: ele fala direto com o CLP, na sua própria conexão S7, no DB30
  `DB_BluePlant`. Nunca escreve no DB `MES` nem no `MB_Simulador`.
- O PC da bancada **não roda** a Loja, nem o MES. Precisa só do BlueplantX e da rede até o CLP. A Loja e
  o MES ele abre pelo navegador, pelo endereço do PC servidor.
- "O MES vê a OP; o supervisório vê o processo": sinóptico, malhas PID, acionamentos, energia, tendências e
  alarmes ficam no supervisório; a tela Bancada do MES mostra só o progresso da OP.

## O que precisa

| Item | O quê |
|---|---|
| Windows | 10 ou 11, 64 bits, com usuário que possa confirmar a janela de administrador (UAC) |
| BlueplantX | **10.1.5** (Altus), instalado em `C:\Program Files\Altus\BlueplantX` (a solução é .NET 10) |
| Licença de Runtime | Sem licença o BlueplantX roda em **avaliação** e **para o Runtime a cada ~4 horas**. Ative antes da aula |
| Rede | Placa na rede da bancada, **10.0.100.x**, máscara 255.255.255.0, com IP fixo livre (ex.: 10.0.100.110) |
| CLP | S7-1200 em 10.0.100.20, com **PUT/GET** ligado e o DB30 `DB_BluePlant` não otimizado (já está assim) |
| Monitor | **Full HD (1920 × 1080)** com escala do Windows em **100 %** (as telas foram desenhadas nesse tamanho) |
| Fonte | Nenhuma a instalar: sem a Altone, o supervisório usa Segoe UI (ver abaixo) |

IPs já usados na rede da bancada: 10.0.100.20 (CLP), 10.0.100.22 (medidor de energia PM5340), 10.0.100.23 (mestre
IO-Link AL1306) e o do PC servidor da Loja/MES (hoje 10.0.100.101). Não repita nenhum deles.

Observação:

A fonte **Altone** da identidade Exxer **não** vai no pacote: o arquivo dela não traz licença, os metadados dizem
"All rights reserved" e a permissão de embutir (`fsType` 4) é só para ver e imprimir, não para instalar em outros
PCs (ver `docs/tools/manuais/README.md`, "Licença das fontes"). Sem ela o supervisório cai para a **Segoe UI**, que
já vem no Windows (testado). Se a Exxer tiver a licença da Altone para instalação, basta instalá-la no PC à mão.

## Instalar no PC da bancada

1. Instale o BlueplantX 10.1.5 e ative a licença de Runtime.
2. Copie para o PC o pacote de instalação extraído (ou a pasta deste repositório, ou só `instalar-supervisorio.bat`,
   `abrir-supervisorio.bat`, `parar-supervisorio.bat`, a pasta `scripts` e a pasta `supervisorio`, mantendo a mesma
   organização).
3. Ligue o PC na rede da bancada (10.0.100.x).
4. Dê dois cliques em **`instalar-supervisorio.bat`** (ou rode `instalar.bat -Supervisorio`; **não** rode o
   `instalar.bat` sem opção neste PC: ele instalaria a Loja e o MES). Para já ver e testar os endereços da Loja e do
   MES, rode num prompt, na pasta: `instalar-supervisorio.bat -ServidorLojaMes 10.0.100.101` (o IP do PC servidor).
5. Confirme a janela de administrador do Windows (serviço e firewall).
6. No fim, as telas abrem sozinhas a cada vez que o usuário entrar no Windows. Para abrir agora:
   `abrir-supervisorio.bat`.

### O que o instalador faz

| Passo | O quê |
|---|---|
| 1. BlueplantX | Confere a instalação (`bp-10`), a versão 10.1.x e os programas usados; lembra da licença |
| 2. Solução | Copia `AUPRO4000_Supervisorio.dbsln` para `C:\Users\Public\Documents\Blueplant\Solutions`. Se já houver uma **igual**, mantém; se houver uma **diferente**, pergunta e guarda a antiga como `AUPRO4000_Supervisorio.dbsln.antes-<data-hora>`. Com o supervisório rodando, não copia: pede para parar antes |
| 3. Partida automática | Atalho **AUPRO4000 Supervisório** na pasta Inicializar do usuário (abre as telas) |
| 4. Serviço e firewall | Com administrador: serviço do Windows `TStartup-AUPRO4000_Supervisorio` (instalado, automático, iniciado; espera a porta 3101 abrir) e regra de firewall `AUPRO4000-Supervisorio` |
| 5. Rede | Testa o CLP em 10.0.100.20, porta 102. Se não responder, diz se o PC tem IP na rede 10.0.100.x e qual usar |
| 6. Endereços | Como abrir as telas (cliente e navegador) e, com `-ServidorLojaMes`, os endereços da Loja e do MES, testando se respondem |

Os dados de execução (histórico de tags `.dbHistorian`, de alarmes `.dbAlarm`, usuários `.dbRuntimeUsers` e
retentivos `.dbRetentive`) **não** vão no pacote: o Runtime cria cada um na primeira partida, ao lado da solução.

### Opções

| Opção | O quê |
|---|---|
| `-ServidorLojaMes <ip>` | IP do PC da Loja/MES: mostra `http://<ip>:8080` e `:8081` e testa os dois |
| `-SemServico` | Sem serviço do Windows: um atalho na Inicialização roda o `TStartup.exe` (servidor e telas) quando o usuário entra. Se havia serviço, ele é removido |
| `-SemFirewall` | Não mexe no firewall (só o cliente local vai usar o supervisório) |
| `-Substituir` | Substitui a solução diferente sem perguntar (a antiga é guardada com data e hora) |
| `-WhatIf` | Só mostra o que seria feito: não copia, não cria atalho, não instala serviço nem regra |

Exemplos (num prompt, na pasta do pacote):

```
instalar-supervisorio.bat -WhatIf -ServidorLojaMes 10.0.100.101
instalar-supervisorio.bat -ServidorLojaMes 10.0.100.101
instalar-supervisorio.bat -SemServico
```

Refazer a instalação é seguro: a solução igual fica, o serviço é reinstalado e a regra do firewall é atualizada, sem
duplicar.

## Partida automática

### Com serviço (padrão)

- O **Runtime** (servidor: comunicação com o CLP, alarmes, histórico, scripts) roda como serviço do Windows
  `TStartup-AUPRO4000_Supervisorio`, no perfil **Production** (porta 3101). Ele sobe com o PC, antes de alguém
  entrar, e continua no ar se o usuário sair. O serviço é instalado pelo `TManageServices.exe` do BlueplantX.
- As **telas** (cliente `TRichClient`) abrem pelo atalho **AUPRO4000 Supervisório** da pasta Inicializar
  (`shell:startup`). O atalho espera o Runtime responder na porta 3101 (até 3 minutos) e abre o cliente em tela
  cheia. Ele chama `C:\Users\Public\Documents\Blueplant\AUPRO4000\abrir-supervisorio.ps1`, que o instalador copia
  para lá (a pasta do pacote pode ser apagada depois).
- Fechar as telas não para o supervisório: o Runtime continua comunicando com o CLP. Para abrir de novo:
  `abrir-supervisorio.bat`, ou o atalho.

O instalador faz isto; à mão, num PowerShell aberto como administrador (os registros de erro ficam em
`C:\Users\Public\Documents\Blueplant\TraceLogs`):

```
cd "C:\Program Files\Altus\BlueplantX"
.\TManageServices.exe /installtstartup /solution:"C:\Users\Public\Documents\Blueplant\Solutions\AUPRO4000_Supervisorio.dbsln" /silent
Start-Service TStartup-AUPRO4000_Supervisorio
# para remover:
.\TManageServices.exe /uninstalltstartup /solution:"AUPRO4000_Supervisorio" /silent
```

### Sem serviço (`-SemServico`)

O atalho da Inicialização roda `TStartup.exe /solution:"...\AUPRO4000_Supervisorio.dbsln" /profile:Production`,
que sobe o Runtime **e** as telas quando o usuário entra no Windows. É o mesmo que abrir pelo BlueplantX. Mais
simples, mas o supervisório só existe enquanto o usuário estiver logado.

### Parar

`parar-supervisorio.bat` para o serviço (pede administrador) e fecha o Runtime e as telas abertos pelo usuário (o
Designer fica aberto). O atalho continua: o supervisório volta no próximo login. Para tirar a partida automática:
`parar-supervisorio.bat -Remover` (remove o serviço, o atalho e o script de abertura; a solução fica). Com
`-RemoverFirewall`, remove também a regra do firewall. `-WhatIf` só mostra o que faria.

## Portas e firewall

| Porta | Para quê | Regra criada |
|---|---|---|
| **TCP 3101** (entrada) | Runtime do perfil Production: cliente Rich de outro PC, cliente **HTML5** no navegador (`http://<ip>:3101/html5/`) e o MCP do Runtime | `AUPRO4000-Supervisorio`, perfis **Domínio**, **Privado** e **Público** |
| TCP 102 (saída) | S7 até o CLP | nenhuma (saída é liberada pelo Windows) |
| TCP 8080 e 8081 | Loja e MES, **no PC servidor** | criadas pelo `instalar.bat` da Loja/MES, lá |

- No BlueplantX 10.1.5, o cliente HTML5 é servido pelo próprio Runtime na **mesma porta** do perfil (3101); não
  precisa de IIS nem do TWebServices. A porta HTTPS (3111) não é usada (está desligada na solução), e a 10108
  (TWebServices, Solution Center remoto) também não.
- Se nenhum outro PC vai abrir o supervisório, a regra não faz falta (`-SemFirewall`); ela não atrapalha o uso local.
- A regra vale também no perfil **Público**: a rede Wi-Fi da bancada fica classificada como Pública no Windows, e
  não é preciso mudar o perfil da rede. As regras da Loja e do MES, no PC servidor, seguem o mesmo critério.
  Rodar o instalador de novo atualiza uma regra antiga (só Privado e Domínio) para os três perfis.

## Loja e MES pelo navegador

A Loja e o MES ficam no PC servidor. No PC da bancada, abra no navegador:

| Sistema | Endereço |
|---|---|
| Loja | `http://<ip-do-servidor>:8080` |
| MES | `http://<ip-do-servidor>:8081` |

Use o IP do servidor na **rede que os dois PCs têm em comum**. Na sala da bancada é a 10.0.100.x (o PC servidor
está hoje em **10.0.100.101**; ele tem também 192.168.0.100 na rede da escola). Ex.: `http://10.0.100.101:8080` e
`http://10.0.100.101:8081`. O `instalar-supervisorio.bat -ServidorLojaMes 10.0.100.101` mostra e testa os dois
(`/api/saude`). Vale criar favoritos no navegador.

## Um só supervisório por CLP

Regra:

Deixe **um só supervisório ligado ao CLP** da bancada. Dois Runtimes da mesma solução escrevem os dois a vida do
BluePlant (`VidaBP`), mandam pulsos de comando e reconhecem alarmes no mesmo DB30: o CLP não distingue quem mandou, e
um esconde a queda do outro. Para ver o supervisório em outro PC, **não** instale outro: abra o cliente HTML5
(`http://<ip-do-PC-da-bancada>:3101/html5/`) ou um cliente Rich apontado para o PC da bancada.

Hoje o supervisório também está instalado no **PC servidor** (onde foi desenvolvido). Depois que o do PC da bancada
estiver no ar e com as tags boas, **pare o do PC servidor**:

1. No PC servidor, feche o supervisório: `parar-supervisorio.bat` (na pasta deste repositório). Ele para o serviço,
   se houver, e fecha o Runtime e as telas abertos pelo BlueplantX ou pelo `TStartup.exe`; o Designer fica aberto.
2. Se o Designer estiver rodando a solução (botão Run), pare por ele (Runtime → Startup → Stop).
3. Para não voltar no próximo login: `parar-supervisorio.bat -Remover`.
4. Confira: nada escutando na porta 3101 do PC servidor (o `parar-supervisorio.bat` confere no fim).

O Designer pode continuar no PC servidor para editar a solução; editar não liga ao CLP. Só o **Run** liga.

## Tudo no mesmo PC

Se o PC da bancada for o mesmo da Loja/MES: rode o `instalar.bat` (Loja/MES, serviços do Windows) e o
`instalar.bat -Supervisorio` (ou `instalar-supervisorio.bat`) no mesmo PC. Não há conflito de portas (8080, 8081 e 3101). A Loja e o MES abrem em
`http://localhost:8080` e `http://localhost:8081` (`abrir.bat`); o supervisório, pelo atalho ou pelo
`abrir-supervisorio.bat`. Continua valendo: um só supervisório por CLP.

## Atualizar a solução

1. No PC de desenvolvimento, altere a solução no Designer e confira no Runtime.
2. Copie o `.dbsln` atualizado (de `C:\Users\Public\Documents\Blueplant\Solutions`) para `supervisorio\` do
   repositório. Copie com o Runtime parado ou sem gravação em andamento no Designer, e confira que a cópia abre.
3. No PC da bancada: `parar-supervisorio.bat` e depois `instalar-supervisorio.bat`. Ele vê que a solução mudou,
   pergunta, guarda a antiga com data e hora e reinstala o serviço com a nova.

Para voltar à anterior: pare, renomeie o `.antes-<data-hora>` para `AUPRO4000_Supervisorio.dbsln` e inicie de novo
(serviço: `services.msc`, ou rode o instalador com `-Substituir` depois de colocar a antiga em `supervisorio\`).

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| O supervisório para depois de umas 4 horas | Licença em **avaliação** | Ative a licença de Runtime no BlueplantX; até lá, reinicie o serviço (`services.msc`, `TStartup-AUPRO4000_Supervisorio`, Reiniciar) ou o PC |
| Tags com qualidade ruim (Bad, "?" ou valores parados) e "Comunicação com o CLP" em falha | Sem rede até o CLP, ou PUT/GET desligado na CPU, ou DB30 otimizado | `ping 10.0.100.20`; IP do PC na 10.0.100.x; no TIA, PUT/GET ligado e DB30 `DB_BluePlant` não otimizado. O instalador testa a porta 102 |
| Comandos não fazem nada e aparece "Comando recusado: IHM em Somente local" | A IHM da bancada está em **Somente local** | Tire o Somente local na IHM; o CLP ignora os comandos do supervisório enquanto ele estiver ligado (de propósito) |
| Alarme aparece mas não toca | Por projeto: os grupos `Falhas` e `Avisos` não têm som | Normal. As falhas pedem reconhecimento na tela Alarmes |
| As telas não abrem no login | O Runtime não subiu em 3 minutos (serviço parado, licença) | Veja a mensagem; confira o serviço em `services.msc` e rode `abrir-supervisorio.bat` |
| "Supervisório rodando neste PC" ao instalar | Não se troca a solução com o Runtime no ar | `parar-supervisorio.bat` e instale de novo |
| Outro PC não abre `http://<ip>:3101/html5/` | Firewall (sem a regra, ou regra antiga sem o perfil Público) | Rode o instalador de novo, sem `-SemFirewall` |
| Telas cortadas ou com barras | Monitor diferente de Full HD ou escala diferente de 100 % | Configurações do Windows → Tela: 1920 × 1080, escala 100 % |
| A vida do BluePlant no CLP "pisca" ou comandos chegam em dobro | Dois supervisórios ligados ao CLP | Pare um deles (seção "Um só supervisório por CLP") |
| O serviço não instala | Sem administrador, ou BlueplantX incompleto | Rode o instalador de novo e confirme a janela do Windows, ou instale à mão (seção "Partida automática"). Detalhes nos TraceLogs e no Visualizador de Eventos (Sistema) |

## Fontes

| Dado | De onde veio |
|---|---|
| Serviço `TStartup-<Solução>`, `TManageServices.exe` (`/installtstartup`, `/uninstalltstartup`, `/silent`, precisa de administrador) | Documentação do BlueplantX/FrameworX 10.1.5: "TManageServices CLI", "Runtime Startup Reference", "IT Deployment RunBook" |
| Porta 3101 do perfil Production, cliente HTML5 na mesma porta (`/html5/`), TWebServices na 10108 | "Runtime Startup Reference", "Web Server Configuration Reference" |
| Cliente Rich `TRichClient.exe /ip1: /port1:` | "Redundancy Reference" e "Runtime Startup Reference" |
| Configuração da solução: perfil Production na porta 3101, HTTPS desligado, CLP 10.0.100.20 rack 0 slot 1 (S7-1200), bancos SQLite ao lado da solução, grupos de alarme sem som | Exportação da própria solução (Designer MCP, `get_solution_export_files`) em 05/12/2026 |
| Licença da fonte Altone | `docs/tools/manuais/README.md`, "Licença das fontes" (metadados dos `.ttf`) |
| IPs da rede da bancada | Projeto elétrico e lista de IPs da bancada; IP do PC servidor lido no próprio PC em 05/12/2026 |

## Pendências

| Pendência | O que fazer | Com quem |
|---|---|---|
| Serviço testado de verdade | O instalador foi testado em simulação (`-WhatIf`), com a rede até o CLP e a Loja/MES; a instalação real do serviço pede a janela de administrador e ainda não rodou num PC da bancada. Conferir na primeira instalação: serviço rodando, porta 3101 aberta, telas abrindo no login | Responsável do laboratório |
| Telas pelo serviço | Com o Runtime como serviço, conferir que as telas abertas pelo atalho comandam e reconhecem alarmes como antes | Responsável do laboratório |
| Cliente de outro PC | Conferir o HTML5 (`http://<ip>:3101/html5/`) de outro PC; a solução tem o IP do perfil em 127.0.0.1 e não foi testado se o Runtime atende pela rede | Responsável do laboratório |
| Licença do BlueplantX | Ativar a licença de Runtime no PC da bancada | Exxer / Altus |
| Licença da Altone | Se houver licença de instalação, instalar a fonte à mão no PC da bancada | Quem cuida da identidade visual da Exxer |
