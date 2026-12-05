# Instalador da Loja e do MES da AUPRO4000 no Windows (chamado pelo instalar.bat, na raiz).
#   1. confere o Docker Desktop (instalado e rodando; tenta iniciar)
#   2. cria o .env a partir do .env.example, se não existir
#   3. docker compose up -d --build e espera a Loja e o MES responderem
#   4. libera as portas da Loja e do MES no Firewall do Windows (perfis Privado e Domínio; pede administrador)
#   5. mostra os endereços locais e de rede
#
# Parâmetros:
#   -SemFirewall   pula o passo 4
#   -SoFirewall    faz só o passo 4 (o próprio instalador se chama assim, como administrador)
param(
  [switch]$SemFirewall,
  [switch]$SoFirewall,
  [int]$PortaLoja = 0,
  [int]$PortaMes = 0
)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

function Testar-Admin {
  $id = [Security.Principal.WindowsIdentity]::GetCurrent()
  return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Porta: variável de ambiente (o docker compose dá preferência a ela), depois o .env, depois o padrão.
function Ler-Porta($nome, $padrao) {
  $valor = [Environment]::GetEnvironmentVariable($nome)
  if (-not $valor -and (Test-Path '.env')) {
    foreach ($linha in Get-Content '.env') {
      if ($linha -match "^\s*$nome\s*=\s*(\d+)\s*$") { $valor = $Matches[1] }
    }
  }
  if (-not $valor) { $valor = $padrao }
  return [int]$valor
}

# ---------------------------------------------------------------------------------------------------------------
# Firewall: uma regra por sistema, com nome fixo (refazer a instalação atualiza a porta, não duplica).
function Liberar-Firewall($portaLoja, $portaMes) {
  $regras = @(
    @{ Nome = 'AUPRO4000-Loja'; Titulo = 'AUPRO4000 Loja'; Porta = $portaLoja },
    @{ Nome = 'AUPRO4000-MES'; Titulo = 'AUPRO4000 MES'; Porta = $portaMes }
  )
  foreach ($r in $regras) {
    $existente = Get-NetFirewallRule -Name $r.Nome -ErrorAction SilentlyContinue
    if ($existente) {
      Set-NetFirewallRule -Name $r.Nome -DisplayName $r.Titulo -Enabled True -Direction Inbound -Action Allow `
        -Profile Domain, Private
      Get-NetFirewallRule -Name $r.Nome | Get-NetFirewallPortFilter | Set-NetFirewallPortFilter -Protocol TCP `
        -LocalPort $r.Porta
      Escrever-Ok "regra '$($r.Titulo)' atualizada (TCP $($r.Porta))"
    } else {
      New-NetFirewallRule -Name $r.Nome -DisplayName $r.Titulo -Description 'Acesso da rede à Loja/MES da AUPRO4000' `
        -Direction Inbound -Action Allow -Protocol TCP -LocalPort $r.Porta -Profile Domain, Private | Out-Null
      Escrever-Ok "regra '$($r.Titulo)' criada (TCP $($r.Porta))"
    }
  }
}

if ($SoFirewall) {
  try {
    Escrever-Passo 'Firewall do Windows'
    Liberar-Firewall $PortaLoja $PortaMes
    exit 0
  } catch {
    Escrever-Erro $_.Exception.Message
    Start-Sleep -Seconds 8
    exit 1
  }
}

# ---------------------------------------------------------------------------------------------------------------
Write-Host 'AUPRO4000: instalação da Loja e do MES' -ForegroundColor White

Escrever-Passo '1. Docker Desktop'
$docker = Get-Command docker -ErrorAction SilentlyContinue
$dockerDesktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
if (-not $docker -and -not (Test-Path $dockerDesktop)) {
  Escrever-Erro 'o Docker Desktop não está instalado.'
  Write-Host '   Baixe em https://www.docker.com/products/docker-desktop/ , instale (com WSL 2),'
  Write-Host '   reinicie o PC, abra o Docker Desktop uma vez e rode o instalar.bat de novo.'
  exit 1
}
if (-not $docker) {
  $env:Path += ";$(Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin')"
}

function Testar-Docker {
  $ErrorActionPreference = 'Continue'
  docker info --format '{{.ServerVersion}}' *> $null
  return ($LASTEXITCODE -eq 0)
}

if (-not (Testar-Docker)) {
  if (-not (Test-Path $dockerDesktop)) {
    Escrever-Erro 'o Docker não responde e o Docker Desktop não foi encontrado. Abra o Docker e tente de novo.'
    exit 1
  }
  Write-Host '   Docker parado: iniciando o Docker Desktop (pode levar 1 ou 2 minutos)...'
  Start-Process $dockerDesktop
  $limite = (Get-Date).AddMinutes(4)
  while (-not (Testar-Docker)) {
    if ((Get-Date) -gt $limite) {
      Escrever-Erro 'o Docker não ficou pronto em 4 minutos. Abra o Docker Desktop, espere "Engine running" e rode de novo.'
      exit 1
    }
    Start-Sleep -Seconds 5
  }
}
Escrever-Ok 'Docker rodando'

Escrever-Passo '2. Configuração (.env)'
if (Test-Path '.env') {
  Escrever-Ok '.env já existe (mantido)'
} else {
  Copy-Item '.env.example' '.env'
  Escrever-Ok '.env criado a partir do .env.example'
}
$portaLoja = Ler-Porta 'PORTA_LOJA' 8080
$portaMes = Ler-Porta 'PORTA_MES' 8081
Write-Host "   Loja na porta $portaLoja, MES na porta $portaMes"

Escrever-Passo '3. Subindo os contêineres (a primeira vez demora alguns minutos)'
$ErrorActionPreference = 'Continue'
docker compose up -d --build
$codigo = $LASTEXITCODE
$ErrorActionPreference = 'Stop'
if ($codigo -ne 0) {
  Escrever-Erro 'o docker compose falhou (veja as mensagens acima). Se a porta estiver em uso, troque PORTA_LOJA/PORTA_MES no .env.'
  exit 1
}

function Esperar-Http($nome, $url) {
  $limite = (Get-Date).AddMinutes(3)
  while ($true) {
    try {
      $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
      if ($r.StatusCode -eq 200) { Escrever-Ok "$nome responde ($url)"; return $true }
    } catch { }
    if ((Get-Date) -gt $limite) { Escrever-Erro "$nome não respondeu em $url (veja: docker compose logs)"; return $false }
    Start-Sleep -Seconds 3
  }
}
$okMes = Esperar-Http 'MES' "http://localhost:$portaMes/api/saude"
$okLoja = Esperar-Http 'Loja' "http://localhost:$portaLoja/api/saude"

Escrever-Passo '4. Firewall do Windows (acesso dos outros computadores)'
$comandoFirewall = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -SoFirewall -PortaLoja $portaLoja -PortaMes $portaMes"
if ($SemFirewall) {
  Write-Host '   Pulado (-SemFirewall).'
} elseif (Testar-Admin) {
  Liberar-Firewall $portaLoja $portaMes
} else {
  Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
  try {
    $p = Start-Process powershell -Verb RunAs -PassThru -ArgumentList @(
      '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
      '-SoFirewall', '-PortaLoja', $portaLoja, '-PortaMes', $portaMes)
    if (-not $p.WaitForExit(180000)) { throw 'sem resposta em 3 minutos' }
    if ($p.ExitCode -ne 0) { throw "código $($p.ExitCode)" }
    Escrever-Ok "portas $portaLoja e $portaMes liberadas (perfis Privado e Domínio)"
  } catch {
    Escrever-Aviso "o firewall não foi configurado ($($_.Exception.Message))."
    Write-Host '   Rode num PowerShell aberto como administrador:'
    Write-Host "   $comandoFirewall"
  }
}
try {
  $publicas = @(Get-NetConnectionProfile -ErrorAction Stop | Where-Object { $_.NetworkCategory -eq 'Public' })
  foreach ($rede in $publicas) {
    Escrever-Aviso "a rede '$($rede.Name)' ($($rede.InterfaceAlias)) está como Pública: as regras não valem nela."
    Write-Host "   Para torná-la Privada (como administrador): Set-NetConnectionProfile -InterfaceIndex $($rede.InterfaceIndex) -NetworkCategory Private"
  }
} catch { }

Escrever-Passo '5. Endereços'
$ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
    $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and
    $_.InterfaceAlias -notmatch 'vEthernet|WSL|Docker|Loopback|VirtualBox|VMware'
  } | Sort-Object InterfaceAlias)
Write-Host "   Neste PC:      Loja http://localhost:$portaLoja    MES http://localhost:$portaMes"
foreach ($ip in $ips) {
  Write-Host ("   Na rede:       Loja http://{0}:{1}    MES http://{0}:{2}    ({3})" -f $ip.IPAddress, $portaLoja, $portaMes, $ip.InterfaceAlias)
}
if (-not $ips) { Write-Host '   (nenhum IP de rede encontrado)' }
Write-Host ''
Write-Host '   Abrir no navegador: abrir.bat     Parar: parar.bat (os dados ficam guardados)'
Write-Host '   Os contêineres voltam sozinhos quando o Docker Desktop iniciar.'

if (-not ($okLoja -and $okMes)) { exit 1 }
exit 0
