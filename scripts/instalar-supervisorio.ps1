# Instalador do supervisório BlueplantX da AUPRO4000. Chamado pelo instalar.bat: na instalação completa do PC do
# equipamento (Loja, MES e supervisório no mesmo PC, com -JuntoComLojaMes, já como administrador) e no
# instalar.bat -SoSupervisorio (PC separado, só o supervisório; também pelo instalar-supervisorio.bat).
# Este PC precisa do BlueplantX 10.1 e da rede até o CLP.
#   1. confere o BlueplantX 10.1 (C:\Program Files\Altus\BlueplantX\bp-10) e lembra da licença de Runtime; confere o
#      .NET 10 x64 que o Runtime precisa (Microsoft.NETCore.App, AspNetCore.App e WindowsDesktop.App 10.x, pelo
#      dotnet --list-runtimes de C:\Program Files\dotnet) e, se faltar algum, instala em silêncio os instaladores do
#      pacote (runtime\dotnet-instaladores: Windows Desktop Runtime e ASP.NET Core Runtime; pede administrador se
#      preciso; logs dotnet-*.log em C:\ProgramData\AUPRO4000\logs)
#   2. copia a solução (supervisorio\AUPRO4000_Supervisorio.dbsln) para a pasta de soluções do BlueplantX;
#      se já houver uma diferente, pergunta e guarda a antiga com data e hora; inclui a pasta nas pastas de busca
#      do Solution Center (MachineSettings\SearchPaths.txt), para a solução aparecer nele
#   3. partida automática (padrão, sem serviço): atalho na Inicialização (de todos os usuários com -JuntoComLojaMes;
#      senão, do usuário) que roda o abrir-supervisorio.ps1: sobe o Runtime (TStartup /profile:0 = Production, porta 3101)
#      na sessão do usuário e abre as telas. Funciona sem licença de Runtime (avaliação: o Runtime para a cada ~4 h;
#      reabre-se pelo atalho da área de trabalho). Um serviço TStartup-AUPRO4000_Supervisorio de instalação anterior
#      é removido. Com -ComServico (só com licença): o Runtime vira serviço do Windows e o atalho só abre as telas;
#      se o serviço não abrir a porta em 90 s, volta para o modo sem serviço.
#      Sozinho (-SoSupervisorio): também os atalhos na área de trabalho do usuário (Supervisório; Loja e MES com
#      -ServidorLojaMes)
#   4. libera a porta 3101 no Firewall do Windows (clientes de outros PCs e cliente HTML5; perfis Domínio, Privado e Público)
#   5. testa a rede até o CLP (10.0.100.20, porta 102)
#   6. mostra como abrir o supervisório (e, sozinho, os endereços da Loja e do MES)
# Os passos 3 (serviço) e 4 pedem administrador (janela do Windows); o resto roda com o usuário.
#
# Parâmetros:
#   -ServidorLojaMes <ip>          IP do PC da Loja/MES: mostra http://<ip>:8080 e :8081 e testa se respondem
#   -PortaLoja <n>, -PortaMes <n>  portas da Loja e do MES nesse PC (padrão 8080 e 8081)
#   -ComServico                    Runtime como serviço do Windows (sobe antes do login; precisa da licença de Runtime)
#   -SemFirewall                   não mexe no firewall
#   -SemAtalhos                    não cria atalhos na área de trabalho
#   -Substituir                    substitui a solução existente sem perguntar (a antiga é guardada com data e hora)
#   -WhatIf                        só mostra o que seria feito (nada é copiado, criado nem instalado)
#   -SemServico                    aceito (é o padrão)
#   -JuntoComLojaMes, -ManterSolucao, -Passo, -SoAdmin, -Solucao   uso interno (instalar.ps1 e a parte de administrador)
#   -SoDotnet, -Elevado, -Log      uso interno: só instala o .NET 10 que faltar (janela de administrador)
#   -TesteSemDotnet                teste (só com -WhatIf): finge que os três frameworks do .NET 10 faltam
#
# Códigos de saída: 0 instalado; 1 erro (ou BlueplantX não instalado).
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [string]$ServidorLojaMes = '',
  [int]$PortaLoja = 8080,
  [int]$PortaMes = 8081,
  [switch]$ComServico,
  [switch]$SemServico,
  [switch]$SemFirewall,
  [switch]$SemAtalhos,
  [switch]$Substituir,
  [switch]$JuntoComLojaMes,
  [switch]$ManterSolucao,
  [string]$Passo = '',
  [switch]$SoAdmin,
  [string]$Solucao = '',
  [switch]$SoDotnet,
  [switch]$Elevado,
  [string]$Log = '',
  [switch]$TesteSemDotnet
)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false   # a simulação é feita pelo próprio script (evita os "What if" dos cmdlets)
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')
# Padrão: sem serviço (sem licença de Runtime, o BlueplantX não roda como serviço). -SoAdmin recebe -SemServico direto.
if (-not $SoAdmin) { $SemServico = [switch](-not $ComServico) }
if ($Passo) {
  # dentro da instalação completa: "== 8.1. BlueplantX"
  function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $Passo.$texto" -ForegroundColor Cyan }
}

$nomeSolucao = 'AUPRO4000_Supervisorio'
$nomeServico = $SERVICO_SUPERVISORIO
$porta = 3101                       # perfil Production (cliente Rich, cliente HTML5 e MCP do Runtime)
$ipClp = '10.0.100.20'
$portaClp = 102
$pastaBlueplant = $PASTA_BLUEPLANT
$pastaBp = $PASTA_BLUEPLANT_BP
$pastaApoio = $PASTA_APOIO_SUPERVISORIO   # script que abre o cliente (usado pelos atalhos)
$origem = Join-Path $raiz "supervisorio\$nomeSolucao.dbsln"
$destino = $ARQUIVO_SOLUCAO_SUPERVISORIO
if ($Solucao) { $destino = $Solucao }
$tstartup = Join-Path $pastaBp 'net10.0\TStartup.exe'          # a solução é .NET 10
$trichclient = Join-Path $pastaBp 'TRichClient.exe'
$tmanage = Join-Path $pastaBlueplant 'TManageServices.exe'
$nomeAtalho = $ATALHO_SUPERVISORIO
$regraFirewall = 'AUPRO4000-Supervisorio'
$esperaServico = 90                 # segundos esperando o Runtime do serviço abrir a porta
$CODIGO_SEM_SERVICO = 4             # -SoAdmin: o serviço não subiu (sem licença?) e foi removido
$pastaInstaladoresDotnet = Join-Path $raiz 'runtime\dotnet-instaladores'   # do pacote (montar-pacote.ps1)

# -SoDotnet: só o .NET 10 (chamado na janela de administrador pelo passo 1, quando falta e não é administrador)
if ($SoDotnet) {
  if ($Elevado) { Iniciar-Log $Log }
  $codigoDotnet = 0
  try {
    Escrever-Passo '.NET 10 (x64)'
    Garantir-Dotnet10 $pastaInstaladoresDotnet | Out-Null
  } catch { Escrever-Erro $_.Exception.Message; $codigoDotnet = 1 }
  if ($Elevado) { Terminar-Log $Log $codigoDotnet }
  exit $codigoDotnet
}

# Porta TCP aberta em até $ms milissegundos (mais rápido que o Test-NetConnection quando não há resposta).
function Testar-Porta($ip, $p, $ms = 3000) {
  $c = New-Object Net.Sockets.TcpClient
  try {
    $t = $c.BeginConnect($ip, $p, $null, $null)
    if (-not $t.AsyncWaitHandle.WaitOne($ms)) { return $false }
    $c.EndConnect($t); return $true
  } catch { return $false } finally { $c.Close() }
}

function Runtime-Escutando { return [bool](Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue) }

# ---------------------------------------------------------------------------------------------------------------
# Parte de administrador: firewall e serviço. Roda direto (se já for administrador) ou numa janela elevada.
function Liberar-Firewall-Supervisorio {
  $existente = Get-NetFirewallRule -Name $regraFirewall -ErrorAction SilentlyContinue
  if ($simular) {
    if ($existente) { Escrever-Simulacao "a regra '$regraFirewall' seria atualizada (entrada, TCP $porta, Domínio, Privado e Público)" }
    else { Escrever-Simulacao "a regra '$regraFirewall' seria criada (entrada, TCP $porta, Domínio, Privado e Público)" }
    return
  }
  if ($existente) {
    Set-NetFirewallRule -Name $regraFirewall -NewDisplayName 'AUPRO4000 Supervisório (BlueplantX)' -Enabled True `
      -Direction Inbound -Action Allow -Profile Domain, Private, Public
    Get-NetFirewallRule -Name $regraFirewall | Get-NetFirewallPortFilter | Set-NetFirewallPortFilter -Protocol TCP -LocalPort $porta
    Escrever-Ok "regra '$regraFirewall' atualizada (TCP $porta)"
  } else {
    New-NetFirewallRule -Name $regraFirewall -DisplayName 'AUPRO4000 Supervisório (BlueplantX)' `
      -Description 'Runtime do supervisório da AUPRO4000, perfil Production: clientes de outros PCs e cliente HTML5' `
      -Direction Inbound -Action Allow -Protocol TCP -LocalPort $porta -Profile Domain, Private, Public | Out-Null
    Escrever-Ok "regra '$regraFirewall' criada (TCP $porta)"
  }
}

function Rodar-TManage([string[]]$argumentos) {
  $ErrorActionPreference = 'Continue'
  $saida = & $tmanage @argumentos 2>&1 | Out-String
  $codigo = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  if ($saida.Trim()) { Write-Host ($saida.Trim() -replace '(?m)^', '   | ') }
  return $codigo
}

function Remover-Servico {
  $s = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  if (-not $s) { return }
  if ($simular) { Escrever-Simulacao "o serviço '$nomeServico' seria parado e removido"; return }
  if ($s.Status -ne 'Stopped') { Stop-Service -Name $nomeServico -Force -ErrorAction SilentlyContinue }
  $codigo = Rodar-TManage @('/uninstalltstartup', "/solution:$nomeSolucao", '/silent')
  if ($codigo -ne 0 -or (Get-Service -Name $nomeServico -ErrorAction SilentlyContinue)) {
    throw "não foi possível remover o serviço '$nomeServico' (código $codigo)"
  }
  Escrever-Ok "serviço '$nomeServico' removido"
}

function Instalar-Servico {
  if ($simular) {
    Escrever-Simulacao "TManageServices.exe /installtstartup /solution:`"$destino`" /profile:0 /silent  (serviço '$nomeServico', perfil Production)"
    Escrever-Simulacao "o serviço seria iniciado e o instalador esperaria a porta $porta (até $esperaServico s; sem resposta, cairia para o modo sem serviço)"
    return $true
  }
  # Refazer a instalação reinstala o serviço (o caminho da solução pode ter mudado).
  Remover-Servico
  $codigo = Rodar-TManage @('/installtstartup', "/solution:$destino", '/profile:0', '/silent')
  $s = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  if ($codigo -ne 0 -or -not $s) { throw "o TManageServices não instalou o serviço '$nomeServico' (código $codigo)" }
  Set-Service -Name $nomeServico -StartupType Automatic
  if ($s.Status -ne 'Running') { Start-Service -Name $nomeServico }
  Escrever-Ok "serviço '$nomeServico' instalado (automático) e iniciado"
  # Sem licença de Runtime (avaliação), o BlueplantX não sobe como serviço (sessão 0, sem como mostrar o aviso da
  # licença): a porta nunca abre. Espera curta; sem resposta, quem chamou cai para o modo sem serviço.
  Write-Host "   esperando o Runtime abrir a porta $porta (até $esperaServico s)..."
  $limite = (Get-Date).AddSeconds($esperaServico)
  while (-not (Runtime-Escutando)) {
    if ((Get-Date) -gt $limite -or (Get-Service -Name $nomeServico).Status -eq 'Stopped') { return $false }
    Start-Sleep -Seconds 3
  }
  Escrever-Ok "Runtime no ar (porta $porta)"
  return $true
}

if ($SoAdmin) {
  try {
    if (-not $simular -and -not (Testar-Admin)) { throw 'é preciso rodar como administrador.' }
    if (-not $SemFirewall) { Escrever-Passo 'Firewall do Windows'; Liberar-Firewall-Supervisorio }
    Escrever-Passo 'Serviço do Windows'
    if ($SemServico) { Remover-Servico }
    elseif (-not (Instalar-Servico)) {
      Escrever-Aviso "o Runtime não subiu como serviço (a porta $porta não abriu em $esperaServico s). Sem licença de Runtime, o BlueplantX não roda como serviço."
      Write-Host '   O serviço sai e o supervisório passa a subir na sessão do usuário, pelo atalho da Inicialização.'
      Remover-Servico
      if (-not $JuntoComLojaMes) { Start-Sleep -Seconds 5 }
      exit $CODIGO_SEM_SERVICO
    }
    if (-not $simular -and -not $JuntoComLojaMes) { Start-Sleep -Seconds 3 }
    exit 0
  } catch {
    Escrever-Erro $_.Exception.Message
    if (-not $JuntoComLojaMes) { Start-Sleep -Seconds 10 }
    exit 1
  }
}

# ---------------------------------------------------------------------------------------------------------------
if (-not $JuntoComLojaMes) {
  Write-Host 'AUPRO4000: instalação do supervisório BlueplantX' -ForegroundColor White
  if ($simular) { Write-Host '(simulação: nada será copiado, criado nem instalado)' -ForegroundColor DarkCyan }
}

Escrever-Passo '1. BlueplantX e .NET 10'
if (-not (Test-Path -LiteralPath $pastaBp)) {
  Escrever-Erro "o BlueplantX não está instalado (não achei $pastaBp)."
  Write-Host '   Instale o BlueplantX 10.1.5 (Altus) e rode o instalar.bat de novo.'
  exit 1
}
$versao = ''
$arquivoVersao = Join-Path $pastaBlueplant 'current_version.txt'
if (Test-Path -LiteralPath $arquivoVersao) { $versao = (Get-Content -LiteralPath $arquivoVersao -TotalCount 1).Trim() }
if (-not $versao) { try { $versao = (Get-Item (Join-Path $pastaBlueplant 'BlueplantX.exe')).VersionInfo.FileVersion } catch { } }
if ($versao -like '10.1.*') { Escrever-Ok "BlueplantX $versao" }
else { Escrever-Aviso "versão do BlueplantX: '$versao'. A solução foi feita no 10.1.5; outra versão pode pedir atualização da solução." }
foreach ($exe in @($tstartup, $trichclient, $tmanage)) {
  if (-not (Test-Path -LiteralPath $exe)) { Escrever-Erro "não achei $exe (instalação incompleta?)."; exit 1 }
}
# .NET 10 x64 (o TStartup e o TServer rodam nele): instala o que faltar, com os instaladores do pacote
Write-Host '   .NET 10 (x64), que o Runtime do BlueplantX precisa:'
if ($TesteSemDotnet -and -not $simular) { Escrever-Erro '-TesteSemDotnet é só para teste, com -WhatIf.'; exit 1 }
$fingirSemDotnet = if ($TesteSemDotnet) { $DOTNET_FRAMEWORKS } else { @() }
try {
  if ($simular -or (Testar-Admin) -or (Dotnet10-Faltando (Obter-Dotnet10)).Count -eq 0) {
    Garantir-Dotnet10 $pastaInstaladoresDotnet -simular:$simular -fingirAusentes $fingirSemDotnet | Out-Null
  } else {
    # falta e este PowerShell não é administrador: instala numa janela de administrador
    $faltamDotnet = Dotnet10-Faltando (Obter-Dotnet10)
    Escrever-Aviso "falta o .NET 10: $($faltamDotnet -join ', ')."
    if (-not (Test-Path -LiteralPath $pastaInstaladoresDotnet)) {
      throw "os instaladores do .NET não estão em '$pastaInstaladoresDotnet'. Rode o instalar.bat de dentro do pacote (zip extraído)."
    }
    $codigoDotnet = Executar-Elevado $PSCommandPath @('-SoDotnet') 'dotnet'
    if ($codigoDotnet -ne 0) { throw "a instalação do .NET 10 não terminou (código $codigoDotnet; logs em $PASTA_LOGS)." }
  }
} catch {
  Escrever-Erro $_.Exception.Message
  Write-Host '   Sem o .NET 10 (x64) o Runtime do supervisório não sobe. Rode o instalar.bat do pacote de novo (ele instala'
  Write-Host "   o .NET de runtime\dotnet-instaladores) ou instale o .NET 10 Desktop Runtime e o ASP.NET Core Runtime (x64)."
  exit 1
}
Escrever-Aviso 'licença de Runtime: sem licença, o BlueplantX roda em avaliação e para o Runtime a cada ~4 horas.'
Write-Host "   Para reabrir: atalho '$($ATALHO_SUPERVISORIO -replace '\.lnk$','')' na área de trabalho. Com a licença ativada"
Write-Host '   (BlueplantX, Server Information / Licença), o Runtime pode virar serviço do Windows: instalar.bat -ComServico.'

Escrever-Passo '2. Solução'
if (-not (Test-Path -LiteralPath $origem)) { Escrever-Erro "não achei a solução do pacote: $origem"; exit 1 }
$copiar = $true
if (Test-Path -LiteralPath $destino) {
  $hOrigem = (Get-FileHash -LiteralPath $origem -Algorithm SHA256).Hash
  $hDestino = (Get-FileHash -LiteralPath $destino -Algorithm SHA256).Hash
  if ($hOrigem -eq $hDestino) {
    Escrever-Ok "a solução em $destino já é a do pacote (mantida)"
    $copiar = $false
  } else {
    Escrever-Aviso "já existe outra versão da solução em $destino."
    if ($ManterSolucao) {
      Write-Host '   Mantida a solução atual.'; $copiar = $false
    } elseif ($simular) {
      if ($Substituir) { Escrever-Simulacao 'seria substituída (-Substituir; a antiga seria guardada com data e hora)' }
      else { Escrever-Simulacao 'perguntaria se substitui (a antiga seria guardada com data e hora)' }
    } elseif (-not $Substituir) {
      $r = Read-Host '   Substituir pela do pacote? A atual é guardada com data e hora. (S/N)'
      if ($r -notmatch '^[sS]') { Write-Host '   Mantida a solução atual.'; $copiar = $false }
    }
  }
}
if ($copiar) {
  $servicoAtual = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  $servicoRodando = $servicoAtual -and $servicoAtual.Status -eq 'Running'
  if ((Runtime-Escutando) -or $servicoRodando) {
    if ($simular) {
      if ($servicoRodando -and ((Testar-Admin) -or $JuntoComLojaMes)) { Escrever-Simulacao "o serviço '$nomeServico' seria parado antes da cópia (é reinstalado no passo 4)" }
      else { Escrever-Simulacao "o supervisório está rodando (porta $porta): a cópia pediria parar antes (parar-supervisorio.bat)" }
    } elseif ($servicoRodando -and (Testar-Admin)) {
      # como administrador: para o serviço (ele é reinstalado no passo 4, com a solução nova)
      Stop-Service -Name $nomeServico -Force
      (Get-Service -Name $nomeServico).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(60))
      Escrever-Ok "serviço '$nomeServico' parado para trocar a solução"
      Start-Sleep -Seconds 2
    }
    if (-not $simular -and (Runtime-Escutando)) {
      Escrever-Erro "o supervisório está rodando neste PC (porta $porta). Pare antes com o parar-supervisorio.bat e rode de novo."
      exit 1
    }
  }
  if ($simular) {
    if (Test-Path -LiteralPath $destino) { Escrever-Simulacao "a atual seria guardada como $nomeSolucao.dbsln.antes-<data-hora>" }
    Escrever-Simulacao "copiaria $origem -> $destino"
  } else {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destino) | Out-Null
    if (Test-Path -LiteralPath $destino) {
      $backup = "$destino.antes-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')"
      Copy-Item -LiteralPath $destino -Destination $backup
      Escrever-Ok "a anterior foi guardada em $backup"
    }
    Copy-Item -LiteralPath $origem -Destination $destino -Force
    (Get-Item -LiteralPath $destino).IsReadOnly = $false
    Escrever-Ok "solução copiada para $destino"
  }
}
# a pasta da solução nas pastas de busca do Solution Center (MachineSettings\SearchPaths.txt): sem ela, a solução
# não aparece no BlueplantX (o Runtime sobe pelo caminho completo mesmo assim)
$pastaSolucoes = Split-Path -Parent $destino
try {
  $jaEstava = $false
  $arqBusca = Join-Path $PASTA_DOC_BLUEPLANT 'MachineSettings\SearchPaths.txt'
  if (Test-Path -LiteralPath $arqBusca) {
    $jaEstava = [bool](Get-Content -LiteralPath $arqBusca | Where-Object { (($_ -split ',')[0]).TrimEnd('\') -ieq $pastaSolucoes.TrimEnd('\') })
  }
  Registrar-PastaSolucoesBlueplant $pastaSolucoes -simular:$simular | Out-Null
  if (-not $simular) {
    if ($jaEstava) { Escrever-Ok "a pasta $pastaSolucoes já está nas pastas de soluções do BlueplantX (Solution Center)" }
    else { Escrever-Ok "pasta $pastaSolucoes incluída nas pastas de soluções do BlueplantX ($arqBusca)" }
  }
} catch {
  Escrever-Aviso "não consegui incluir $pastaSolucoes nas pastas de soluções do BlueplantX ($($_.Exception.Message))."
  Write-Host "   No BlueplantX (Solution Center), adicione a pasta $pastaSolucoes para ver a solução lá."
}
if (-not $simular -and -not (Test-Path -LiteralPath $destino)) {
  Escrever-Erro "a solução não está em $destino depois da cópia."; exit 1
}

Escrever-Passo '3. Partida automática'
# Na instalação completa (administrador, PC do equipamento): Inicialização de todos os usuários; o atalho antigo do
# usuário sai, para as telas não abrirem duas vezes.
$pastaInicializarUsuario = [Environment]::GetFolderPath('Startup')
$pastaInicializar = if ($JuntoComLojaMes) { [Environment]::GetFolderPath('CommonStartup') } else { $pastaInicializarUsuario }
$atalho = Join-Path $pastaInicializar $nomeAtalho
$abrir = Join-Path $pastaApoio 'abrir-supervisorio.ps1'
$ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
function Criar-Atalho($caminho, $alvo, $argumentos, $pasta, $descricao, $janela = 1) {
  $w = New-Object -ComObject WScript.Shell
  $l = $w.CreateShortcut($caminho)
  $l.TargetPath = $alvo; $l.Arguments = $argumentos; $l.WorkingDirectory = $pasta
  $l.Description = $descricao; $l.WindowStyle = $janela
  $l.IconLocation = "$trichclient,0"
  $l.Save()
}
if ($JuntoComLojaMes) {
  $atalhoUsuario = Join-Path $pastaInicializarUsuario $nomeAtalho
  if ((Test-Path -LiteralPath $atalhoUsuario) -and $atalhoUsuario -ne $atalho) {
    if ($simular) { Escrever-Simulacao "o atalho antigo do usuário ($atalhoUsuario) seria removido" }
    else { Remove-Item -LiteralPath $atalhoUsuario -Force; Escrever-Ok "atalho antigo do usuário removido ($atalhoUsuario)" }
  }
}
$argumentos = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$abrir`""
if ($SemServico) {
  Write-Host '   Modo sem serviço (padrão): ao entrar no Windows, o atalho sobe o Runtime (TStartup /profile:0, Production)'
  Write-Host '   e abre as telas. Sem licença de Runtime (avaliação), o Runtime para a cada ~4 h: reabra pelo atalho'
  Write-Host "   '$($nomeAtalho -replace '\.lnk$','')' da área de trabalho."
} else {
  Write-Host "   Modo serviço (-ComServico): o Runtime sobe com o Windows (serviço '$nomeServico');"
  Write-Host '   as telas (cliente) abrem quando o usuário entra, pelo atalho na Inicialização.'
}
if ($simular) {
  Escrever-Simulacao "atalho '$atalho' -> abrir-supervisorio.ps1 (sobe o Runtime se preciso e abre o TRichClient.exe /ip1:127.0.0.1 /port1:$porta)"
} else {
  New-Item -ItemType Directory -Force -Path $pastaApoio | Out-Null
  Criar-Atalho $atalho $ps $argumentos $pastaApoio 'Abre o supervisório BlueplantX da AUPRO4000 (Runtime e telas)' 7
  Escrever-Ok "atalho na Inicialização: $atalho"
}
# script de abertura (atalhos da Inicialização e da área de trabalho; abrir-supervisorio.bat usa o do pacote)
if ($simular) { Escrever-Simulacao "copiaria o abrir-supervisorio.ps1 para $pastaApoio" }
else {
  New-Item -ItemType Directory -Force -Path $pastaApoio | Out-Null
  Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'abrir-supervisorio.ps1') -Destination $abrir -Force
  # caminho completo da solução, lido pelo abrir-supervisorio.ps1 (TStartup /solution:"<caminho>")
  [IO.File]::WriteAllText((Join-Path $pastaApoio 'solucao.txt'), "$destino`r`n")
  # o log do abrir-supervisorio.ps1 fica nesta pasta: qualquer usuário do PC pode escrever nela
  try { & icacls.exe $pastaApoio /grant '*S-1-5-32-545:(OI)(CI)M' /Q | Out-Null } catch { }
}
if (-not $JuntoComLojaMes -and -not $SemAtalhos) {
  # sozinho (PC separado): atalhos na área de trabalho do usuário; os ícones ficam junto do script de abertura
  $pastaIcones = Join-Path $pastaApoio 'icones'
  $origemIcones = Join-Path $raiz 'icones'
  if (-not $simular -and (Test-Path -LiteralPath $origemIcones)) {
    New-Item -ItemType Directory -Force -Path $pastaIcones | Out-Null
    Copy-Item -Path (Join-Path $origemIcones '*.ico') -Destination $pastaIcones -Force
  }
  if ($simular) { $pastaIcones = $origemIcones }
  $urlLoja = $null; $urlMes = $null
  if ($ServidorLojaMes) { $urlLoja = "http://${ServidorLojaMes}:$PortaLoja/"; $urlMes = "http://${ServidorLojaMes}:$PortaMes/" }
  Criar-Atalhos ([Environment]::GetFolderPath('Desktop')) $pastaIcones $urlLoja $urlMes $abrir -simular:$simular
}

Escrever-Passo '4. Serviço e firewall (administrador)'
$precisaAdmin = (-not $SemFirewall) -or (-not $SemServico) -or [bool](Get-Service -Name $nomeServico -ErrorAction SilentlyContinue)
$codigoAdmin = 0
if (-not $precisaAdmin) {
  Write-Host '   Nada a fazer (-SemServico e -SemFirewall).'
} else {
  $args2 = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-SoAdmin', '-Solucao', "`"$destino`"")
  if ($SemServico) { $args2 += '-SemServico' }
  if ($SemFirewall) { $args2 += '-SemFirewall' }
  $semServicoAgora = $false
  if ($simular) {
    & $PSCommandPath -SoAdmin -Solucao $destino -SemServico:$SemServico -SemFirewall:$SemFirewall -JuntoComLojaMes:$JuntoComLojaMes -WhatIf
  } elseif (Testar-Admin) {
    & $PSCommandPath -SoAdmin -Solucao $destino -SemServico:$SemServico -SemFirewall:$SemFirewall -JuntoComLojaMes:$JuntoComLojaMes
    if ($LASTEXITCODE -eq $CODIGO_SEM_SERVICO) { $semServicoAgora = $true }
    elseif ($LASTEXITCODE -ne 0) { Escrever-Aviso 'a parte de administrador falhou (veja acima).'; $codigoAdmin = 1 }
  } else {
    Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
    try {
      $p = Start-Process powershell -Verb RunAs -PassThru -ArgumentList $args2
      if (-not $p.WaitForExit(300000)) { throw 'sem resposta em 5 minutos' }
      if (-not $SemFirewall -and $p.ExitCode -in 0, $CODIGO_SEM_SERVICO) { Escrever-Ok "porta $porta liberada (regra '$regraFirewall', perfis Domínio, Privado e Público)" }
      if ($p.ExitCode -eq $CODIGO_SEM_SERVICO) {
        $semServicoAgora = $true
        Escrever-Aviso "o Runtime não subiu como serviço (a porta $porta não abriu em $esperaServico s): sem licença de Runtime, o BlueplantX não roda como serviço. O serviço foi removido."
      } elseif ($p.ExitCode -ne 0) { throw "código $($p.ExitCode)" }
      elseif (-not $SemServico) { Escrever-Ok "serviço '$nomeServico' instalado e rodando" }
    } catch {
      Escrever-Aviso "a parte de administrador não foi feita ($($_.Exception.Message))."
      Write-Host '   Rode num PowerShell aberto como administrador:'
      Write-Host "   powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -SoAdmin -Solucao `"$destino`"$(if ($SemServico) {' -SemServico'})$(if ($SemFirewall) {' -SemFirewall'})"
      $codigoAdmin = 1
    }
  }
  if ($semServicoAgora) {
    # o atalho da Inicialização (abrir-supervisorio.ps1) já sobe o Runtime sem o serviço
    $SemServico = [switch]$true
    Escrever-Ok "modo sem serviço: o atalho da Inicialização sobe o Runtime e as telas ($atalho)"
    Write-Host '   Confira a licença de Runtime e rode o instalar.bat -ComServico de novo para voltar ao serviço.'
  }
}
if ($SemServico) {
  if ($simular) { Escrever-Simulacao 'subiria o supervisório agora, na sessão do usuário (atalho da Inicialização), se não estiver no ar' }
  elseif (-not (Runtime-Escutando)) {
    # sobe já, como o usuário (pelo Explorer: fora da janela de administrador). O abrir-supervisorio.ps1 só deixa
    # uma cópia rodar: se o usuário clicar no atalho enquanto isso, não sobe outro Runtime nem mostra erro duas vezes.
    Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList "`"$atalho`""
    $esperaAbrir = 180
    Write-Host "   supervisório iniciado na sessão do usuário; esperando o Runtime abrir a porta $porta (até $esperaAbrir s)..."
    $limite = (Get-Date).AddSeconds($esperaAbrir)
    while (-not (Runtime-Escutando) -and (Get-Date) -lt $limite) { Start-Sleep -Seconds 3 }
    if (Runtime-Escutando) {
      Escrever-Ok "Runtime do supervisório no ar (porta $porta; as telas abrem em seguida)"
    } else {
      $logAbrir = Join-Path $pastaApoio 'abrir-supervisorio.log'
      Escrever-Erro "o Runtime do supervisório não abriu a porta $porta em $esperaAbrir s."
      Write-Host "   Veja o log $logAbrir e os logs do BlueplantX em $(Join-Path $PASTA_DOC_BLUEPLANT 'TraceLogs')."
      Write-Host "   Confira no BlueplantX (Solution Center) se a solução $nomeSolucao roda (Run Production) e a licença."
      Write-Host '   Se o BlueplantX acabou de ser instalado, reinicie o PC: o supervisório sobe ao entrar no Windows.'
      $codigoAdmin = 1
    }
  } else {
    Escrever-Ok "Runtime do supervisório já está no ar (porta $porta)"
  }
}
Escrever-Passo "5. Rede até o CLP ($ipClp, porta $portaClp)"
$ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
    $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and
    $_.InterfaceAlias -notmatch 'vEthernet|WSL|Docker|Loopback|VirtualBox|VMware'
  } | Sort-Object InterfaceAlias)
$naRede = @($ips | Where-Object { $_.IPAddress -like '10.0.100.*' })
if (Testar-Porta $ipClp $portaClp) {
  Escrever-Ok "o CLP responde em ${ipClp}:$portaClp"
} else {
  Escrever-Aviso "o CLP não respondeu em ${ipClp}:$portaClp."
  if ($naRede.Count -eq 0) {
    Write-Host '   Este PC não tem IP na rede da bancada (10.0.100.x, máscara 255.255.255.0).'
    Write-Host '   Ligue o cabo na rede da bancada e dê um IP fixo livre, ex.: 10.0.100.110 (não use .20 CLP,'
    Write-Host '   .22 medidor de energia nem .23 IO-Link).'
  } else {
    Write-Host "   IP deste PC na rede da bancada: $(($naRede | ForEach-Object IPAddress) -join ', '). Confira cabo, CLP ligado e ping $ipClp."
  }
}

Escrever-Passo '6. Como abrir'
$titulo = $nomeAtalho -replace '\.lnk$', ''
if (-not $SemServico) {
  Write-Host "   Telas: abrem sozinhas ao entrar no Windows; depois, atalho '$titulo' na área de trabalho ou abrir-supervisorio.bat"
} else {
  Write-Host "   Runtime e telas: sobem ao entrar no Windows; para reabrir (ou depois das ~4 h da avaliação), atalho '$titulo'"
  Write-Host '   na área de trabalho ou abrir-supervisorio.bat'
}
Write-Host "   Navegador (HTML5): http://localhost:$porta/html5/"
foreach ($ip in $ips) { Write-Host ("   De outro PC:       http://{0}:{1}/html5/    ({2})" -f $ip.IPAddress, $porta, $ip.InterfaceAlias) }
Write-Host '   Parar: parar-supervisorio.bat     Remover a partida automática: parar-supervisorio.bat -Remover'
if (-not $JuntoComLojaMes) {
  Write-Host ''
  if ($ServidorLojaMes) {
    Write-Host "   Loja: http://${ServidorLojaMes}:$PortaLoja     MES: http://${ServidorLojaMes}:$PortaMes"
    foreach ($s in @(@{ N = 'Loja'; P = $PortaLoja }, @{ N = 'MES'; P = $PortaMes })) {
      $url = "http://${ServidorLojaMes}:$($s.P)/api/saude"
      try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
        if ($r.StatusCode -eq 200) { Escrever-Ok "$($s.N) responde ($url)" } else { throw "HTTP $($r.StatusCode)" }
      } catch { Escrever-Aviso "$($s.N) não respondeu em $url (o PC da Loja/MES está ligado e na mesma rede?)" }
    }
  } else {
    Write-Host "   Loja e MES: no navegador, http://<ip-do-PC-da-Loja/MES>:$PortaLoja (Loja) e :$PortaMes (MES)."
    Write-Host '   Para mostrar, testar e criar os atalhos: instalar.bat -SoSupervisorio -ServidorLojaMes <ip>'
  }
}
exit $codigoAdmin
