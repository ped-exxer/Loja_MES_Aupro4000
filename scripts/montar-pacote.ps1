# Monta o pacote offline da AUPRO4000 para instalar sem Docker e sem internet (no PC de desenvolvimento, com internet
# só na primeira vez).
#   1. baixa (uma vez, guardado em dist\downloads) o Node 24 portátil, o MariaDB LTS (ZIP) e o WinSW, e confere o
#      SHA-256 de cada um (Node: SHASUMS256.txt do nodejs.org e assinatura do node.exe; MariaDB e WinSW: valores
#      fixados abaixo, os publicados pelo mariadb.org e pelo GitHub); e os instaladores x64 do .NET 10 que o Runtime
#      do supervisório BlueplantX precisa (Windows Desktop Runtime, que inclui o .NET Runtime, e ASP.NET Core
#      Runtime), na versão 10.0.x mais recente do releases.json oficial da Microsoft, conferindo o SHA-512 publicado
#      nele e a assinatura digital (vão em runtime\dotnet-instaladores; o instalar.bat instala o que faltar)
#   2. npm ci e build das duas telas (Vite)
#   3. copia só o necessário para dist\pacote\AUPRO4000-<nome> (back-end .ts sem os testes, telas compiladas,
#      dependências de produção, Node, MariaDB sem os arquivos de desenvolvimento, WinSW, scripts, supervisório,
#      ícones dos atalhos) e grava VERSAO.txt (versão, data e commit)
#   4. gera dist\AUPRO4000-instalador-<nome>.zip e mostra o tamanho
#   5. só depois do zip novo pronto: apaga de dist\ os zips e as pastas dist\pacote\AUPRO4000-* anteriores (fica só o
#      pacote mais novo; o cache dist\downloads é mantido)
# <nome> = v<versão>-<data>-<commit>, com "-modificado" se houver mudança não commitada. A versão (x.y.z) vem do
# campo "version" do package.json da raiz: é a fonte única da versão do produto.
# Nada disso vai para o git (dist\ está no .gitignore).
#
# Parâmetros:
#   -Versao <x.y.z>   usa esta versão em vez da do package.json (só para testes; o normal é subir a do package.json)
#   -SemBuild         não roda o npm ci nem o build (usa o node_modules e os web\dist que já existem)
#   -SoBaixar         só baixa e confere os binários
#
# Códigos de saída: 0 pacote gerado; 1 erro (download, checksum, build, cópia).
[CmdletBinding()]
param(
  [string]$Versao = '',
  [switch]$SemBuild,
  [switch]$SoBaixar
)

$ErrorActionPreference = 'Stop'
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'   # o bsdtar do Windows (o do Git não entende C:\)
$ProgressPreference = 'SilentlyContinue'   # o Invoke-WebRequest do PowerShell 5.1 fica muito lento com a barra
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

# Versões fixadas. Para atualizar: troque a versão e o SHA-256 (MariaDB: downloads.mariadb.org/rest-api/mariadb/<versão>/;
# WinSW: campo "digest" do arquivo em api.github.com/repos/winsw/winsw/releases). O do Node vem do SHASUMS256.txt.
$NODE_VERSAO = '24.23.0'
$MARIADB_VERSAO = '12.3.4'
$MARIADB_SHA256 = '178020ae8ff7d0caf77b5a3ad7e33e574e13001352d31b02503f97224e4b1f77'
$WINSW_VERSAO = '2.14.2'
$WINSW_SHA256 = '77bc980a0ad882ada588d7682ad4281fcdf4a540e6dd599e35d3a28d1f622448'
# .NET 10 (supervisório): versão mais recente do canal 10.0, com o SHA-512 do metadado oficial (guardado em
# dist\downloads; sem internet, vale a cópia guardada)
$DOTNET_CANAL = '10.0'
$DOTNET_METADADOS = "https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/$DOTNET_CANAL/releases.json"

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

function Hash-Arquivo($caminho, $algoritmo = 'SHA256') { return (Get-FileHash -LiteralPath $caminho -Algorithm $algoritmo).Hash.ToLowerInvariant() }

# Baixa $url para $destino (se ainda não estiver lá com o hash certo) e confere o hash (SHA-256 ou SHA-512).
function Baixar($url, $destino, $hash, $algoritmo = 'SHA256') {
  $hash = $hash.ToLowerInvariant()
  $nomeAlg = $algoritmo -replace '^SHA', 'SHA-'
  if ((Test-Path -LiteralPath $destino) -and (Hash-Arquivo $destino $algoritmo) -eq $hash) {
    Escrever-Ok "$(Split-Path -Leaf $destino) (já baixado, $nomeAlg conferido)"
    return
  }
  Write-Host "   baixando $url"
  $temporario = "$destino.baixando"
  Invoke-WebRequest -Uri $url -OutFile $temporario -UseBasicParsing
  $obtido = Hash-Arquivo $temporario $algoritmo
  if ($obtido -ne $hash) {
    Remove-Item -LiteralPath $temporario -Force
    throw "$nomeAlg não confere para $url (esperado $hash, obtido $obtido)"
  }
  Move-Item -LiteralPath $temporario -Destination $destino -Force
  Escrever-Ok "$(Split-Path -Leaf $destino) baixado ($nomeAlg conferido)"
}

function Rodar($exe, [string[]]$argumentos, $pasta = $raiz) {
  Push-Location $pasta
  try {
    $ErrorActionPreference = 'Continue'
    & $exe @argumentos
    $codigo = $LASTEXITCODE
  } finally { $ErrorActionPreference = 'Stop'; Pop-Location }
  if ($codigo -ne 0) { throw "$exe $($argumentos -join ' ') terminou com código $codigo" }
}

# Cópia com o robocopy (rápido, mostra só erro). Códigos 0 a 7 são sucesso.
function Copiar-Pasta($origem, $destino, [string[]]$excluirArquivos = @(), [string[]]$excluirPastas = @()) {
  $argumentos = @($origem, $destino, '/E', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/R:1', '/W:1')
  if ($excluirArquivos.Count) { $argumentos += '/XF'; $argumentos += $excluirArquivos }
  if ($excluirPastas.Count) { $argumentos += '/XD'; $argumentos += $excluirPastas }
  & robocopy @argumentos | Out-Null
  if ($LASTEXITCODE -ge 8) { throw "robocopy $origem -> $destino falhou (código $LASTEXITCODE)" }
}

try {
  Write-Host 'AUPRO4000: montando o pacote de instalação offline' -ForegroundColor White
  $dist = Join-Path $raiz 'dist'
  $downloads = Join-Path $dist 'downloads'
  New-Item -ItemType Directory -Force -Path $downloads | Out-Null

  # ---------------------------------------------------------------------------------------------------------
  Escrever-Passo "1. Binários (Node $NODE_VERSAO, MariaDB $MARIADB_VERSAO, WinSW $WINSW_VERSAO, .NET $DOTNET_CANAL)"
  $nomeNode = "node-v$NODE_VERSAO-win-x64"
  $somas = Join-Path $downloads "node-v$NODE_VERSAO-SHASUMS256.txt"
  if (-not (Test-Path -LiteralPath $somas)) {
    Invoke-WebRequest -Uri "https://nodejs.org/dist/v$NODE_VERSAO/SHASUMS256.txt" -OutFile $somas -UseBasicParsing
  }
  $linhaNode = Get-Content -LiteralPath $somas | Where-Object { $_ -match "\s$nomeNode\.zip$" } | Select-Object -First 1
  if (-not $linhaNode) { throw "o SHASUMS256.txt do Node $NODE_VERSAO não tem $nomeNode.zip" }
  $zipNode = Join-Path $downloads "$nomeNode.zip"
  Baixar "https://nodejs.org/dist/v$NODE_VERSAO/$nomeNode.zip" $zipNode ($linhaNode -split '\s+')[0]

  $nomeMariadb = "mariadb-$MARIADB_VERSAO-winx64"
  $zipMariadb = Join-Path $downloads "$nomeMariadb.zip"
  Baixar "https://downloads.mariadb.org/rest-api/mariadb/$MARIADB_VERSAO/$nomeMariadb.zip" $zipMariadb $MARIADB_SHA256

  $exeWinsw = Join-Path $downloads "WinSW-x64-$WINSW_VERSAO.exe"
  Baixar "https://github.com/winsw/winsw/releases/download/v$WINSW_VERSAO/WinSW-x64.exe" $exeWinsw $WINSW_SHA256

  # Extrai uma vez (pastas de cache ao lado do zip)
  foreach ($z in @(@{ Zip = $zipNode; Pasta = (Join-Path $downloads $nomeNode) }, @{ Zip = $zipMariadb; Pasta = (Join-Path $downloads $nomeMariadb) })) {
    if (-not (Test-Path -LiteralPath $z.Pasta)) {
      Write-Host "   extraindo $(Split-Path -Leaf $z.Zip)"
      $temp = "$($z.Pasta).extraindo"
      if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
      New-Item -ItemType Directory -Path $temp | Out-Null
      Rodar $tar @('-xf', $z.Zip, '-C', $temp)
      Move-Item -LiteralPath (Join-Path $temp (Split-Path -Leaf $z.Pasta)) -Destination $z.Pasta
      Remove-Item -LiteralPath $temp -Recurse -Force
    }
  }
  $nodeExe = Join-Path $downloads "$nomeNode\node.exe"
  $assinatura = Get-AuthenticodeSignature -LiteralPath $nodeExe
  if ($assinatura.Status -ne 'Valid') { throw "a assinatura digital do node.exe não é válida ($($assinatura.Status))" }
  Escrever-Ok "node.exe assinado por: $($assinatura.SignerCertificate.Subject -replace ',.*$','')"

  # .NET 10 para o Runtime do BlueplantX: Windows Desktop Runtime (traz o Microsoft.NETCore.App) e ASP.NET Core
  # Runtime, x64, da versão mais recente do canal (metadado oficial; sem internet, a cópia guardada)
  $metadados = Join-Path $downloads "dotnet-$DOTNET_CANAL-releases.json"
  try {
    Invoke-WebRequest -Uri $DOTNET_METADADOS -OutFile "$metadados.baixando" -UseBasicParsing
    Move-Item -LiteralPath "$metadados.baixando" -Destination $metadados -Force
  } catch {
    if (-not (Test-Path -LiteralPath $metadados)) { throw "não consegui baixar $DOTNET_METADADOS ($($_.Exception.Message))" }
    Write-Host "   (sem acesso ao releases.json do .NET: usando a cópia guardada em $metadados)" -ForegroundColor Yellow
  }
  $rel = Get-Content -LiteralPath $metadados -Raw -Encoding UTF8 | ConvertFrom-Json
  $DOTNET_VERSAO = "$($rel.'latest-release')"
  $lancamento = @($rel.releases | Where-Object { $_.'release-version' -eq $DOTNET_VERSAO })[0]
  if (-not $lancamento) { throw "o releases.json do .NET $DOTNET_CANAL não tem a versão $DOTNET_VERSAO" }
  $instaladoresDotnet = @()
  foreach ($d in @(@{ Parte = 'windowsdesktop'; Arquivo = 'windowsdesktop-runtime-win-x64.exe'; Nome = 'Windows Desktop Runtime' },
      @{ Parte = 'aspnetcore-runtime'; Arquivo = 'aspnetcore-runtime-win-x64.exe'; Nome = 'ASP.NET Core Runtime' })) {
    $parte = $lancamento.($d.Parte)
    $f = @($parte.files | Where-Object { $_.name -eq $d.Arquivo })[0]
    if (-not $f -or -not $f.url -or -not $f.hash) { throw "o releases.json do .NET $DOTNET_VERSAO não tem $($d.Arquivo) (com url e hash)" }
    $destinoDotnet = Join-Path $downloads (Split-Path -Leaf ([Uri]$f.url).AbsolutePath)
    Baixar $f.url $destinoDotnet $f.hash 'SHA512'
    $assinatura = Get-AuthenticodeSignature -LiteralPath $destinoDotnet
    if ($assinatura.Status -ne 'Valid' -or $assinatura.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') {
      throw "a assinatura digital de $(Split-Path -Leaf $destinoDotnet) não é válida da Microsoft ($($assinatura.Status))"
    }
    $instaladoresDotnet += [pscustomobject]@{ Nome = $d.Nome; Versao = "$($parte.version)"; Arquivo = $destinoDotnet; Sha512 = $f.hash.ToLowerInvariant() }
    Escrever-Ok "$($d.Nome) $($parte.version) x64 (SHA-512 do releases.json e assinatura da Microsoft conferidos)"
  }
  if ($SoBaixar) { exit 0 }

  # ---------------------------------------------------------------------------------------------------------
  Escrever-Passo '2. Dependências e build das telas'
  if ($SemBuild) {
    Write-Host '   Pulado (-SemBuild).'
  } else {
    Rodar 'npm.cmd' @('ci', '--no-audit', '--no-fund')
    Rodar 'npm.cmd' @('run', 'build')
  }
  foreach ($s in @('loja', 'mes')) {
    if (-not (Test-Path -LiteralPath "apps\$s\web\dist\index.html")) { throw "falta o build da tela: apps\$s\web\dist (rode sem -SemBuild)" }
  }
  Escrever-Ok 'telas compiladas (apps\loja\web\dist, apps\mes\web\dist)'

  # ---------------------------------------------------------------------------------------------------------
  if (-not $Versao) { $Versao = "$((Get-Content -LiteralPath (Join-Path $raiz 'package.json') -Raw -Encoding UTF8 | ConvertFrom-Json).version)" }
  $Versao = $Versao.Trim().TrimStart('v')
  if ($Versao -notmatch '^\d+\.\d+\.\d+$') { throw "versão inválida: '$Versao' (use x.y.z no campo ""version"" do package.json)" }
  $ErrorActionPreference = 'Continue'
  $commit = "$(git rev-parse --short HEAD 2>$null)".Trim()
  $commitCompleto = "$(git rev-parse HEAD 2>$null)".Trim()
  $sujo = (git status --porcelain --untracked-files=no 2>$null | Where-Object { $_ }) -ne $null
  $ErrorActionPreference = 'Stop'
  $data = (Get-Date -Format 'yyyy.MM.dd')
  $Nome = "v$Versao-$data"
  if ($commit) { $Nome += "-$commit" }
  if ($sujo) { $Nome += '-modificado' }
  $textoVersao = "AUPRO4000 v$Versao ($data, $(if ($commit) { $commit } else { 'sem commit' })$(if ($sujo) { ', modificado' }))"
  Escrever-Passo "3. Pacote AUPRO4000-$Nome"
  $pacotes = Join-Path $dist 'pacote'
  $pasta = Join-Path $pacotes "AUPRO4000-$Nome"
  if (Test-Path -LiteralPath $pasta) {
    # junções do node_modules\@aupro: apagar o link, não o destino
    Get-ChildItem -LiteralPath $pasta -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue |
      ForEach-Object { cmd /c rmdir "$($_.FullName)" | Out-Null }
    Remove-Item -LiteralPath $pasta -Recurse -Force
  }
  New-Item -ItemType Directory -Force -Path $pasta | Out-Null
  $app = Join-Path $pasta 'app'

  # aplicação: package.json de cada workspace, back-end .ts (sem testes), telas compiladas, script do banco
  Copy-Item 'package.json', 'package-lock.json' -Destination (New-Item -ItemType Directory -Force -Path $app)
  $testes = @('*.test.ts')
  foreach ($p in @('dominio', 'contrato-clp', 'servidor', 'interface')) {
    Copiar-Pasta "packages\$p" (Join-Path $app "packages\$p") $testes @('node_modules')
  }
  foreach ($s in @('loja', 'mes')) {
    Copy-Item "apps\$s\package.json" -Destination (New-Item -ItemType Directory -Force -Path (Join-Path $app "apps\$s"))
    Copiar-Pasta "apps\$s\api" (Join-Path $app "apps\$s\api") $testes
    Copiar-Pasta "apps\$s\web\dist" (Join-Path $app "apps\$s\web\dist")
  }
  Copy-Item 'apps\gateway\package.json' -Destination (New-Item -ItemType Directory -Force -Path (Join-Path $app 'apps\gateway'))
  Copiar-Pasta 'apps\gateway\src' (Join-Path $app 'apps\gateway\src') $testes @('teste')
  Copiar-Pasta 'docker\banco' (Join-Path $app 'docker\banco')

  Write-Host '   npm ci --omit=dev (dependências de produção)'
  Rodar 'npm.cmd' @('ci', '--omit=dev', '--ignore-scripts', '--no-audit', '--no-fund') $app
  # Os workspaces (@aupro/*) viram junções no node_modules. Elas não vão no zip: o instalador as recria apontando
  # para app\packages e app\apps (o Node só tira os tipos de .ts fora do node_modules, pelo caminho real).
  Get-ChildItem -LiteralPath (Join-Path $app 'node_modules\@aupro') -Force | ForEach-Object { cmd /c rmdir "$($_.FullName)" | Out-Null }
  Remove-Item -LiteralPath (Join-Path $app 'node_modules\@aupro') -Force
  Remove-Item -LiteralPath (Join-Path $app 'node_modules\.package-lock.json') -Force -ErrorAction SilentlyContinue
  Escrever-Ok 'aplicação copiada'

  # runtime: Node (só o node.exe), MariaDB (sem cabeçalhos, bibliotecas de compilação, testes, símbolos e as ferramentas
  # que a instalação não usa: backup físico, aria/myisam, RocksDB, slap, import, binlog), WinSW
  $runtime = Join-Path $pasta 'runtime'
  $rNode = New-Item -ItemType Directory -Force -Path (Join-Path $runtime 'node')
  Copy-Item $nodeExe, (Join-Path $downloads "$nomeNode\LICENSE") -Destination $rNode
  Copiar-Pasta (Join-Path $downloads $nomeMariadb) (Join-Path $runtime 'mariadb') @('*.pdb', '*.lib', '*.pl', 'mariabackup.exe', 'mariadb-backup.exe', 'mbstream.exe', '*ldb.exe', 'sst_dump.exe',
    'myrocks_hotbackup', 'aria_*.exe', 'myisam*.exe', '*slap.exe', '*import.exe', '*binlog.exe', '*upgrade_wizard.exe', '*upgrade-wizard.exe') @('include', 'mysql-test', 'mariadb-test', 'sql-bench', 'data')
  $rWinsw = New-Item -ItemType Directory -Force -Path (Join-Path $runtime 'winsw')
  Copy-Item $exeWinsw -Destination (Join-Path $rWinsw 'WinSW-x64.exe')
  # instaladores do .NET 10 (o instalar.bat instala o que faltar, antes do supervisório) e os SHA-512 deles
  $rDotnet = New-Item -ItemType Directory -Force -Path (Join-Path $runtime 'dotnet-instaladores')
  $somasDotnet = @()
  foreach ($i in $instaladoresDotnet) {
    Copy-Item -LiteralPath $i.Arquivo -Destination $rDotnet
    $somasDotnet += "$($i.Sha512)  $(Split-Path -Leaf $i.Arquivo)"
  }
  Set-Content -LiteralPath (Join-Path $rDotnet 'SHA512SUMS.txt') -Value $somasDotnet -Encoding ASCII
  Escrever-Ok "runtime copiado (Node, MariaDB, WinSW, instaladores do .NET $DOTNET_VERSAO)"

  # instalador, supervisório, ícones, manuais
  New-Item -ItemType Directory -Force -Path (Join-Path $pasta 'scripts') | Out-Null
  foreach ($arquivo in @('aupro4000-comum.ps1', 'instalar.ps1', 'parar.ps1', 'desinstalar.ps1', 'abrir.ps1', 'backup.ps1',
      'instalar-supervisorio.ps1', 'parar-supervisorio.ps1', 'abrir-supervisorio.ps1', 'configurar-mcp-blueplant.ps1')) {
    Copy-Item "scripts\$arquivo" -Destination (Join-Path $pasta 'scripts')
  }
  foreach ($bat in @('instalar.bat', 'parar.bat', 'desinstalar.bat', 'abrir.bat', 'backup.bat', 'instalar-supervisorio.bat',
      'parar-supervisorio.bat', 'abrir-supervisorio.bat', 'configurar-mcp-blueplant.bat')) {
    Copy-Item $bat -Destination $pasta
  }
  Copiar-Pasta 'supervisorio' (Join-Path $pasta 'supervisorio')
  Copiar-Pasta 'icones' (Join-Path $pasta 'icones')   # dos atalhos (gerados por scripts\gerar-icones.ps1)
  Copiar-Pasta 'docs\pdf' (Join-Path $pasta 'manuais')
  # 1ª linha: texto mostrado pelo instalador; o resto, CHAVE=valor (lido pelo instalar.ps1)
  @(
    $textoVersao,
    "versao=$Versao",
    "data=$data",
    "commitCurto=$commit",
    "modificado=$(if ($sujo) { 'sim' } else { 'nao' })",
    "commit=$commitCompleto",
    "montado=$(Get-Date -Format 'yyyy-MM-dd HH:mm')",
    "node=$NODE_VERSAO",
    "mariadb=$MARIADB_VERSAO",
    "winsw=$WINSW_VERSAO",
    "dotnet=$DOTNET_VERSAO"
  ) | Set-Content -LiteralPath (Join-Path $pasta 'VERSAO.txt') -Encoding UTF8
  $tamanhoPasta = (Get-ChildItem -LiteralPath $pasta -Recurse -File | Measure-Object Length -Sum).Sum
  Escrever-Ok ("pasta do pacote: {0:N0} MB ({1})" -f ($tamanhoPasta / 1MB), $pasta)

  # ---------------------------------------------------------------------------------------------------------
  Escrever-Passo '4. Zip'
  $zip = Join-Path $dist "AUPRO4000-instalador-$Nome.zip"
  if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
  Rodar $tar @('-a', '-c', '-f', $zip, '-C', $pacotes, "AUPRO4000-$Nome")
  $tamanho = (Get-Item -LiteralPath $zip).Length
  Escrever-Ok ("{0} ({1:N0} MB)" -f $zip, ($tamanho / 1MB))

  # ---------------------------------------------------------------------------------------------------------
  # Só o pacote mais novo fica em dist\: apaga os zips e as pastas de pacote anteriores (o cache dist\downloads fica)
  Escrever-Passo '5. Limpeza dos pacotes anteriores'
  $removidos = 0
  Get-ChildItem -LiteralPath $dist -File -Filter 'AUPRO4000-instalador-*.zip' | Where-Object { $_.FullName -ne $zip } | ForEach-Object {
    Remove-Item -LiteralPath $_.FullName -Force; Write-Host "   apagado: $($_.Name)"; $removidos++
  }
  Get-ChildItem -LiteralPath $pacotes -Directory -Filter 'AUPRO4000-*' | Where-Object { $_.FullName -ne $pasta } | ForEach-Object {
    # junções do node_modules\@aupro: apagar o link, não o destino
    Get-ChildItem -LiteralPath $_.FullName -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue |
      ForEach-Object { cmd /c rmdir "$($_.FullName)" | Out-Null }
    Remove-Item -LiteralPath $_.FullName -Recurse -Force; Write-Host "   apagado: pacote\$($_.Name)"; $removidos++
  }
  Escrever-Ok $(if ($removidos) { "$removidos item(ns) antigo(s) apagado(s); o cache em dist\downloads foi mantido" } else { 'nada antigo para apagar' })
  Write-Host ''
  Write-Host '   No PC da escola: extraia o zip, entre na pasta e dê dois cliques no instalar.bat.'
  exit 0
} catch {
  Escrever-Erro $_.Exception.Message
  exit 1
}
