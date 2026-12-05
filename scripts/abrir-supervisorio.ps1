# Abre as telas do supervisório BlueplantX da AUPRO4000 (cliente TRichClient).
# Usado pelo atalho "AUPRO4000 Supervisório" na Inicialização (o instalar-supervisorio.bat copia este arquivo para
# C:\Users\Public\Documents\Blueplant\AUPRO4000) e pelo abrir-supervisorio.bat. Espera o Runtime abrir a porta
# (o serviço pode demorar a subir depois de ligar o PC) e abre o cliente, se ele ainda não estiver aberto.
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
if (Get-Process -Name TRichClient -ErrorAction SilentlyContinue) { exit 0 }   # já aberto

$limite = (Get-Date).AddSeconds($Espera)
while (-not (Testar-Porta $Servidor $Porta)) {
  if ((Get-Date) -gt $limite) {
    Mostrar-Erro (("O supervisório (Runtime) não respondeu em {0}:{1}.`n`nConfira o serviço TStartup-AUPRO4000_Supervisorio " +
      "(services.msc) e a licença do BlueplantX, ou rode o instalar-supervisorio.bat de novo.") -f $Servidor, $Porta)
    exit 1
  }
  Start-Sleep -Seconds 3
}
Start-Process -FilePath $trichclient -ArgumentList "/ip1:$Servidor", "/port1:$Porta" -WorkingDirectory (Split-Path -Parent $trichclient)
exit 0
