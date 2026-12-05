# Abre a Loja e o MES no navegador padrão (chamado pelo abrir.bat, na raiz). Portas do .env (padrão 8080 e 8081).
$raiz = Split-Path -Parent $PSScriptRoot
$portas = @{ PORTA_LOJA = 8080; PORTA_MES = 8081 }
$env_ = Join-Path $raiz '.env'
if (Test-Path $env_) {
  foreach ($linha in Get-Content $env_) {
    if ($linha -match '^\s*(PORTA_LOJA|PORTA_MES)\s*=\s*(\d+)\s*$') { $portas[$Matches[1]] = [int]$Matches[2] }
  }
}
Start-Process "http://localhost:$($portas.PORTA_LOJA)"
Start-Process "http://localhost:$($portas.PORTA_MES)"
