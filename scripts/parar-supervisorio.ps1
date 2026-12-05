# Para o supervisório BlueplantX da AUPRO4000 neste PC (chamado pelo parar-supervisorio.bat).
#   - com serviço (TStartup-AUPRO4000_Supervisorio): para o serviço (pede administrador)
#   - sem serviço (o padrão; TStartup aberto pelo atalho ou pelo usuário): fecha o cliente e o Runtime do BlueplantX
#     (TRichClient, TStartup, TServer, TRunModule...; o Designer fica aberto)
# Use para deixar UM só supervisório ligado ao CLP (por exemplo, parar o do PC da Loja/MES depois que o do PC da
# bancada estiver no ar).
#
# Parâmetros:
#   -Remover   também tira a partida automática: remove o serviço, os atalhos da Inicialização e da área de trabalho
#              (do usuário e de todos os usuários) e o script de abertura
#              (a solução e a regra do firewall ficam; a regra se remove com -RemoverFirewall)
#   -RemoverFirewall  remove também a regra 'AUPRO4000-Supervisorio' do firewall
#   -WhatIf    só mostra o que seria feito
#   -SoAdmin   uso interno: parte de administrador (serviço e firewall)
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$Remover,
  [switch]$RemoverFirewall,
  [switch]$SoAdmin
)

$ErrorActionPreference = 'Stop'
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false   # a simulação é feita pelo próprio script (evita os "What if" dos cmdlets)
$nomeSolucao = 'AUPRO4000_Supervisorio'
$nomeServico = "TStartup-$nomeSolucao"
$porta = 3101
$tmanage = 'C:\Program Files\Altus\BlueplantX\TManageServices.exe'
$regraFirewall = 'AUPRO4000-Supervisorio'
$atalho = Join-Path ([Environment]::GetFolderPath('Startup')) 'AUPRO4000 Supervisório.lnk'
$atalhoTodos = Join-Path ([Environment]::GetFolderPath('CommonStartup')) 'AUPRO4000 Supervisório.lnk'
$atalhoMesa = Join-Path ([Environment]::GetFolderPath('Desktop')) 'AUPRO4000 Supervisório.lnk'
$atalhoMesaTodos = Join-Path ([Environment]::GetFolderPath('CommonDesktopDirectory')) 'AUPRO4000 Supervisório.lnk'
$pastaApoio = Join-Path ([Environment]::GetFolderPath('CommonDocuments')) 'Blueplant\AUPRO4000'
# Processos do Runtime e do cliente (não inclui o Designer nem os servidores MCP).
$processos = @('TRichClient', 'TSmartClient', 'TStartup', 'TServer', 'TRunModule', 'TReportServer', 'TRemoteDevice', 'T.Kernel.Internal1')

function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Simulacao($texto) { Write-Host "   simulação: $texto" -ForegroundColor DarkCyan }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

function Testar-Admin {
  $id = [Security.Principal.WindowsIdentity]::GetCurrent()
  return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Parte-Admin {
  $s = Get-Service -Name $nomeServico -ErrorAction SilentlyContinue
  if ($s) {
    if ($simular) { Escrever-Simulacao "o serviço '$nomeServico' seria parado$(if ($Remover) {' e removido'})" }
    else {
      if ($s.Status -ne 'Stopped') { Stop-Service -Name $nomeServico -Force }
      Escrever-Ok "serviço '$nomeServico' parado"
      if ($Remover) {
        $ErrorActionPreference = 'Continue'
        & $tmanage /uninstalltstartup "/solution:$nomeSolucao" /silent | Out-Null
        $ErrorActionPreference = 'Stop'
        if (Get-Service -Name $nomeServico -ErrorAction SilentlyContinue) { throw "não foi possível remover o serviço '$nomeServico'" }
        Escrever-Ok "serviço '$nomeServico' removido"
      }
    }
  }
  if ($Remover) {
    # atalhos de todos os usuários (criados pelo instalar.bat)
    foreach ($alvo in @($atalhoTodos, $atalhoMesaTodos)) {
      if (Test-Path -LiteralPath $alvo) {
        if ($simular) { Escrever-Simulacao "removeria $alvo" } else { Remove-Item -LiteralPath $alvo -Force; Escrever-Ok "removido: $alvo" }
      }
    }
  }
  if ($RemoverFirewall -and (Get-NetFirewallRule -Name $regraFirewall -ErrorAction SilentlyContinue)) {
    if ($simular) { Escrever-Simulacao "a regra '$regraFirewall' seria removida" }
    else { Remove-NetFirewallRule -Name $regraFirewall; Escrever-Ok "regra '$regraFirewall' removida" }
  }
}

if ($SoAdmin) {
  try {
    if (-not $simular -and -not (Testar-Admin)) { throw 'é preciso rodar como administrador.' }
    Parte-Admin
    exit 0
  } catch { Escrever-Erro $_.Exception.Message; Start-Sleep -Seconds 10; exit 1 }
}

Write-Host 'AUPRO4000: parando o supervisório BlueplantX deste PC' -ForegroundColor White
$codigo = 0

# 1. Serviço e firewall (administrador, só se houver o que fazer)
$temServico = [bool](Get-Service -Name $nomeServico -ErrorAction SilentlyContinue)
$temRegra = $RemoverFirewall -and [bool](Get-NetFirewallRule -Name $regraFirewall -ErrorAction SilentlyContinue)
$temAtalhoTodos = $Remover -and ((Test-Path -LiteralPath $atalhoTodos) -or (Test-Path -LiteralPath $atalhoMesaTodos))
if ($temServico -or $temRegra -or $temAtalhoTodos) {
  if ($simular -or (Testar-Admin)) {
    try { Parte-Admin } catch { Escrever-Erro $_.Exception.Message; $codigo = 1 }
  } else {
    Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-SoAdmin')
    if ($Remover) { $a += '-Remover' }
    if ($RemoverFirewall) { $a += '-RemoverFirewall' }
    try {
      $p = Start-Process powershell -Verb RunAs -PassThru -ArgumentList $a
      if (-not $p.WaitForExit(180000)) { throw 'sem resposta em 3 minutos' }
      if ($p.ExitCode -ne 0) { throw "código $($p.ExitCode)" }
      if ($temServico) { Escrever-Ok "serviço '$nomeServico' parado$(if ($Remover) {' e removido'})" }
      if ($temAtalhoTodos) { Escrever-Ok 'atalhos de todos os usuários removidos' }
    } catch { Escrever-Erro "a parte de administrador não foi feita ($($_.Exception.Message))."; $codigo = 1 }
  }
} else {
  Write-Host "   Sem serviço '$nomeServico' neste PC (o padrão: o Runtime roda na sessão do usuário)."
}

# 2. Runtime e cliente abertos pelo usuário (TStartup manual ou atalho)
$abertos = @(Get-Process -Name $processos -ErrorAction SilentlyContinue | Where-Object {
    try { $_.Path -like 'C:\Program Files\Altus\BlueplantX\*' } catch { $false } })
# o TServer e os módulos (TRunModule) do BlueplantX 10.1 rodam como "dotnet ...\TServer.dll" (os MCP ficam)
$abertos += @(Get-CimInstance Win32_Process -Filter "Name='dotnet.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'Altus\\BlueplantX\\.*\\(TServer|TRunModule)\.dll' } |
    ForEach-Object { [pscustomobject]@{ Name = $(if ($_.CommandLine -match 'TServer\.dll') { 'TServer' } else { 'TRunModule' }); Id = $_.ProcessId } })
if ($abertos.Count -eq 0) {
  Write-Host '   Nenhum Runtime ou cliente do BlueplantX aberto pelo usuário.'
} elseif ($simular) {
  Escrever-Simulacao "fecharia: $(($abertos | ForEach-Object { "$($_.Name) ($($_.Id))" }) -join ', ')"
} else {
  foreach ($p in $abertos) { try { Stop-Process -Id $p.Id -Force -ErrorAction Stop } catch { } }
  Escrever-Ok "fechados: $(($abertos | ForEach-Object Name | Sort-Object -Unique) -join ', ')"
}

# 3. Partida automática do usuário
if ($Remover) {
  foreach ($alvo in @($atalho, $atalhoMesa, (Join-Path $pastaApoio 'abrir-supervisorio.ps1'), (Join-Path $pastaApoio 'solucao.txt'))) {
    if (Test-Path -LiteralPath $alvo) {
      if ($simular) { Escrever-Simulacao "removeria $alvo" } else { Remove-Item -LiteralPath $alvo -Force; Escrever-Ok "removido: $alvo" }
    }
  }
} elseif ((Test-Path -LiteralPath $atalho) -or (Test-Path -LiteralPath $atalhoTodos)) {
  Write-Host "   O atalho da Inicialização continua: o supervisório volta ao entrar no Windows (para tirar: -Remover)."
}

# 4. Conferência
if (-not $simular) {
  Start-Sleep -Seconds 2
  if (Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue) {
    Escrever-Aviso "a porta $porta ainda está aberta: algum Runtime continua no ar (Designer rodando a solução?)."
    $codigo = 1
  } else {
    Escrever-Ok "nenhum Runtime na porta $porta"
  }
}
exit $codigo
