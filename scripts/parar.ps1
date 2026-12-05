# Para a Loja e o MES da AUPRO4000 (chamado pelo parar.bat, na raiz). Os dados (volume do banco) ficam guardados.
# Códigos de saída:
#   0  parado com sucesso, ou não havia nada no ar para parar
#   1  erro no docker compose down (ou algum contêiner continuou de pé)
#   2  o Docker não está rodando (ou não está instalado): não foi possível conferir nem parar nada
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

Write-Host 'AUPRO4000: parando a Loja e o MES' -ForegroundColor White

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  $bin = Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin'
  if (Test-Path (Join-Path $bin 'docker.exe')) { $env:Path += ";$bin" }
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  Escrever-Aviso 'o Docker não está instalado (comando docker não encontrado): não há nada no ar para parar.'
  exit 2
}

$ErrorActionPreference = 'Continue'
docker info --format '{{.ServerVersion}}' *> $null
if ($LASTEXITCODE -ne 0) {
  Escrever-Aviso 'o Docker não está rodando: a Loja e o MES já estão fora do ar (não há nada para parar).'
  Write-Host '   Para subir de novo, abra o Docker Desktop e rode o instalar.bat.'
  exit 2
}

# Contêineres deste projeto (rodando ou não), pelo docker-compose.yml da pasta.
function Listar-Conteineres {
  $saida = docker compose ps -a -q 2>&1
  if ($LASTEXITCODE -ne 0) { throw "docker compose ps falhou: $($saida -join ' ')" }
  return @($saida | Where-Object { "$_".Trim() })
}

try {
  $antes = Listar-Conteineres
} catch {
  Escrever-Erro $_.Exception.Message
  exit 1
}
if ($antes.Count -eq 0) {
  Escrever-Ok 'nada para parar: a Loja e o MES não estavam no ar.'
  exit 0
}

docker compose down
$codigo = $LASTEXITCODE
if ($codigo -ne 0) {
  Escrever-Erro "o docker compose down falhou (código $codigo; veja as mensagens acima)."
  exit 1
}
try {
  $depois = Listar-Conteineres
} catch {
  Escrever-Erro $_.Exception.Message
  exit 1
}
if ($depois.Count -gt 0) {
  Escrever-Erro "o docker compose down terminou, mas $($depois.Count) contêiner(es) continuam (veja: docker compose ps -a)."
  exit 1
}
Write-Host ''
Escrever-Ok 'parado. Os dados ficam guardados; para subir de novo, rode o instalar.bat.'
exit 0
