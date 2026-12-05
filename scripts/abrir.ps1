# Abre a Loja e o MES no navegador padrão (chamado pelo abrir.bat). Portas da instalação nativa
# (C:\ProgramData\AUPRO4000\instalacao.json), senão as do .env (Docker), senão 8080 e 8081.
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')
$raiz = Split-Path -Parent $PSScriptRoot
$portas = @{ PORTA_LOJA = 8080; PORTA_MES = 8081 }
$instalacao = Ler-Instalacao
if ($instalacao -and $instalacao.portaLoja) {
  $portas.PORTA_LOJA = [int]$instalacao.portaLoja; $portas.PORTA_MES = [int]$instalacao.portaMes
} else {
  $env_ = Ler-Env (Join-Path $raiz '.env')
  foreach ($k in @('PORTA_LOJA', 'PORTA_MES')) { if ($env_[$k] -match '^\d+$') { $portas[$k] = [int]$env_[$k] } }
}
Start-Process "http://localhost:$($portas.PORTA_LOJA)"
Start-Process "http://localhost:$($portas.PORTA_MES)"
