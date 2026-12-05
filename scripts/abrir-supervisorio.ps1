# Abre as telas do supervisório BlueplantX da AUPRO4000 (cliente TRichClient).
# Usado pelos atalhos "AUPRO4000 Supervisório" da Inicialização e da área de trabalho (o instalar.bat copia este
# arquivo para <Documentos Públicos>\Blueplant\AUPRO4000) e pelo abrir-supervisorio.bat. Espera o Runtime abrir
# a porta (o serviço pode demorar a subir depois de ligar o PC) e abre o cliente; se o cliente já estiver aberto,
# traz a janela para a frente. Sem o serviço do supervisório (modo sem serviço, por exemplo sem licença de Runtime)
# e sem Runtime no ar, sobe o TStartup (Runtime e telas) neste PC:
#   TStartup.exe /solution:"<caminho completo do .dbsln>" /profile:0      (0 = Production, porta 3101)
# O TStartup chama o "dotnet" (.NET 10) pelo PATH: este script põe a pasta do .NET no PATH e no DOTNET_ROOT antes.
# Só uma cópia roda por vez (as outras saem caladas). O que acontece fica em abrir-supervisorio.log, na mesma pasta
# deste script (ou em %TEMP% se não der para escrever lá); os logs do BlueplantX ficam em <...>\Blueplant\TraceLogs.
#   -Servidor <ip>   Runtime em outro PC (padrão: este, 127.0.0.1)
#   -Porta <n>       padrão 3101 (perfil Production)
#   -Espera <s>      quanto esperar pelo Runtime, em segundos (padrão 180)
#   -Solucao <arq>   caminho do .dbsln (padrão: o do solucao.txt ao lado deste script, gravado pelo instalador;
#                    senão, <Documentos Públicos>\Blueplant\Solutions\AUPRO4000_Supervisorio.dbsln)
param(
  [string]$Servidor = '127.0.0.1',
  [int]$Porta = 3101,
  [int]$Espera = 180,
  [string]$Solucao = ''
)

$ErrorActionPreference = 'Stop'
$pastaBp = 'C:\Program Files\Altus\BlueplantX\bp-10'
$trichclient = Join-Path $pastaBp 'TRichClient.exe'
$tstartup = Join-Path $pastaBp 'net10.0\TStartup.exe'
$servico = 'TStartup-AUPRO4000_Supervisorio'
$nomeArquivoSolucao = 'AUPRO4000_Supervisorio.dbsln'

# Pasta pública do BlueplantX (MachineSettings, Solutions, TraceLogs): <Documentos Públicos>\Blueplant
function Obter-PastaDocBlueplant {
  $base = [Environment]::GetFolderPath('CommonDocuments')
  if (-not $base) { $base = 'C:\Users\Public\Documents' }
  foreach ($n in 'Blueplant', 'BlueplantX', 'FrameworX') {
    $p = Join-Path $base $n
    if (Test-Path -LiteralPath (Join-Path $p 'MachineSettings')) { return $p }
  }
  return (Join-Path $base 'Blueplant')
}
$pastaDocBp = Obter-PastaDocBlueplant
$pastaTraceLogs = Join-Path $pastaDocBp 'TraceLogs'

# --- log -----------------------------------------------------------------------------------------------------
$log = Join-Path $PSScriptRoot 'abrir-supervisorio.log'
try {
  if ((Test-Path -LiteralPath $log) -and (Get-Item -LiteralPath $log).Length -gt 512KB) {
    Move-Item -LiteralPath $log -Destination "$log.anterior" -Force
  }
  [IO.File]::AppendAllText($log, '')
} catch { $log = Join-Path $env:TEMP 'abrir-supervisorio.log' }
function Log($texto) {
  try { [IO.File]::AppendAllText($log, ("{0:yyyy-MM-dd HH:mm:ss} [{1}] {2}`r`n" -f (Get-Date), $PID, $texto)) } catch { }
}

function Mostrar-Erro($texto) {
  Log "ERRO mostrado: $($texto -replace "`r?`n", ' | ')"
  Add-Type -AssemblyName PresentationFramework
  [System.Windows.MessageBox]::Show($texto, 'AUPRO4000 Supervisório', 'OK', 'Warning') | Out-Null
}

function Testar-Porta($ip, $p) {
  $c = New-Object Net.Sockets.TcpClient
  try {
    $t = $c.BeginConnect($ip, $p, $null, $null)
    if (-not $t.AsyncWaitHandle.WaitOne(2000)) { return $false }
    $c.EndConnect($t); return $true
  } catch { return $false } finally { $c.Close() }
}

# Processos do Runtime: TStartup.exe e o TServer (roda como "dotnet ...\TServer.dll").
function Processos-TServer {
  return @(Get-CimInstance Win32_Process -Filter "Name='dotnet.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CommandLine -like '*Altus\BlueplantX*TServer.dll*' })
}

# Pasta do .NET (dotnet.exe) e se tem o .NET 10 (Microsoft.NETCore.App 10.x), que o Runtime do BlueplantX usa.
function Obter-Dotnet {
  $pastas = @()
  try { $pastas += (Get-ItemProperty 'HKLM:\SOFTWARE\dotnet\Setup\InstalledVersions\x64' -ErrorAction Stop).InstallLocation } catch { }
  $pastas += (Join-Path $env:ProgramFiles 'dotnet')
  foreach ($p in $pastas) {
    if ($p -and (Test-Path -LiteralPath (Join-Path $p 'dotnet.exe'))) {
      $net10 = @(Get-ChildItem -LiteralPath (Join-Path $p 'shared\Microsoft.NETCore.App') -Directory -Filter '10.*' -ErrorAction SilentlyContinue)
      return [pscustomobject]@{ Pasta = $p.TrimEnd('\'); Net10 = ($net10.Count -gt 0) }
    }
  }
  return $null
}

# Arquivos de log do BlueplantX mais recentes (desde $desde) e o fim do mais relevante, para o log deste script.
function Registrar-Diagnostico($desde) {
  try {
    Log "diagnóstico: porta ${Servidor}:$Porta $(if (Testar-Porta $Servidor $Porta) {'aberta'} else {'fechada'})"
    foreach ($p in @(Get-Process -Name TStartup, TRichClient -ErrorAction SilentlyContinue)) { Log "  processo $($p.Name) ($($p.Id)) desde $($p.StartTime)" }
    foreach ($p in (Processos-TServer)) { Log "  processo TServer ($($p.ProcessId)): $($p.CommandLine)" }
    if (Test-Path -LiteralPath $pastaTraceLogs) {
      $novos = @(Get-ChildItem -LiteralPath $pastaTraceLogs -Recurse -File -ErrorAction SilentlyContinue |
          Where-Object { $_.LastWriteTime -ge $desde } | Sort-Object LastWriteTime -Descending | Select-Object -First 10)
      if ($novos.Count -eq 0) { Log "  nenhum log novo em $pastaTraceLogs (o TServer não chegou a iniciar)" }
      foreach ($f in $novos) {
        Log "  log BlueplantX: $($f.FullName) ($($f.Length) bytes)"
        if ($f.Name -match 'TStartup|TServer|Exception|Error' -and $f.Length -gt 0) {
          foreach ($linha in @(Get-Content -LiteralPath $f.FullName -Tail 15 -ErrorAction SilentlyContinue)) { Log "    | $linha" }
        }
      }
    }
  } catch { Log "  (falha no diagnóstico: $($_.Exception.Message))" }
}

# --- uma cópia por vez (atalho da Inicialização + início pelo instalador + clique no atalho) --------------------
$mutex = New-Object System.Threading.Mutex($false, 'Local\AUPRO4000-abrir-supervisorio')
$temMutex = $false
try { $temMutex = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $temMutex = $true }
if (-not $temMutex) {
  Log 'outra cópia do abrir-supervisorio já está cuidando da abertura: saindo'
  exit 0
}

try {
  Log "início (usuário $env:USERNAME, servidor ${Servidor}:$Porta)"
  if (-not (Test-Path -LiteralPath $trichclient)) {
    Mostrar-Erro "BlueplantX não encontrado ($trichclient)."
    exit 1
  }
  $aberto = Get-Process -Name TRichClient -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($aberto) {
    # já aberto: traz para a frente
    Log "cliente já aberto ($($aberto.Id)): trazendo para a frente"
    try { (New-Object -ComObject WScript.Shell).AppActivate($aberto.Id) | Out-Null } catch { }
    exit 0
  }

  # solução: parâmetro, solucao.txt do instalador ou o caminho padrão
  if (-not $Solucao) {
    $arqSolucao = Join-Path $PSScriptRoot 'solucao.txt'
    if (Test-Path -LiteralPath $arqSolucao) { $Solucao = (Get-Content -LiteralPath $arqSolucao -TotalCount 1).Trim() }
  }
  if (-not $Solucao) { $Solucao = Join-Path $pastaDocBp "Solutions\$nomeArquivoSolucao" }

  $local = $Servidor -in '127.0.0.1', 'localhost'
  $temServico = [bool](Get-Service -Name $servico -ErrorAction SilentlyContinue)
  $subiu = $false
  $inicio = Get-Date
  $processoStartup = $null
  if ($local -and -not $temServico -and -not (Testar-Porta $Servidor $Porta)) {
    # modo sem serviço e Runtime parado (depois de ligar o PC, ou das ~4 h da avaliação): o TStartup sobe o Runtime
    if (-not (Test-Path -LiteralPath $tstartup)) { Mostrar-Erro "BlueplantX incompleto: não achei $tstartup."; exit 1 }
    if (-not (Test-Path -LiteralPath $Solucao)) {
      Mostrar-Erro ("Não achei a solução do supervisório:`n$Solucao`n`nRode o instalar.bat de novo.`nLog: $log")
      exit 1
    }
    $dotnet = Obter-Dotnet
    if (-not $dotnet) {
      Mostrar-Erro ("O .NET não está instalado neste PC (não achei o dotnet.exe). O Runtime do BlueplantX 10.1 precisa do " +
        ".NET 10 (x64).`n`nRode o instalar.bat do pacote da AUPRO4000 (zip extraído) de novo: ele instala o .NET 10 " +
        "e depois abra o supervisório pelo atalho.`n`nLog: $log")
      exit 1
    }
    if (-not $dotnet.Net10) {
      Mostrar-Erro ("Falta o .NET 10 em $($dotnet.Pasta) (o Runtime do BlueplantX 10.1 precisa dele).`n`nRode o " +
        "instalar.bat do pacote da AUPRO4000 (zip extraído) de novo: ele instala o .NET 10 e depois abra o supervisório " +
        "pelo atalho.`n`nLog: $log")
      exit 1
    }
    # o TStartup chama "dotnet" pelo PATH: sem a pasta do .NET no PATH (ex.: .NET instalado depois do login), o
    # TStartup fica parado e a porta nunca abre
    if (-not (($env:PATH -split ';') | Where-Object { $_.TrimEnd('\') -ieq $dotnet.Pasta })) { $env:PATH = "$($dotnet.Pasta);$env:PATH" }
    $env:DOTNET_ROOT = $dotnet.Pasta

    if (-not (Processos-TServer)) {
      # TStartup parado de uma tentativa anterior, sem TServer: fecha antes de subir de novo
      foreach ($p in @(Get-Process -Name TStartup -ErrorAction SilentlyContinue)) {
        Log "fechando TStartup antigo sem Runtime ($($p.Id), desde $($p.StartTime))"
        try { Stop-Process -Id $p.Id -Force } catch { }
      }
      $argumentos = @("/solution:`"$Solucao`"", '/profile:0')
      Log "subindo o Runtime: `"$tstartup`" $($argumentos -join ' ')   (dotnet: $($dotnet.Pasta))"
      $processoStartup = Start-Process -FilePath $tstartup -ArgumentList $argumentos -WorkingDirectory (Split-Path -Parent $tstartup) -PassThru
      $subiu = $true
    } else {
      Log 'o TServer já está rodando (subindo): só esperando a porta'
    }
  } elseif ($temServico) {
    Log "modo serviço ($servico, $((Get-Service -Name $servico).Status)): esperando a porta"
  }

  $limite = (Get-Date).AddSeconds($Espera)
  while (-not (Testar-Porta $Servidor $Porta)) {
    $falhou = (Get-Date) -gt $limite
    if (-not $falhou -and $subiu -and $processoStartup.HasExited -and -not (Processos-TServer) -and
      ((Get-Date) - $inicio).TotalSeconds -gt 20) {
      Log "o TStartup saiu (código $($processoStartup.ExitCode)) sem deixar o Runtime no ar"
      $falhou = $true
    }
    if ($falhou) {
      Registrar-Diagnostico $inicio
      if (-not $local) {
        $msg = "O supervisório (Runtime) não respondeu em ${Servidor}:$Porta.`n`nConfira se o PC do supervisório está ligado e " +
        "com o supervisório aberto, e a rede até ele."
      } elseif ($temServico) {
        $msg = "O supervisório (Runtime) não respondeu em ${Servidor}:$Porta.`n`nConfira o serviço $servico (services.msc) " +
        "e a licença de Runtime do BlueplantX (sem licença o Runtime não roda como serviço: rode o instalar.bat de novo, " +
        "sem -ComServico)."
      } else {
        $msg = "O Runtime do supervisório não subiu (a porta $Porta não abriu em $Espera s).`n`nSolução: $Solucao`n`n" +
        "Abra o BlueplantX e confira a licença (sem licença: modo avaliação) e se a solução roda pelo Solution Center " +
        "(Run Production). Se o BlueplantX acabou de ser instalado, reinicie o PC."
      }
      Mostrar-Erro ("$msg`n`nDetalhes: $log`nLogs do BlueplantX: $pastaTraceLogs")
      exit 1
    }
    Start-Sleep -Seconds 3
  }
  Log "Runtime no ar (${Servidor}:$Porta) após $([int]((Get-Date) - $inicio).TotalSeconds) s"
  if ($subiu) {
    # o TStartup pode abrir as telas sozinho: espera um pouco antes de abrir outro cliente
    $limite = (Get-Date).AddSeconds(30)
    while ((Get-Date) -lt $limite) {
      if (Get-Process -Name TRichClient, TSmartClient -ErrorAction SilentlyContinue) { Log 'telas abertas pelo TStartup'; exit 0 }
      Start-Sleep -Seconds 2
    }
  }
  Start-Process -FilePath $trichclient -ArgumentList "/ip1:$Servidor", "/port1:$Porta" -WorkingDirectory (Split-Path -Parent $trichclient)
  Log 'cliente (TRichClient) aberto'
  exit 0
} catch {
  Log "falha: $($_.Exception.Message)"
  Mostrar-Erro ("Falha ao abrir o supervisório: $($_.Exception.Message)`n`nDetalhes: $log")
  exit 1
} finally {
  if ($temMutex) { try { $mutex.ReleaseMutex() } catch { } }
  $mutex.Dispose()
}
