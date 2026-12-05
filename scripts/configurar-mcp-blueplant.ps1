# Registra o servidor MCP do BlueplantX (TMCPServerStdio.exe) no Claude Code, no escopo de usuário
# (vale para qualquer pasta deste PC e não depende deste repositório). Chamado pelo configurar-mcp-blueplant.bat.
#   1. acha o TMCPServerStdio.exe em C:\Program Files\Altus e C:\Program Files (x86)\Altus (o mais novo)
#   2. confere o comando "claude"
#   3. remove o registro "blueplantx" anterior e registra de novo
#   4. mostra o "claude mcp get blueplantx"
#
# Parâmetros:
#   -Caminho   caminho do TMCPServerStdio.exe (pula a busca)
#   -Host      padrão localhost
#   -Porta     padrão 3101
#   -Usuario   padrão guest
#   -Senha     padrão vazia (fica só na configuração do Claude Code do usuário, nunca no repositório)
param(
  [string]$Caminho = '',
  [Alias('Host')][string]$Servidor = 'localhost',
  [int]$Porta = 3101,
  [string]$Usuario = 'guest',
  [string]$Senha = ''
)

$ErrorActionPreference = 'Stop'
$nome = 'blueplantx'

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

# Número da pasta bp-NN (0 se não houver), para ordenar as versões.
function Ler-NumeroBp($arquivo) {
  if ($arquivo.FullName -match '\\bp-(\d+)\\') { return [int]$Matches[1] }
  return 0
}

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo 'Servidor MCP do BlueplantX (TMCPServerStdio.exe)'
if ($Caminho) {
  if (-not (Test-Path -LiteralPath $Caminho -PathType Leaf)) {
    Escrever-Erro "arquivo não encontrado: $Caminho"
    exit 1
  }
  $exe = (Resolve-Path -LiteralPath $Caminho).Path
} else {
  $pastas = @('C:\Program Files\Altus', 'C:\Program Files (x86)\Altus') | Where-Object { Test-Path -LiteralPath $_ }
  $achados = @()
  foreach ($p in $pastas) {
    $achados += @(Get-ChildItem -LiteralPath $p -Recurse -Filter 'TMCPServerStdio.exe' -File -ErrorAction SilentlyContinue)
  }
  if ($achados.Count -eq 0) {
    Escrever-Erro 'TMCPServerStdio.exe não encontrado em C:\Program Files\Altus nem em C:\Program Files (x86)\Altus.'
    Write-Host '   Instale o BlueplantX (ou espere a instalação terminar) e rode de novo,'
    Write-Host '   ou informe o caminho: configurar-mcp-blueplant.bat -Caminho "C:\...\TMCPServerStdio.exe"'
    Write-Host '   Nada foi registrado.'
    exit 1
  }
  # Mais novo: versão do arquivo, depois o número da pasta bp-NN, depois a data.
  $ordenados = $achados | Sort-Object `
    @{ Expression = { try { [version]$_.VersionInfo.FileVersion } catch { [version]'0.0' } }; Descending = $true },
    @{ Expression = { Ler-NumeroBp $_ }; Descending = $true },
    @{ Expression = { $_.LastWriteTime }; Descending = $true }
  if ($achados.Count -gt 1) {
    Escrever-Aviso "$($achados.Count) cópias encontradas; usando a mais nova:"
    foreach ($a in $ordenados) { Write-Host "     $($a.FullName)  ($($a.VersionInfo.FileVersion))" }
  }
  $exe = $ordenados[0].FullName
}
Escrever-Ok $exe

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo 'Claude Code (comando "claude")'
$claude = Get-Command claude -ErrorAction SilentlyContinue
if (-not $claude) {
  Escrever-Erro 'comando "claude" não encontrado.'
  Write-Host '   Instale o Claude Code (https://claude.com/claude-code) e abra um terminal novo.'
  Write-Host '   Nada foi registrado.'
  exit 1
}
Escrever-Ok $claude.Source

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo "Registro '$nome' no escopo de usuário"
$ErrorActionPreference = 'Continue'
& claude mcp remove $nome --scope user *> $null
$argumentos = @('mcp', 'add', '--scope', 'user', $nome, '--', $exe,
  "/Host:$Servidor", "/Port:$Porta", "/UserName:$Usuario", "/Password:$Senha")
& claude @argumentos
if ($LASTEXITCODE -ne 0) {
  Escrever-Erro "o 'claude mcp add' falhou (código $LASTEXITCODE)."
  exit 1
}
Escrever-Ok "registrado (host $Servidor, porta $Porta, usuário $Usuario)"

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo "claude mcp get $nome"
Write-Host '   (sem um projeto rodando no Runtime, o status aparece como falha; é normal)'
& claude mcp get $nome

Write-Host ''
Write-Host 'Pronto. Para usar:' -ForegroundColor Green
Write-Host '  1. Reinicie o Claude Code (feche e abra de novo).'
Write-Host "  2. Deixe um projeto rodando no Runtime do BlueplantX (porta $Porta), com o usuário '$Usuario'"
Write-Host '     tendo permissão de leitura. Sem o Runtime, o servidor não responde.'
exit 0
