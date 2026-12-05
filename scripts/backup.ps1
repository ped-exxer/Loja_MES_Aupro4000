# Backup das bases da Loja e do MES da instalação nativa (chamado pelo backup.bat): exporta loja e mes do MariaDB
# para C:\ProgramData\AUPRO4000\backup\<data-hora>\loja.sql e mes.sql. Pede administrador (a senha do banco fica
# na configuração, que só administradores leem). Restaurar: instalar.bat -Restaurar <pasta>.
#
# Parâmetros:
#   -Pasta <pasta>   onde gravar (padrão: C:\ProgramData\AUPRO4000\backup\<data-hora>)
#   -Elevado, -Log   uso interno
#
# Códigos de saída: 0 backup feito; 1 erro.
param(
  [string]$Pasta = '',
  [switch]$Elevado,
  [string]$Log = ''
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')

if (-not $Elevado) {
  Write-Host 'AUPRO4000: backup das bases da Loja e do MES' -ForegroundColor White
  if (-not (Servico-Existe $SERVICO_BANCO)) {
    Escrever-Erro "o serviço $SERVICO_BANCO não existe (instalação com Docker? veja docs\instalacao.md, Backup)."
    exit 1
  }
  if (-not $Pasta) { $Pasta = Join-Path $PASTA_BACKUP (Get-Date -Format 'yyyy-MM-dd_HHmmss'); $PSBoundParameters['Pasta'] = $Pasta }
  if (-not (Testar-Admin)) {
    exit (Executar-Elevado $PSCommandPath (Argumentos-De $PSBoundParameters @('Elevado', 'Log')) 'backup')
  }
}
if ($Elevado) { Iniciar-Log $Log }
$codigo = 0
try {
  $config = Ler-Env $ARQUIVO_CONFIG
  $instalacao = Ler-Instalacao
  $programa = if ($instalacao -and $instalacao.programa) { $instalacao.programa } else { $PASTA_PROGRAMA_PADRAO }
  $dump = Join-Path $programa 'runtime\mariadb\bin\mariadb-dump.exe'
  if (-not $config['SENHA_BANCO_ROOT']) { throw "sem a senha do banco em $ARQUIVO_CONFIG" }
  if ((Get-Service $SERVICO_BANCO).Status -ne 'Running') { throw "o serviço $SERVICO_BANCO está parado (rode o instalar.bat ou inicie o serviço)" }
  New-Item -ItemType Directory -Force -Path $Pasta | Out-Null
  $env:MYSQL_PWD = $config['SENHA_BANCO_ROOT']
  foreach ($b in @('loja', 'mes')) {
    $arquivo = Join-Path $Pasta "$b.sql"
    $ErrorActionPreference = 'Continue'
    & $dump -uroot --host=127.0.0.1 "-P$($config['PORTA_BANCO'])" --single-transaction --routines --default-character-set=utf8mb4 "--result-file=$arquivo" $b *> $null
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 0 -or -not (Select-String -LiteralPath $arquivo -Pattern '^-- Dump completed' -Quiet)) { throw "a exportação da base $b falhou" }
    Escrever-Ok ("{0} ({1:N0} KB)" -f $arquivo, ((Get-Item $arquivo).Length / 1KB))
  }
  Write-Host "   Restaurar (substitui as bases): instalar.bat -Restaurar `"$Pasta`""
} catch {
  Escrever-Erro $_.Exception.Message
  $codigo = 1
}
if ($Elevado) { Terminar-Log $Log $codigo }
exit $codigo
