# Registra os servidores MCP do BlueplantX no Claude Code, no escopo de usuário
# (vale para qualquer pasta deste PC e não depende deste repositório). Chamado pelo configurar-mcp-blueplant.bat.
#   - "blueplantx":          RuntimeMCP.exe, lê o projeto que está rodando no Runtime (tags, alarmes, histórico)
#   - "blueplantx-designer": DesignerMCP.exe (mesma pasta), controla o Designer aberto e EDITA o projeto
#   1. acha o servidor em C:\Program Files\Altus e C:\Program Files (x86)\Altus (o mais novo):
#        - BlueplantX 10.1.5 ou mais novo: RuntimeMCP.exe   (bp-10\net10.0), argumentos /ip1: /port1: /UserName: /Password:
#        - versões anteriores:            TMCPServerStdio.exe (bp-10\net8.0), argumentos /Host: /Port: /UserName: /Password:
#   2. confere o comando "claude"
#   3. remove o registro "blueplantx" anterior e registra de novo
#   4. mostra o "claude mcp get blueplantx"
#   5. se houver DesignerMCP.exe na mesma pasta, faz o mesmo com o "blueplantx-designer" (sem argumentos)
#
# Parâmetros:
#   -Caminho   caminho do RuntimeMCP.exe ou do TMCPServerStdio.exe (pula a busca)
#   -Host      padrão localhost
#   -Porta     padrão 3101 (perfil Production; o perfil Development usa 3201)
#   -Usuario   padrão guest
#   -Senha     padrão vazia (fica só na configuração do Claude Code do usuário, nunca no repositório)
#   -SemDesigner  não registra o "blueplantx-designer" (e remove o registro anterior, se houver)
param(
  [string]$Caminho = '',
  [Alias('Host')][string]$Servidor = 'localhost',
  [int]$Porta = 3101,
  [string]$Usuario = 'guest',
  [string]$Senha = '',
  [switch]$SemDesigner
)

$ErrorActionPreference = 'Stop'
$nome = 'blueplantx'
$nomeDesigner = 'blueplantx-designer'
$nomesExe = @('RuntimeMCP.exe', 'TMCPServerStdio.exe')

function Escrever-Passo($texto) { Write-Host ''; Write-Host "== $texto" -ForegroundColor Cyan }
function Escrever-Ok($texto) { Write-Host "   OK: $texto" -ForegroundColor Green }
function Escrever-Aviso($texto) { Write-Host "   ATENÇÃO: $texto" -ForegroundColor Yellow }
function Escrever-Erro($texto) { Write-Host "   ERRO: $texto" -ForegroundColor Red }

# Número da pasta bp-NN (0 se não houver), para ordenar as versões.
function Ler-NumeroBp($arquivo) {
  if ($arquivo.FullName -match '\\bp-(\d+)\\') { return [int]$Matches[1] }
  return 0
}

# Versão do produto: o RuntimeMCP.exe tem versão 1.0.0.0 no arquivo, então usa a do BlueplantX.exe da instalação.
function Ler-VersaoProduto($arquivo) {
  $pasta = $arquivo.Directory
  while ($pasta) {
    $bx = Join-Path $pasta.FullName 'BlueplantX.exe'
    if (Test-Path -LiteralPath $bx -PathType Leaf) {
      try { return [version](Get-Item -LiteralPath $bx).VersionInfo.FileVersion } catch { break }
    }
    $pasta = $pasta.Parent
  }
  try { return [version]$arquivo.VersionInfo.FileVersion } catch { return [version]'0.0' }
}

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo 'Servidor MCP do Runtime do BlueplantX (RuntimeMCP.exe ou TMCPServerStdio.exe)'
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
    foreach ($n in $nomesExe) {
      $achados += @(Get-ChildItem -LiteralPath $p -Recurse -Filter $n -File -ErrorAction SilentlyContinue)
    }
  }
  if ($achados.Count -eq 0) {
    Escrever-Erro 'RuntimeMCP.exe / TMCPServerStdio.exe não encontrado em C:\Program Files\Altus nem em C:\Program Files (x86)\Altus.'
    Write-Host '   Instale o BlueplantX (ou espere a instalação terminar) e rode de novo,'
    Write-Host '   ou informe o caminho: configurar-mcp-blueplant.bat -Caminho "C:\...\RuntimeMCP.exe"'
    Write-Host '   Nada foi registrado.'
    exit 1
  }
  # Mais novo: versão do BlueplantX, depois o RuntimeMCP (servidor novo), depois a pasta bp-NN, depois a data.
  $ordenados = $achados | Sort-Object `
    @{ Expression = { Ler-VersaoProduto $_ }; Descending = $true },
    @{ Expression = { $_.Name -eq 'RuntimeMCP.exe' }; Descending = $true },
    @{ Expression = { Ler-NumeroBp $_ }; Descending = $true },
    @{ Expression = { $_.LastWriteTime }; Descending = $true }
  if ($achados.Count -gt 1) {
    Escrever-Aviso "$($achados.Count) cópias encontradas; usando a mais nova:"
    foreach ($a in $ordenados) { Write-Host "     $($a.FullName)  (BlueplantX $(Ler-VersaoProduto $a))" }
  }
  $exe = $ordenados[0].FullName
}
Escrever-Ok $exe

# Os argumentos mudaram no BlueplantX 10.1.5 (RuntimeMCP.exe).
if ((Split-Path -Leaf $exe) -ieq 'RuntimeMCP.exe') {
  $argsServidor = @("/ip1:$Servidor", "/port1:$Porta", "/UserName:$Usuario", "/Password:$Senha")
} else {
  $argsServidor = @("/Host:$Servidor", "/Port:$Porta", "/UserName:$Usuario", "/Password:$Senha")
}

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
$argumentos = @('mcp', 'add', '--scope', 'user', $nome, '--', $exe) + $argsServidor
& claude @argumentos
if ($LASTEXITCODE -ne 0) {
  Escrever-Erro "o 'claude mcp add' falhou (código $LASTEXITCODE)."
  exit 1
}
Escrever-Ok "registrado (host $Servidor, porta $Porta, usuário $Usuario)"

# ---------------------------------------------------------------------------------------------------------------
Escrever-Passo "claude mcp get $nome"
& claude mcp get $nome

# ---------------------------------------------------------------------------------------------------------------
# DesignerMCP.exe (BlueplantX 10.1.5 ou mais novo): fica na mesma pasta do RuntimeMCP.exe e não tem argumentos.
$designer = $null
Escrever-Passo "Registro '$nomeDesigner' (DesignerMCP.exe) no escopo de usuário"
if ($SemDesigner) {
  & claude mcp remove $nomeDesigner --scope user *> $null
  Escrever-Aviso "pulado (-SemDesigner); registro '$nomeDesigner' anterior removido, se havia."
} else {
  $candidato = Join-Path (Split-Path -Parent $exe) 'DesignerMCP.exe'
  if (-not (Test-Path -LiteralPath $candidato -PathType Leaf)) {
    Escrever-Aviso "DesignerMCP.exe não encontrado em $(Split-Path -Parent $exe) (precisa do BlueplantX 10.1.5 ou mais novo). Não registrado."
  } else {
    $designer = $candidato
    & claude mcp remove $nomeDesigner --scope user *> $null
    & claude mcp add --scope user $nomeDesigner -- $designer
    if ($LASTEXITCODE -ne 0) {
      Escrever-Erro "o 'claude mcp add' do '$nomeDesigner' falhou (código $LASTEXITCODE)."
      exit 1
    }
    Escrever-Ok "registrado: $designer"
    Escrever-Passo "claude mcp get $nomeDesigner"
    & claude mcp get $nomeDesigner
  }
}

Write-Host ''
Write-Host 'Pronto. Para usar:' -ForegroundColor Green
Write-Host '  1. Reinicie o Claude Code (feche e abra de novo).'
Write-Host "  2. Deixe o projeto rodando no Runtime do BlueplantX (porta $Porta = perfil Production; Development = 3201),"
Write-Host "     com o usuário '$Usuario' tendo permissão de leitura."
Write-Host '  3. No Claude Code, peça primeiro o runtime_connect (mostra o projeto, o perfil e os namespaces).'
if ($designer) {
  Write-Host "  4. O '$nomeDesigner' controla o Designer aberto e EDITA o projeto (as mudanças valem na hora, sem salvar)."
  Write-Host '     Use com o projeto aberto no Designer; comece pelo list_solutions ou open_solution.'
  Write-Host '     Não registre o mesmo servidor em dois clientes (Claude Code e Claude Desktop) no mesmo PC.'
}
exit 0
