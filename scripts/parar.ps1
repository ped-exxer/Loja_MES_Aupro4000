# Para a Loja e o MES da AUPRO4000 (chamado pelo parar.bat). Os dados ficam guardados.
#   - instalação nativa (serviços AUPRO4000-*): para Loja, MES, gateway e o MariaDB, nessa ordem (pede
#     administrador). Os serviços continuam com partida automática: voltam quando o Windows reinicia. Para subir já,
#     rode o instalar.bat de novo (ou inicie os serviços no services.msc)
#   - instalação com Docker (ou -Docker): docker compose down (o volume do banco fica)
#
# Parâmetros:
#   -Docker    para os contêineres mesmo que a instalação nativa exista
#   -SoApp     (nativa) para só a Loja, o MES e o gateway; o MariaDB continua
#   -WhatIf    só mostra o que seria feito
#   -Elevado, -Log  uso interno (a janela de administrador)
#
# Códigos de saída:
#   0  parado com sucesso, ou não havia nada no ar para parar
#   1  erro (serviço que não parou, docker compose down que falhou, permissão negada)
#   2  (Docker) o Docker não está rodando (ou não está instalado): não foi possível conferir nem parar nada
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$Docker,
  [switch]$SoApp,
  [switch]$Elevado,
  [string]$Log = ''
)
$ErrorActionPreference = 'Stop'
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')

# ---------------------------------------------------------------------------------------------------------------
if (-not $Docker -and (Instalacao-Nativa)) {
  if (-not $Elevado) { Write-Host 'AUPRO4000: parando a Loja e o MES (serviços do Windows)' -ForegroundColor White }
  $rodando = @(($SERVICOS_APP + $SERVICO_BANCO) | Where-Object { (Get-Service $_ -ErrorAction SilentlyContinue).Status -eq 'Running' })
  if ($rodando.Count -eq 0) { Escrever-Ok 'nada para parar: os serviços já estavam parados.'; exit 0 }
  if (-not $simular -and -not $Elevado -and -not (Testar-Admin)) {
    exit (Executar-Elevado $PSCommandPath (Argumentos-De $PSBoundParameters @('Elevado', 'Log', 'WhatIf')) 'parar')
  }
  if ($Elevado) { Iniciar-Log $Log }
  $falhas = Parar-Servicos -comBanco:(-not $SoApp) -simular:$simular
  $codigo = 0
  if ($falhas.Count) { Escrever-Erro "não pararam: $($falhas -join ', ')"; $codigo = 1 }
  elseif (-not $simular) {
    Write-Host ''
    Escrever-Ok 'parado. Os dados ficam guardados; os serviços voltam quando o Windows reiniciar (ou rode o instalar.bat).'
  }
  if ($Elevado) { Terminar-Log $Log $codigo }
  exit $codigo
}

# ---------------------------------------------------------------------------------------------------------------
# Docker
Write-Host 'AUPRO4000: parando a Loja e o MES (Docker)' -ForegroundColor White
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  $bin = Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin'
  if (Test-Path (Join-Path $bin 'docker.exe')) { $env:Path += ";$bin" }
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Escrever-Aviso 'o Docker não está instalado (comando docker não encontrado) e não há serviços AUPRO4000: não há nada no ar para parar.'
  exit 2
}

$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' *> $null
if ($LASTEXITCODE -ne 0) {
  Escrever-Aviso 'o Docker não está rodando: a Loja e o MES já estão fora do ar (não há nada para parar).'
  Write-Host '   Para subir de novo, abra o Docker Desktop e rode o instalar.bat -Docker.'
  exit 2
}

# Contêineres deste projeto (rodando ou não), pelo nome fixo do projeto Compose (e pelo nome antigo, até a v1.0.1).
function Listar-Conteineres([string]$projeto) {
  $saida = docker compose -p $projeto ps -a -q 2>&1
  if ($LASTEXITCODE -ne 0) { throw "docker compose ps falhou: $($saida -join ' ')" }
  return @($saida | Where-Object { "$_".Trim() })
}

$parados = 0
foreach ($projeto in @($PROJETO_COMPOSE, $PROJETO_COMPOSE_ANTIGO)) {
  try {
    $antes = Listar-Conteineres $projeto
  } catch {
    Escrever-Erro $_.Exception.Message
    exit 1
  }
  if ($antes.Count -eq 0) { continue }
  $parados += $antes.Count
  if ($simular) { Escrever-Simulacao "docker compose -p $projeto down ($($antes.Count) contêiner(es); o volume fica)"; continue }

  docker compose -p $projeto down
  $codigo = $LASTEXITCODE
  if ($codigo -ne 0) {
    Escrever-Erro "o docker compose down falhou (código $codigo; veja as mensagens acima)."
    exit 1
  }
  try {
    $depois = Listar-Conteineres $projeto
  } catch {
    Escrever-Erro $_.Exception.Message
    exit 1
  }
  if ($depois.Count -gt 0) {
    Escrever-Erro "o docker compose down terminou, mas $($depois.Count) contêiner(es) continuam (veja: docker compose -p $projeto ps -a)."
    exit 1
  }
}
if ($parados -eq 0) {
  Escrever-Ok 'nada para parar: a Loja e o MES não estavam no ar.'
  exit 0
}
if ($simular) { exit 0 }
Write-Host ''
Escrever-Ok 'parado. Os dados ficam guardados; para subir de novo, rode o instalar.bat -Docker.'
exit 0
