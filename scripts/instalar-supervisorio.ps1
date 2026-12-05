# Instalador do supervisório BlueplantX da AUPRO4000 no PC da bancada (chamado pelo instalar-supervisorio.bat).
# Este PC precisa só do BlueplantX 10.1 e da rede até o CLP; a Loja e o MES ficam no PC servidor (Docker) e são
# abertos pelo navegador. Também serve para o caso "mesmo PC" (Loja/MES e supervisório juntos).
#   1. confere o BlueplantX 10.1 (C:\Program Files\Altus\BlueplantX\bp-10) e lembra da licença de Runtime
#   2. copia a solução (supervisorio\AUPRO4000_Supervisorio.dbsln) para a pasta de soluções do BlueplantX;
#      se já houver uma diferente, pergunta e guarda a antiga com data e hora
#   3. partida automática: serviço do Windows TStartup-AUPRO4000_Supervisorio (perfil Production, porta 3101) e
#      atalho do cliente (telas) na Inicialização do usuário; com -SemServico, só um atalho que roda o TStartup
#   4. libera a porta 3101 no Firewall do Windows (clientes de outros PCs e cliente HTML5; perfis Privado e Domínio)
#   5. testa a rede até o CLP (10.0.100.20, porta 102)
#   6. mostra como abrir o supervisório e os endereços da Loja e do MES
# Os passos 3 (serviço) e 4 pedem administrador (janela do Windows); o resto roda com o usuário.
#
# Parâmetros:
#   -ServidorLojaMes <ip>  IP do PC da Loja/MES: mostra http://<ip>:8080 e :8081 e testa se respondem
#   -SemServico            sem serviço: atalho do TStartup na Inicialização (o supervisório sobe quando o usuário entra)
#   -SemFirewall           não mexe no firewall
#   -Substituir            substitui a solução existente sem perguntar (a antiga é guardada com data e hora)
#   -WhatIf                só mostra o que seria feito (nada é copiado, criado nem instalado)
#   -SoAdmin               uso interno: só a parte de administrador (o próprio instalador se chama assim)
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [string]$ServidorLojaMes = '',
  [switch]$SemServico,
  [switch]$SemFirewall,
  [switch]$Substituir,
  [switch]$SoAdmin,
  [string]$Solucao = ''
)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false   # a simulação é feita pelo próprio script (evita os "What if" dos cmdlets)

$nomeSolucao = 'AUPRO4000_Supervisorio'
$nomeServico = "TStartup-$nomeSolucao"
$porta = 3101                       # perfil Production (cliente Rich, cliente HTML5 e MCP do Runtime)
$ipClp = '10.0.100.20'
$portaClp = 102
$pastaBlueplant = 'C:\Program Files\Altus\BlueplantX'
$pastaBp = Join-Path $pastaBlueplant 'bp-10'
$pastaSolucoes = 'C:\Users\Public\Documents\Blueplant\Solutions'
$pastaApoio = 'C:\Users\Public\Documents\Blueplant\AUPRO4000'   # script que abre o cliente (usado pelo atalho)
$origem = Join-Path $raiz "supervisorio\$nomeSolucao.dbsln"
$destino = Join-Path $pastaSolucoes "$nomeSolucao.dbsln"
if ($Solucao) { $destino = $Solucao }
$tstartup = Join-Path $pastaBp 'net10.0\TStartup.exe'          # a solução é .NET 10
$trichclient = Join-Path $pastaBp 'TRichClient.exe'
$tmanage = Join-Path $pastaBlueplant 'TManageServices.exe'
$nomeAtalho = 'AUPRO4000 Supervisório.lnk'
$regraFirewall = 'AUPRO4000-Supervisorio'

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Simulacao($texto) { Write-Host "   simulação: $texto" -ForegroundColor DarkCyan }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

function Testar-Admin {
  $id = [Security.Principal.WindowsIdentity]::GetCurrent()
  return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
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
function Liberar-Firewall {
  $existente = Get-NetFirewallRule -Name $regraFirewall -ErrorAction SilentlyContinue
  if ($simular) {
    if ($existente) { Escrever-Simulacao "a regra '$regraFirewall' seria atualizada (entrada, TCP $porta, Privado e Domínio)" }
    else { Escrever-Simulacao "a regra '$regraFirewall' seria criada (entrada, TCP $porta, Privado e Domínio)" }
    return
  }
  if ($existente) {
    Set-NetFirewallRule -Name $regraFirewall -NewDisplayName 'AUPRO4000 Supervisório (BlueplantX)' -Enabled True `
      -Direction Inbound -Action Allow -Profile Domain, Private
    Get-NetFirewallRule -Name $regraFirewall | Get-NetFirewallPortFilter | Set-NetFirewallPortFilter -Protocol TCP -LocalPort $porta
    Escrever-Ok "regra '$regraFirewall' atualizada (TCP $porta)"
  } else {
    New-NetFirewallRule -Name $regraFirewall -DisplayName 'AUPRO4000 Supervisório (BlueplantX)' `
      -Description 'Runtime do supervisório da AUPRO4000, perfil Production: clientes de outros PCs e cliente HTML5' `
      -Direction Inbound -Action Allow -Protocol TCP -LocalPort $porta -Profile Domain, Private | Out-Null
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
    Escrever-Simulacao "TManageServices.exe /installtstartup /solution:`"$destino`" /silent  (serviço '$nomeServico', perfil Production)"
    Escrever-Simulacao "o serviço seria iniciado e o instalador esperaria a porta $porta"
    return
  }
  # Refazer a instalação reinstala o serviço (o caminho da solução pode ter mudado).
  Remover-Servico
  $codigo = Rodar-TManage @('/installtstartup', "/solution:$destino", '/silent')
  $s = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  if ($codigo -ne 0 -or -not $s) { throw "o TManageServices não instalou o serviço '$nomeServico' (código $codigo)" }
  Set-Service -Name $nomeServico -StartupType Automatic
  if ($s.Status -ne 'Running') { Start-Service -Name $nomeServico }
  Escrever-Ok "serviço '$nomeServico' instalado (automático) e iniciado"
  $limite = (Get-Date).AddMinutes(2)
  while (-not (Runtime-Escutando)) {
    if ((Get-Date) -gt $limite) { throw "o serviço iniciou, mas a porta $porta não abriu em 2 minutos (veja os TraceLogs)" }
    Start-Sleep -Seconds 3
  }
  Escrever-Ok "Runtime no ar (porta $porta)"
}

if ($SoAdmin) {
  try {
    if (-not $simular -and -not (Testar-Admin)) { throw 'é preciso rodar como administrador.' }
    if (-not $SemFirewall) { Escrever-Passo 'Firewall do Windows'; Liberar-Firewall }
    Escrever-Passo 'Serviço do Windows'
    if ($SemServico) { Remover-Servico } else { Instalar-Servico }
    if (-not $simular) { Start-Sleep -Seconds 3 }
    exit 0
  } catch {
    Escrever-Erro $_.Exception.Message
    Start-Sleep -Seconds 10
    exit 1
  }
}

# ---------------------------------------------------------------------------------------------------------------
Write-Host 'AUPRO4000: instalação do supervisório BlueplantX' -ForegroundColor White
if ($simular) { Write-Host '(simulação: nada será copiado, criado nem instalado)' -ForegroundColor DarkCyan }

Escrever-Passo '1. BlueplantX'
if (-not (Test-Path -LiteralPath $pastaBp)) {
  Escrever-Erro "o BlueplantX não está instalado (não achei $pastaBp)."
  Write-Host '   Instale o BlueplantX 10.1.5 (Altus) e rode o instalar-supervisorio.bat de novo.'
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
Escrever-Aviso 'licença de Runtime: sem licença, o BlueplantX roda em avaliação e para o Runtime a cada ~4 horas.'
Write-Host '   Ative a licença no BlueplantX (Server Information / Licença) antes de usar na aula.'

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
    if ($simular) {
      Escrever-Simulacao 'perguntaria se substitui (a antiga seria guardada com data e hora)'
    } elseif (-not $Substituir) {
      $r = Read-Host '   Substituir pela do pacote? A atual é guardada com data e hora. (S/N)'
      if ($r -notmatch '^[sS]') { Write-Host '   Mantida a solução atual.'; $copiar = $false }
    }
  }
}
if ($copiar) {
  $servicoAtual = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  if ((Runtime-Escutando) -or ($servicoAtual -and $servicoAtual.Status -eq 'Running')) {
    if ($simular) {
      Escrever-Simulacao "o supervisório está rodando (porta $porta): a cópia pediria parar antes (parar-supervisorio.bat)"
    } else {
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

Escrever-Passo '3. Partida automática'
$pastaInicializar = [Environment]::GetFolderPath('Startup')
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
if ($SemServico) {
  Write-Host '   Modo sem serviço: o supervisório (servidor e telas) sobe quando o usuário entra no Windows.'
  $argumentos = "/solution:`"$destino`" /profile:Production"
  if ($simular) { Escrever-Simulacao "atalho '$atalho' -> TStartup.exe $argumentos" }
  else {
    Criar-Atalho $atalho $tstartup $argumentos (Split-Path -Parent $tstartup) 'Supervisório BlueplantX da AUPRO4000 (TStartup, perfil Production)'
    Escrever-Ok "atalho na Inicialização: $atalho"
  }
} else {
  Write-Host "   Modo serviço: o Runtime sobe com o Windows (serviço '$nomeServico');"
  Write-Host '   as telas (cliente) abrem quando o usuário entra, pelo atalho na Inicialização.'
  $argumentos = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$abrir`""
  if ($simular) {
    Escrever-Simulacao "copiaria o abrir-supervisorio.ps1 para $pastaApoio"
    Escrever-Simulacao "atalho '$atalho' -> espera a porta $porta e abre o TRichClient.exe /ip1:127.0.0.1 /port1:$porta"
  } else {
    New-Item -ItemType Directory -Force -Path $pastaApoio | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'abrir-supervisorio.ps1') -Destination $abrir -Force
    Criar-Atalho $atalho $ps $argumentos $pastaApoio 'Abre as telas do supervisório BlueplantX da AUPRO4000' 7
    Escrever-Ok "atalho na Inicialização: $atalho"
  }
}

Escrever-Passo '4. Serviço e firewall (administrador)'
$precisaAdmin = (-not $SemFirewall) -or (-not $SemServico) -or [bool](Get-Service -Name $nomeServico -ErrorAction SilentlyContinue)
if (-not $precisaAdmin) {
  Write-Host '   Nada a fazer (-SemServico e -SemFirewall).'
} else {
  $args2 = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-SoAdmin', '-Solucao', "`"$destino`"")
  if ($SemServico) { $args2 += '-SemServico' }
  if ($SemFirewall) { $args2 += '-SemFirewall' }
  if ($simular) {
    & $PSCommandPath -SoAdmin -Solucao $destino -SemServico:$SemServico -SemFirewall:$SemFirewall -WhatIf
  } elseif (Testar-Admin) {
    & $PSCommandPath -SoAdmin -Solucao $destino -SemServico:$SemServico -SemFirewall:$SemFirewall
    if ($LASTEXITCODE -ne 0) { Escrever-Aviso 'a parte de administrador falhou (veja acima).' }
  } else {
    Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
    try {
      $p = Start-Process powershell -Verb RunAs -PassThru -ArgumentList $args2
      if (-not $p.WaitForExit(300000)) { throw 'sem resposta em 5 minutos' }
      if ($p.ExitCode -ne 0) { throw "código $($p.ExitCode)" }
      if (-not $SemFirewall) { Escrever-Ok "porta $porta liberada (regra '$regraFirewall', perfis Privado e Domínio)" }
      if (-not $SemServico) { Escrever-Ok "serviço '$nomeServico' instalado e rodando" }
    } catch {
      Escrever-Aviso "a parte de administrador não foi feita ($($_.Exception.Message))."
      Write-Host '   Rode num PowerShell aberto como administrador:'
      Write-Host "   powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -SoAdmin$(if ($SemServico) {' -SemServico'})$(if ($SemFirewall) {' -SemFirewall'})"
    }
  }
}
try {
  foreach ($rede in @(Get-NetConnectionProfile -ErrorAction Stop | Where-Object { $_.NetworkCategory -eq 'Public' })) {
    Escrever-Aviso "a rede '$($rede.Name)' ($($rede.InterfaceAlias)) está como Pública: a regra do firewall não vale nela."
    Write-Host "   Para torná-la Privada (como administrador): Set-NetConnectionProfile -InterfaceIndex $($rede.InterfaceIndex) -NetworkCategory Private"
  }
} catch { }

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
    Write-Host '   .22 medidor de energia, .23 IO-Link nem o IP do PC da Loja/MES).'
  } else {
    Write-Host "   IP deste PC na rede da bancada: $(($naRede | ForEach-Object IPAddress) -join ', '). Confira cabo, CLP ligado e ping $ipClp."
  }
}

Escrever-Passo '6. Como abrir'
if (-not $SemServico) {
  Write-Host "   Telas: atalho '$($nomeAtalho -replace '\.lnk$','')' (abre sozinho ao entrar no Windows) ou abrir-supervisorio.bat"
} else {
  Write-Host "   Telas: entre de novo no Windows ou dê dois cliques no atalho '$($nomeAtalho -replace '\.lnk$','')' na Inicialização"
}
Write-Host "   Navegador (HTML5): http://localhost:$porta/html5/"
foreach ($ip in $ips) { Write-Host ("   De outro PC:       http://{0}:{1}/html5/    ({2})" -f $ip.IPAddress, $porta, $ip.InterfaceAlias) }
Write-Host '   Parar: parar-supervisorio.bat     Remover a partida automática: parar-supervisorio.bat -Remover'
Write-Host ''
if ($ServidorLojaMes) {
  Write-Host "   Loja: http://${ServidorLojaMes}:8080     MES: http://${ServidorLojaMes}:8081"
  foreach ($s in @(@{ N = 'Loja'; P = 8080 }, @{ N = 'MES'; P = 8081 })) {
    $url = "http://${ServidorLojaMes}:$($s.P)/api/saude"
    try {
      $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
      if ($r.StatusCode -eq 200) { Escrever-Ok "$($s.N) responde ($url)" } else { throw "HTTP $($r.StatusCode)" }
    } catch { Escrever-Aviso "$($s.N) não respondeu em $url (o PC da Loja/MES está ligado e na mesma rede?)" }
  }
} else {
  Write-Host '   Loja e MES: no navegador, http://<ip-do-PC-da-Loja/MES>:8080 (Loja) e :8081 (MES).'
  Write-Host '   Para mostrar e testar os endereços: instalar-supervisorio.bat -ServidorLojaMes <ip>'
}
exit 0
