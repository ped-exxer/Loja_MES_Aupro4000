# Funções e nomes comuns aos scripts da AUPRO4000 (instalar, parar, desinstalar, backup, abrir). Carregado com
# ". (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')". Não faz nada sozinho.

$PASTA_PROGRAMA_PADRAO = Join-Path $env:ProgramFiles 'AUPRO4000'
$PASTA_DADOS = Join-Path $env:ProgramData 'AUPRO4000'
$PASTA_LOGS = Join-Path $PASTA_DADOS 'logs'
$PASTA_BACKUP = Join-Path $PASTA_DADOS 'backup'
$PASTA_MARIADB = Join-Path $PASTA_DADOS 'mariadb'
$ARQUIVO_CONFIG = Join-Path $PASTA_DADOS 'config\aupro4000.env'      # senhas: só administradores
$ARQUIVO_INSTALACAO = Join-Path $PASTA_DADOS 'instalacao.json'       # portas e pastas: todos leem (abrir.bat)
$SERVICO_BANCO = 'AUPRO4000-MariaDB'
$SERVICO_GATEWAY = 'AUPRO4000-Gateway'
$SERVICO_MES = 'AUPRO4000-MES'
$SERVICO_LOJA = 'AUPRO4000-Loja'
$SERVICOS_APP = @($SERVICO_LOJA, $SERVICO_MES, $SERVICO_GATEWAY)      # ordem de parar
$PROJETO_COMPOSE = 'aupro4000'
# Nome antigo do projeto Compose (até a v1.0.1): contêineres que ainda estejam com ele são parados/migrados também.
# O volume do banco continua com o nome antigo (fixo no docker-compose.yml), para não perder os dados.
$PROJETO_COMPOSE_ANTIGO = 'loja-mes-aupro4000'
$VOLUME_BANCO_DOCKER = 'loja-mes-aupro4000_dados-banco'
# Supervisório BlueplantX (Altus) e atalhos da área de trabalho
$PASTA_BLUEPLANT = 'C:\Program Files\Altus\BlueplantX'
$PASTA_BLUEPLANT_BP = Join-Path $PASTA_BLUEPLANT 'bp-10'
# Pasta pública do BlueplantX (MachineSettings, Solutions, TraceLogs): <Documentos Públicos>\Blueplant, detectada
# (a que tem MachineSettings; normalmente C:\Users\Public\Documents\Blueplant).
function Obter-PastaDocBlueplant {
  $base = [Environment]::GetFolderPath('CommonDocuments')
  if (-not $base) { $base = 'C:\Users\Public\Documents' }
  foreach ($n in 'Blueplant', 'BlueplantX', 'FrameworX') {
    $p = Join-Path $base $n
    if (Test-Path -LiteralPath (Join-Path $p 'MachineSettings')) { return $p }
  }
  return (Join-Path $base 'Blueplant')
}
$PASTA_DOC_BLUEPLANT = Obter-PastaDocBlueplant
$PASTA_APOIO_SUPERVISORIO = Join-Path $PASTA_DOC_BLUEPLANT 'AUPRO4000'   # abrir-supervisorio.ps1 e solucao.txt (atalhos)
$SERVICO_SUPERVISORIO = 'TStartup-AUPRO4000_Supervisorio'
$ARQUIVO_SOLUCAO_SUPERVISORIO = Join-Path $PASTA_DOC_BLUEPLANT 'Solutions\AUPRO4000_Supervisorio.dbsln'

# Pastas onde o Solution Center do BlueplantX procura soluções: MachineSettings\SearchPaths.txt, uma por linha
# ("<pasta>\,True,True"). Garante que $pasta está na lista (sem ela, a solução não aparece no Solution Center; o
# Runtime sobe mesmo assim, pelo caminho completo). Devolve $true se a pasta já estava ou foi incluída.
function Registrar-PastaSolucoesBlueplant($pasta, [switch]$simular) {
  $arquivo = Join-Path $PASTA_DOC_BLUEPLANT 'MachineSettings\SearchPaths.txt'
  $pastaN = $pasta.TrimEnd('\') + '\'
  $linhas = @()
  if (Test-Path -LiteralPath $arquivo) { $linhas = @(Get-Content -LiteralPath $arquivo | Where-Object { $_.Trim() }) }
  foreach ($l in $linhas) { if ((($l -split ',')[0]).TrimEnd('\') -ieq $pasta.TrimEnd('\')) { return $true } }
  if ($simular) { Escrever-Simulacao "incluiria $pastaN nas pastas de soluções do BlueplantX ($arquivo)"; return $true }
  if ($linhas.Count -eq 0) {
    # arquivo novo: mantém também as pastas padrão do usuário (as que o BlueplantX criaria)
    $docs = [Environment]::GetFolderPath('MyDocuments')
    if (-not $docs -and $env:USERPROFILE) { $docs = Join-Path $env:USERPROFILE 'Documents' }
    if ($docs) { $linhas = @("$docs\Blueplant\Solutions\,True,True", "$docs\Blueplant\Demos\,True,False") }
  }
  $linhas += "$pastaN,True,True"
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $arquivo) | Out-Null
  [IO.File]::WriteAllLines($arquivo, [string[]]$linhas)
  return $true
}
$ATALHO_LOJA = 'AUPRO4000 Loja.url'
$ATALHO_MES = 'AUPRO4000 MES.url'
$ATALHO_SUPERVISORIO = 'AUPRO4000 Supervisório.lnk'

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Simulacao($texto) { Write-Host "   simulação: $texto" -ForegroundColor DarkCyan }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

function Testar-Admin {
  $id = [Security.Principal.WindowsIdentity]::GetCurrent()
  return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Lista de argumentos para chamar um script de novo (na janela elevada) com os mesmos parâmetros.
function Argumentos-De($parametros, [string[]]$ignorar = @()) {
  $lista = @()
  foreach ($k in $parametros.Keys) {
    if ($ignorar -contains $k) { continue }
    $v = $parametros[$k]
    if ($v -is [System.Management.Automation.SwitchParameter]) { if ($v.IsPresent) { $lista += "-$k" } }
    elseif ($v -is [bool]) { if ($v) { $lista += "-$k" } }
    else { $lista += "-$k"; $lista += "`"$v`"" }
  }
  return $lista
}

# Roda o script de novo como administrador (uma janela do Windows pede a permissão, uma vez). A janela elevada fica
# minimizada; o que ela escreve aparece aqui, pelo log em C:\ProgramData\AUPRO4000\logs. Devolve o código de saída.
function Executar-Elevado($script, [string[]]$argumentos, $nome) {
  New-Item -ItemType Directory -Force -Path $PASTA_LOGS | Out-Null
  $log = Join-Path $PASTA_LOGS ("{0}-{1}.log" -f $nome, (Get-Date -Format 'yyyyMMdd-HHmmss'))
  $lista = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$script`"") + $argumentos + @('-Elevado', '-Log', "`"$log`"")
  Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
  try {
    $p = Start-Process powershell -Verb RunAs -PassThru -WindowStyle Minimized -ArgumentList $lista
  } catch {
    Escrever-Erro 'a permissão de administrador foi negada (nada foi feito).'
    return 1
  }
  $null = $p.Handle
  # o log é uma transcrição do PowerShell: cabeçalho entre as duas primeiras linhas de asteriscos, rodapé na terceira
  $lidos = 0; $asteriscos = 0
  while ($true) {
    $saiu = $p.HasExited
    if (Test-Path -LiteralPath $log) {
      try {
        $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
        $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8, $true)
        $linhas = $sr.ReadToEnd() -split "`r?`n"
        $sr.Close()
        # a última linha pode estar pela metade: só mostra as completas (ou tudo, quando o processo terminou)
        $ate = if ($saiu) { $linhas.Count } else { $linhas.Count - 1 }
        for ($i = $lidos; $i -lt $ate; $i++) {
          $l = $linhas[$i]
          if ($l -match '^\*{10,}') { $asteriscos++; continue }
          if ($asteriscos -ne 2 -or $l -match '^(Transcrição iniciada|Transcript started)') { continue }
          $cor = switch -Regex ($l) { '^== ' { 'Cyan' } '^\s+OK:' { 'Green' } '^\s+ATENÇÃO:' { 'Yellow' } '^\s+ERRO:' { 'Red' } '^\s+simulação:' { 'DarkCyan' } default { '' } }
          if ($cor) { Write-Host $l -ForegroundColor $cor } else { Write-Host $l }
        }
        if ($ate -gt $lidos) { $lidos = $ate }
      } catch { }
    }
    if ($saiu) { break }
    Start-Sleep -Milliseconds 400
  }
  $arquivoCodigo = "$log.codigo"
  if (Test-Path -LiteralPath $arquivoCodigo) {
    $codigo = [int](Get-Content -LiteralPath $arquivoCodigo -TotalCount 1)
    Remove-Item -LiteralPath $arquivoCodigo -Force -ErrorAction SilentlyContinue
    return $codigo
  }
  if ($null -ne $p.ExitCode) { return $p.ExitCode }
  return 1
}

# Na janela elevada: grava o que aparece na tela no log (lido pela janela de quem chamou).
function Iniciar-Log($log) { if ($log) { Start-Transcript -Path $log -Force | Out-Null } }
function Terminar-Log($log, $codigo) {
  if ($log) {
    try { Stop-Transcript | Out-Null } catch { }
    Set-Content -LiteralPath "$log.codigo" -Value $codigo -Encoding ASCII
  }
  exit $codigo
}

# Arquivo KEY=VALOR (o .env e o config da instalação). Devolve um hashtable ordenado.
function Ler-Env($caminho) {
  $valores = [ordered]@{}
  # a configuração da instalação só é lida por administradores: sem permissão, devolve só __ilegivel
  try { $existe = Test-Path -LiteralPath $caminho -ErrorAction Stop } catch { $valores['__ilegivel'] = '1'; return $valores }
  if ($existe) {
    try { $conteudo = Get-Content -LiteralPath $caminho -ErrorAction Stop } catch { $valores['__ilegivel'] = '1'; return $valores }
    foreach ($linha in $conteudo) {
      if ($linha -match "^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*[`"']?([^`"'#]*?)[`"']?\s*(#.*)?$") { $valores[$Matches[1]] = $Matches[2] }
    }
  }
  return $valores
}

function Ler-Instalacao {
  if (Test-Path -LiteralPath $ARQUIVO_INSTALACAO) {
    try { return Get-Content -LiteralPath $ARQUIVO_INSTALACAO -Raw | ConvertFrom-Json } catch { }
  }
  return $null
}

function Servico-Existe($nome) { return [bool](Get-Service -Name $nome -ErrorAction SilentlyContinue) }
function Instalacao-Nativa { return (Servico-Existe $SERVICO_MES) -or (Servico-Existe $SERVICO_LOJA) -or (Servico-Existe $SERVICO_BANCO) }

# Para os serviços na ordem (Loja, MES, gateway e, com $comBanco, o MariaDB). Devolve os que não pararam.
function Parar-Servicos([switch]$comBanco, [switch]$simular) {
  $nomes = $SERVICOS_APP
  if ($comBanco) { $nomes += $SERVICO_BANCO }
  $falhas = @()
  foreach ($n in $nomes) {
    $s = Get-Service -Name $n -ErrorAction SilentlyContinue
    if (-not $s -or $s.Status -eq 'Stopped') { continue }
    if ($simular) { Escrever-Simulacao "o serviço $n seria parado"; continue }
    try {
      Stop-Service -Name $n -Force -ErrorAction Stop
      (Get-Service -Name $n).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(30))
      Escrever-Ok "$n parado"
    } catch {
      Escrever-Erro "$n não parou: $($_.Exception.Message)"
      $falhas += $n
    }
  }
  return $falhas
}

# Firewall: uma regra por sistema, com nome fixo (refazer a instalação atualiza a porta e os perfis, não duplica).
# Perfis Domínio, Privado e Público: a rede Wi-Fi da bancada fica como Pública no Windows (decisão do usuário).
function Liberar-Firewall($portaLoja, $portaMes, [switch]$simular) {
  $regras = @(
    @{ Nome = 'AUPRO4000-Loja'; Titulo = 'AUPRO4000 Loja'; Porta = $portaLoja },
    @{ Nome = 'AUPRO4000-MES'; Titulo = 'AUPRO4000 MES'; Porta = $portaMes }
  )
  foreach ($r in $regras) {
    if ($r.Porta -lt 1 -or $r.Porta -gt 65535) { throw "porta inválida para a regra '$($r.Titulo)': $($r.Porta)" }
    $existente = Get-NetFirewallRule -Name $r.Nome -ErrorAction SilentlyContinue
    if ($simular) {
      if ($existente) { Escrever-Simulacao "a regra '$($r.Titulo)' seria atualizada (TCP $($r.Porta))" }
      else { Escrever-Simulacao "a regra '$($r.Titulo)' seria criada (TCP $($r.Porta))" }
      continue
    }
    if ($existente) {
      Set-NetFirewallRule -Name $r.Nome -NewDisplayName $r.Titulo -Enabled True -Direction Inbound -Action Allow `
        -Profile Domain, Private, Public
      Get-NetFirewallRule -Name $r.Nome | Get-NetFirewallPortFilter | Set-NetFirewallPortFilter -Protocol TCP `
        -LocalPort $r.Porta
      Escrever-Ok "regra '$($r.Titulo)' atualizada (TCP $($r.Porta))"
    } else {
      New-NetFirewallRule -Name $r.Nome -DisplayName $r.Titulo -Description 'Acesso da rede à Loja/MES da AUPRO4000' `
        -Direction Inbound -Action Allow -Protocol TCP -LocalPort $r.Porta -Profile Domain, Private, Public | Out-Null
      Escrever-Ok "regra '$($r.Titulo)' criada (TCP $($r.Porta))"
    }
  }
}

function Mostrar-Enderecos($portaLoja, $portaMes) {
  $ips = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object {
      $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and
      $_.InterfaceAlias -notmatch 'vEthernet|WSL|Docker|Loopback|VirtualBox|VMware'
    } | Sort-Object InterfaceAlias)
  Write-Host "   Neste PC:      Loja http://localhost:$portaLoja    MES http://localhost:$portaMes"
  foreach ($ip in $ips) {
    Write-Host ("   Na rede:       Loja http://{0}:{1}    MES http://{0}:{2}    ({3})" -f $ip.IPAddress, $portaLoja, $portaMes, $ip.InterfaceAlias)
  }
  if (-not $ips) { Write-Host '   (nenhum IP de rede encontrado)' }
}

function Esperar-Http($nome, $url, $minutos = 3) {
  $limite = (Get-Date).AddMinutes($minutos)
  while ($true) {
    try {
      $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
      if ($r.StatusCode -eq 200) { Escrever-Ok "$nome responde ($url)"; return $true }
    } catch { }
    if ((Get-Date) -gt $limite) { Escrever-Erro "$nome não respondeu em $url"; return $false }
    Start-Sleep -Seconds 2
  }
}

function BlueplantX-Instalado { return (Test-Path -LiteralPath (Join-Path $PASTA_BLUEPLANT_BP 'TRichClient.exe')) }

# Atalhos na área de trabalho ($pasta): Loja e MES (.url, abrem no navegador padrão) e Supervisório (.lnk, abre as
# telas do BlueplantX pelo $abrirSupervisorio). Sem URL ou sem script, aquele atalho não é criado (e um antigo sai).
# Ícones de $pastaIcones (loja.ico, mes.ico, supervisorio.ico), se existirem. Rodar de novo recria (não duplica).
function Criar-Atalhos($pasta, $pastaIcones, $urlLoja, $urlMes, $abrirSupervisorio, [switch]$simular) {
  $atalhos = @(
    @{ Nome = $ATALHO_LOJA; Url = $urlLoja; Icone = 'loja.ico' },
    @{ Nome = $ATALHO_MES; Url = $urlMes; Icone = 'mes.ico' },
    @{ Nome = $ATALHO_SUPERVISORIO; Script = $abrirSupervisorio; Icone = 'supervisorio.ico' }
  )
  if (-not $simular) { New-Item -ItemType Directory -Force -Path $pasta | Out-Null }
  foreach ($a in $atalhos) {
    $caminho = Join-Path $pasta $a.Nome
    $titulo = $a.Nome -replace '\.(url|lnk)$', ''
    $icone = if ($pastaIcones) { Join-Path $pastaIcones $a.Icone } else { '' }
    $temIcone = $icone -and (Test-Path -LiteralPath $icone)
    $destino = if ($a.Contains('Url')) { $a.Url } else { $a.Script }
    if (-not $destino) {
      if (Test-Path -LiteralPath $caminho) {
        if ($simular) { Escrever-Simulacao "o atalho '$titulo' seria removido" } else { Remove-Item -LiteralPath $caminho -Force }
      }
      continue
    }
    if ($simular) { Escrever-Simulacao "atalho '$titulo' em $pasta -> $destino$(if ($temIcone) { " (ícone $icone)" })"; continue }
    if ($a.Contains('Url')) {
      $linhas = @('[InternetShortcut]', "URL=$destino")
      if ($temIcone) { $linhas += "IconFile=$icone"; $linhas += 'IconIndex=0' }
      # .url é um INI em ANSI (o Windows não lê UTF-8 nele)
      [IO.File]::WriteAllLines($caminho, [string[]]$linhas, [Text.Encoding]::Default)
    } else {
      $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
      $w = New-Object -ComObject WScript.Shell
      $l = $w.CreateShortcut($caminho)
      $l.TargetPath = $ps
      $l.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$destino`""
      $l.WorkingDirectory = Split-Path -Parent $destino
      $l.Description = 'Abre as telas do supervisório BlueplantX da AUPRO4000'
      $l.WindowStyle = 7
      if ($temIcone) { $l.IconLocation = "$icone,0" }
      $l.Save()
    }
    Escrever-Ok "atalho '$titulo' -> $destino"
  }
}

function Remover-Atalhos($pasta, [switch]$simular) {
  foreach ($nome in @($ATALHO_LOJA, $ATALHO_MES, $ATALHO_SUPERVISORIO)) {
    $caminho = Join-Path $pasta $nome
    if (-not (Test-Path -LiteralPath $caminho)) { continue }
    if ($simular) { Escrever-Simulacao "o atalho $caminho seria removido"; continue }
    Remove-Item -LiteralPath $caminho -Force
    Escrever-Ok "atalho removido: $caminho"
  }
}

# Processo que escuta numa porta TCP (ou $null).
function Dono-Da-Porta($porta) {
  $c = Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $c) { return $null }
  $p = Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue
  return [pscustomobject]@{ Pid = $c.OwningProcess; Nome = $(if ($p) { $p.ProcessName } else { '?' }) }
}
