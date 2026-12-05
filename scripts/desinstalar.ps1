# Desinstala a Loja e o MES da AUPRO4000 instalados como serviços (chamado pelo desinstalar.bat).
#   1. para e remove os serviços AUPRO4000-Loja, AUPRO4000-MES, AUPRO4000-Gateway e AUPRO4000-MariaDB
#   2. remove as regras do firewall AUPRO4000-Loja e AUPRO4000-MES
#   3. remove os atalhos da área de trabalho pública (AUPRO4000 Loja, MES e Supervisório)
#   4. remove a pasta do programa (C:\Program Files\AUPRO4000)
#   Os dados ficam em C:\ProgramData\AUPRO4000 (banco, configuração com as senhas, logs, backups): instalar de novo
#   reaproveita tudo. Só com -ApagarDados (e digitando APAGAR) essa pasta também sai, sem volta.
# O supervisório (BlueplantX) não é tocado (só o atalho dele na área de trabalho sai): parar-supervisorio.bat -Remover.
#
# Parâmetros:
#   -ApagarDados   apaga também C:\ProgramData\AUPRO4000 (pede para digitar APAGAR; faça um backup.bat antes)
#   -WhatIf        só mostra o que seria feito
#   -SemPerguntar, -Elevado, -Log  uso interno
#
# Códigos de saída: 0 desinstalado (ou nada instalado); 1 erro; 2 cancelado.
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$ApagarDados,
  [switch]$SemPerguntar,
  [switch]$Elevado,
  [string]$Log = ''
)
$ErrorActionPreference = 'Stop'
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')

$instalacao = Ler-Instalacao
$programa = if ($instalacao -and $instalacao.programa) { $instalacao.programa } else { $PASTA_PROGRAMA_PADRAO }
$pastaAtalhos = [Environment]::GetFolderPath('CommonDesktopDirectory')

if (-not $Elevado) {
  Write-Host 'AUPRO4000: desinstalação da Loja e do MES (serviços do Windows)' -ForegroundColor White
  if ($simular) { Write-Host '(simulação: nada será removido)' -ForegroundColor DarkCyan }
  $servicos = @(($SERVICOS_APP + $SERVICO_BANCO) | Where-Object { Servico-Existe $_ })
  $atalhos = @(@($ATALHO_LOJA, $ATALHO_MES, $ATALHO_SUPERVISORIO) | Where-Object { Test-Path -LiteralPath (Join-Path $pastaAtalhos $_) })
  if ($servicos.Count -eq 0 -and $atalhos.Count -eq 0 -and -not (Test-Path $programa) -and -not ($ApagarDados -and (Test-Path $PASTA_DADOS))) {
    Escrever-Ok 'nada instalado.'; exit 0
  }
  if ($ApagarDados -and -not $simular -and -not $SemPerguntar) {
    Escrever-Aviso "-ApagarDados apaga o banco (pedidos, ordens, configuração da bancada), as senhas, os logs e os backups em $PASTA_DADOS. Não tem volta."
    $r = Read-Host '   Para confirmar, digite APAGAR'
    if ($r -cne 'APAGAR') { Write-Host '   Cancelado: nada foi removido.'; exit 2 }
    $PSBoundParameters['SemPerguntar'] = $true
  }
  if (-not $simular -and -not (Testar-Admin)) {
    exit (Executar-Elevado $PSCommandPath (Argumentos-De $PSBoundParameters @('Elevado', 'Log', 'WhatIf')) 'desinstalar')
  }
}
if ($Elevado) { Iniciar-Log $Log }

$codigo = 0
try {
  Escrever-Passo '1. Serviços'
  $falhas = Parar-Servicos -comBanco -simular:$simular
  if ($falhas.Count) { throw "não pararam: $($falhas -join ', ')" }
  foreach ($n in ($SERVICOS_APP + $SERVICO_BANCO)) {
    if (-not (Servico-Existe $n)) { continue }
    if ($simular) { Escrever-Simulacao "o serviço $n seria removido"; continue }
    & sc.exe delete $n | Out-Null
    $limite = (Get-Date).AddSeconds(30)
    while ((Servico-Existe $n) -and (Get-Date) -lt $limite) { Start-Sleep -Milliseconds 500 }
    if (Servico-Existe $n) { throw "o serviço $n não saiu (feche o services.msc e rode de novo)" }
    Escrever-Ok "serviço $n removido"
  }

  Escrever-Passo '2. Firewall'
  foreach ($r in @('AUPRO4000-Loja', 'AUPRO4000-MES')) {
    if (-not (Get-NetFirewallRule -Name $r -ErrorAction SilentlyContinue)) { continue }
    if ($simular) { Escrever-Simulacao "a regra $r seria removida"; continue }
    Remove-NetFirewallRule -Name $r
    Escrever-Ok "regra $r removida"
  }

  Escrever-Passo '3. Atalhos na área de trabalho'
  Remover-Atalhos $pastaAtalhos -simular:$simular

  Escrever-Passo "4. Programa ($programa)"
  if (Test-Path $programa) {
    if ($simular) { Escrever-Simulacao "a pasta $programa seria removida" }
    else {
      $aupro = Join-Path $programa 'app\node_modules\@aupro'
      if (Test-Path $aupro) { Get-ChildItem -LiteralPath $aupro -Force | ForEach-Object { cmd /c rmdir "$($_.FullName)" | Out-Null } }
      $dentro = $PSScriptRoot.StartsWith($programa, [StringComparison]::OrdinalIgnoreCase)
      if ($dentro) {
        # este script está dentro da pasta: ela sai alguns segundos depois de ele terminar
        Start-Process cmd -WindowStyle Hidden -ArgumentList "/c timeout /t 5 /nobreak >nul & rmdir /s /q `"$programa`""
        Escrever-Ok "a pasta $programa será removida em alguns segundos"
      } else {
        Remove-Item -LiteralPath $programa -Recurse -Force
        Escrever-Ok "pasta $programa removida"
      }
    }
  } else { Write-Host '   (não existe)' }

  Escrever-Passo "5. Dados ($PASTA_DADOS)"
  if ($ApagarDados) {
    if ($simular) { Escrever-Simulacao "a pasta $PASTA_DADOS seria apagada (banco, configuração, logs, backups)" }
    elseif (Test-Path $PASTA_DADOS) {
      if ($Log) { try { Stop-Transcript | Out-Null } catch { }; $Log = '' }   # o log também está lá
      Remove-Item -LiteralPath $PASTA_DADOS -Recurse -Force
      Escrever-Ok "pasta $PASTA_DADOS apagada"
    }
  } else {
    Escrever-Ok "mantidos (banco, configuração, logs e backups). Instalar de novo reaproveita; para apagar: desinstalar.bat -ApagarDados"
  }
} catch {
  Escrever-Erro $_.Exception.Message
  $codigo = 1
}
if ($Elevado) { Terminar-Log $Log $codigo }
exit $codigo
