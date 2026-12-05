# Abre as telas do supervisório BlueplantX da AUPRO4000 (cliente TRichClient).
# Usado pelos atalhos "AUPRO4000 Supervisório" da Inicialização e da área de trabalho (o instalar.bat copia este
# arquivo para C:\Users\Public\Documents\Blueplant\AUPRO4000) e pelo abrir-supervisorio.bat. Espera o Runtime abrir
# a porta (o serviço pode demorar a subir depois de ligar o PC) e abre o cliente; se o cliente já estiver aberto,
# traz a janela para a frente. Sem o serviço do supervisório (modo sem serviço, por exemplo sem licença de Runtime)
# e sem Runtime no ar, sobe o TStartup (Runtime e telas) neste PC.
#   -Servidor <ip>   Runtime em outro PC (padrão: este, 127.0.0.1)
#   -Porta <n>       padrão 3101 (perfil Production)
#   -Espera <s>      quanto esperar pelo Runtime, em segundos (padrão 180)
param(
  [string]$Servidor = '127.0.0.1',
  [int]$Porta = 3101,
  [int]$Espera = 180
)

$ErrorActionPreference = 'Stop'
$trichclient = 'C:\Program Files\Altus\BlueplantX\bp-10\TRichClient.exe'
$tstartup = 'C:\Program Files\Altus\BlueplantX\bp-10\net10.0\TStartup.exe'
$solucao = 'C:\Users\Public\Documents\Blueplant\Solutions\AUPRO4000_Supervisorio.dbsln'
$servico = 'TStartup-AUPRO4000_Supervisorio'

function Mostrar-Erro($texto) {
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

if (-not (Test-Path -LiteralPath $trichclient)) {
  Mostrar-Erro "BlueplantX não encontrado ($trichclient)."
  exit 1
}
$aberto = Get-Process -Name TRichClient -ErrorAction SilentlyContinue | Select-Object -First 1
if ($aberto) {
  # já aberto: traz para a frente
  try { (New-Object -ComObject WScript.Shell).AppActivate($aberto.Id) | Out-Null } catch { }
  exit 0
}
$local = $Servidor -in '127.0.0.1', 'localhost'
$subiu = $false
if ($local -and -not (Get-Service -Name $servico -ErrorAction SilentlyContinue) -and -not (Testar-Porta $Servidor $Porta) -and
  (Test-Path -LiteralPath $tstartup) -and (Test-Path -LiteralPath $solucao)) {
  # modo sem serviço e Runtime parado (depois de ligar o PC, ou das ~4 h da avaliação): o TStartup sobe o Runtime
  if (-not (Get-Process -Name TStartup, TServer -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $tstartup -ArgumentList "/solution:`"$solucao`"", '/profile:Production' -WorkingDirectory (Split-Path -Parent $tstartup)
    $subiu = $true
  }
}

$limite = (Get-Date).AddSeconds($Espera)
while (-not (Testar-Porta $Servidor $Porta)) {
  if ((Get-Date) -gt $limite) {
    Mostrar-Erro (("O supervisório (Runtime) não respondeu em {0}:{1}.`n`nConfira o serviço TStartup-AUPRO4000_Supervisorio " +
      "(services.msc) e a licença do BlueplantX, ou rode o instalar.bat de novo.") -f $Servidor, $Porta)
    exit 1
  }
  Start-Sleep -Seconds 3
}
if ($subiu) {
  # o TStartup pode abrir as telas sozinho: espera um pouco antes de abrir outro cliente
  $limite = (Get-Date).AddSeconds(30)
  while ((Get-Date) -lt $limite) {
    if (Get-Process -Name TRichClient, TSmartClient -ErrorAction SilentlyContinue) { exit 0 }
    Start-Sleep -Seconds 2
  }
}
Start-Process -FilePath $trichclient -ArgumentList "/ip1:$Servidor", "/port1:$Porta" -WorkingDirectory (Split-Path -Parent $trichclient)
exit 0
