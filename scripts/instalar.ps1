# Instalador da AUPRO4000 no Windows (chamado pelo instalar.bat, na raiz do pacote ou do projeto).
#
#   Sem opção: a instalação COMPLETA do PC do equipamento (tudo no mesmo PC, uma janela de administrador só):
#   Loja, MES, gateway e banco direto no Windows, sem Docker, como serviços, o supervisório BlueplantX e os atalhos
#   na área de trabalho:
#     1. confere o pacote (runtime\node, runtime\mariadb, runtime\winsw, app; gerado por scripts\montar-pacote.ps1)
#     2. configuração em C:\ProgramData\AUPRO4000\config\aupro4000.env (portas e senhas do banco geradas na
#        primeira vez; só administradores leem). Rodar de novo mantém a configuração e o banco
#     3. para os serviços (atualização) e confere as portas
#     4. copia o programa para C:\Program Files\AUPRO4000 (-Destino muda)
#     5. MariaDB: serviço AUPRO4000-MariaDB, dados em C:\ProgramData\AUPRO4000\mariadb, só em 127.0.0.1; bases e
#        usuários pelo docker\banco\01-bases.sql, com as senhas da configuração
#     6. serviços AUPRO4000-Gateway, AUPRO4000-MES e AUPRO4000-Loja (WinSW; partida automática, depois do banco,
#        reinício em falha, logs em C:\ProgramData\AUPRO4000\logs)
#     7. firewall (portas da Loja e do MES, perfis Domínio, Privado e Público)
#     8. supervisório BlueplantX (scripts\instalar-supervisorio.ps1 com -JuntoComLojaMes: antes de tudo, o .NET 10
#        x64 que o Runtime precisa, instalado em silêncio dos instaladores do pacote se faltar; solução, atalho na
#        Inicialização de todos os usuários que sobe o Runtime e abre as telas, firewall da porta 3101; sem serviço do
#        Windows, porque sem licença de Runtime o BlueplantX não roda como serviço). Sem o BlueplantX 10.1 instalado,
#        pula e avisa: depois de instalá-lo, basta rodar o instalar.bat de novo
#     9. atalhos na área de trabalho pública (todos os usuários): AUPRO4000 Loja, AUPRO4000 MES e AUPRO4000
#        Supervisório (este, só com o supervisório instalado), com os ícones de C:\Program Files\AUPRO4000\icones
#    10. endereços
#     Pede administrador uma vez, no início (janela do Windows). Rodar de novo atualiza e não duplica nada.
#   -SemSupervisorio   só Loja, MES, gateway e banco (e os atalhos da Loja e do MES)
#   -SoSupervisorio    só o supervisório, num PC separado (scripts\instalar-supervisorio.ps1, com -ServidorLojaMes,
#                      -PortaLoja/-PortaMes, -ComServico, -SemFirewall, -SemAtalhos e -Substituir repassados).
#                      -Supervisorio é o nome antigo
#   -Docker            o modo antigo: docker compose up -d --build na pasta do projeto (precisa do Docker Desktop;
#                      sem supervisório e sem atalhos)
#   -Servidor          nome antigo da instalação sem opção (aceito, não muda nada)
#
# Parâmetros:
#   -PortaLoja <n>, -PortaMes <n>  portas (ordem: parâmetro > configuração da instalação > .env > 8080/8081).
#                                  No -Servidor ficam gravadas na configuração; no -Docker valem só para a subida
#   -Destino <pasta>               pasta do programa (-Servidor; padrão C:\Program Files\AUPRO4000)
#   -MigrarDoDocker                (-Servidor) antes de instalar, exporta as bases do contêiner banco para
#                                  C:\ProgramData\AUPRO4000\backup\<data-hora>, para os contêineres (docker compose
#                                  down, sem apagar o volume) e importa as bases no MariaDB
#   -Restaurar <pasta>             (-Servidor) importa loja.sql e mes.sql dessa pasta no MariaDB (substitui as bases)
#   -SemFirewall                   não mexe no firewall (nem no da Loja/MES nem no do supervisório)
#   -ComServico                    Runtime do supervisório como serviço do Windows (só com a licença de Runtime;
#                                  padrão: sobe na sessão do usuário, pelo atalho da Inicialização). -SemServico: aceito
#   -Substituir                    troca a solução do supervisório sem perguntar (a antiga é guardada com data e hora)
#   -SemAtalhos                    não cria os atalhos na área de trabalho
#   -SoFirewall                    só o firewall (uso interno do -Docker, como administrador)
#   -WhatIf                        só mostra o que seria feito
#   -PastaAtalhos <pasta>          uso interno (testes): outra pasta para os atalhos
#   -ManterSolucao, -Elevado, -Log uso interno (a janela de administrador)
#   -TesteSemDotnet                teste (só com -WhatIf): o supervisório finge que falta o .NET 10
#
# Códigos de saída: 0 instalado e respondendo; 1 erro (ou Loja/MES não responderam, ou o supervisório falhou);
# 2 permissão negada; 3 Loja e MES instalados, supervisório pendente (BlueplantX não instalado).
[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$Servidor,
  [switch]$SemSupervisorio,
  [switch]$SoSupervisorio,
  [switch]$Supervisorio,
  [switch]$Docker,
  [int]$PortaLoja,
  [int]$PortaMes,
  [string]$Destino = '',
  [switch]$MigrarDoDocker,
  [string]$Restaurar = '',
  [switch]$SemFirewall,
  [switch]$SoFirewall,
  [string]$ServidorLojaMes = '',
  [switch]$ComServico,
  [switch]$SemServico,
  [switch]$Substituir,
  [switch]$SemAtalhos,
  [string]$PastaAtalhos = '',
  [switch]$ManterSolucao,
  [switch]$Elevado,
  [string]$Log = '',
  [switch]$TesteSemDotnet
)

$ErrorActionPreference = 'Stop'
$simular = [bool]$WhatIfPreference
$WhatIfPreference = $false   # a simulação é feita pelo próprio script (evita os "What if" dos cmdlets)
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
. (Join-Path $PSScriptRoot 'aupro4000-comum.ps1')
if (-not $Destino) { $Destino = $PASTA_PROGRAMA_PADRAO }

$parametroLoja = $null; if ($PSBoundParameters.ContainsKey('PortaLoja')) { $parametroLoja = $PortaLoja }
$parametroMes = $null; if ($PSBoundParameters.ContainsKey('PortaMes')) { $parametroMes = $PortaMes }

# Porta: parâmetro, depois as fontes na ordem dada (hashtables KEY=VALOR com nome), depois o padrão.
# Devolve @{ Porta; Origem }. Porta fora de 1-65535 (ou não numérica) é erro, nunca 0.
function Resolver-Porta($nome, $padrao, $parametro, $fontes) {
  $valor = $null; $origem = ''
  if ($null -ne $parametro) { $valor = "$parametro"; $origem = 'parâmetro' }
  else {
    foreach ($f in $fontes) {
      if ($f.Valores -and $f.Valores[$nome]) { $valor = $f.Valores[$nome]; $origem = $f.Nome; break }
    }
    if (-not $valor) { $valor = "$padrao"; $origem = 'padrão' }
  }
  $numero = 0
  if (-not [int]::TryParse("$valor".Trim(), [ref]$numero) -or $numero -lt 1 -or $numero -gt 65535) {
    throw "porta inválida para $nome ($origem): '$valor'. Use um número de 1 a 65535."
  }
  return @{ Porta = $numero; Origem = $origem }
}

function Resolver-Portas($fontes) {
  $loja = Resolver-Porta 'PORTA_LOJA' 8080 $parametroLoja $fontes
  $mes = Resolver-Porta 'PORTA_MES' 8081 $parametroMes $fontes
  if ($loja.Porta -eq $mes.Porta) { throw "a Loja e o MES estão na mesma porta ($($loja.Porta)). Use portas diferentes." }
  return @($loja, $mes)
}

if ($Supervisorio) { $SoSupervisorio = [switch]$true }   # nome antigo
$modos = @($SoSupervisorio, $Docker, $SoFirewall | Where-Object { $_ })
if ($modos.Count -gt 1) { Escrever-Erro 'escolha um modo só: sem opção (tudo), -SoSupervisorio, -Docker (ou -SoFirewall).'; exit 1 }
if ($SemSupervisorio -and $modos.Count) { Escrever-Erro '-SemSupervisorio vale só para a instalação sem opção (tudo no PC do equipamento).'; exit 1 }
if ($ServidorLojaMes -and -not $SoSupervisorio) {
  Escrever-Erro '-ServidorLojaMes é para o supervisório num PC separado: use instalar.bat -SoSupervisorio -ServidorLojaMes <ip>.'; exit 1
}

# =================================================================================================================
# -SoSupervisorio: o instalador do supervisório, sem repetir nada aqui (PC separado da Loja/MES)
if ($SoSupervisorio) {
  $argumentos = @{}
  if ($ServidorLojaMes) { $argumentos.ServidorLojaMes = $ServidorLojaMes }
  if ($null -ne $parametroLoja) { $argumentos.PortaLoja = $parametroLoja }
  if ($null -ne $parametroMes) { $argumentos.PortaMes = $parametroMes }
  if ($ComServico) { $argumentos.ComServico = $true }
  if ($SemFirewall) { $argumentos.SemFirewall = $true }
  if ($SemAtalhos) { $argumentos.SemAtalhos = $true }
  if ($Substituir) { $argumentos.Substituir = $true }
  if ($simular) { $argumentos.WhatIf = $true }
  if ($TesteSemDotnet) { $argumentos.TesteSemDotnet = $true }
  & (Join-Path $PSScriptRoot 'instalar-supervisorio.ps1') @argumentos
  exit $LASTEXITCODE
}

# =================================================================================================================
# -SoFirewall: só as regras (chamado como administrador pelo -Docker; com -WhatIf, mostra o que faria)
if ($SoFirewall) {
  Escrever-Passo 'Firewall do Windows'
  try {
    $portas = Resolver-Portas @(@{ Nome = 'variável de ambiente'; Valores = @{ PORTA_LOJA = $env:PORTA_LOJA; PORTA_MES = $env:PORTA_MES } },
      @{ Nome = '.env'; Valores = (Ler-Env (Join-Path $raiz '.env')) })
    Write-Host "   Loja na porta $($portas[0].Porta) ($($portas[0].Origem)), MES na porta $($portas[1].Porta) ($($portas[1].Origem))"
    if (-not $simular -and -not (Testar-Admin)) {
      throw 'é preciso rodar como administrador (ou use -WhatIf para só ver o que seria feito).'
    }
    Liberar-Firewall $portas[0].Porta $portas[1].Porta -simular:$simular
    exit 0
  } catch {
    Escrever-Erro $_.Exception.Message
    if (-not $simular) { Start-Sleep -Seconds 8 }
    exit 1
  }
}

# =================================================================================================================
# -Docker: o modo antigo
if ($Docker) {
  Write-Host 'AUPRO4000: instalação da Loja e do MES (Docker)' -ForegroundColor White
  if ($simular) { Write-Host '(simulação: o Docker não é iniciado e nada é criado nem subido)' -ForegroundColor DarkCyan }
  if (-not (Test-Path (Join-Path $raiz 'docker-compose.yml'))) {
    Escrever-Erro 'o modo -Docker roda na pasta do projeto (com o docker-compose.yml); este pacote é da instalação nativa.'
    exit 1
  }
  if (Instalacao-Nativa) {
    Escrever-Aviso 'a instalação nativa (serviços AUPRO4000-*) também está neste PC: as duas usam as mesmas portas.'
    Write-Host '   Pare os serviços antes (parar.bat) ou desinstale (desinstalar.bat).'
  }

  Escrever-Passo '1. Docker Desktop'
  $comandoDocker = Get-Command docker -ErrorAction SilentlyContinue
  $dockerDesktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
  if ($simular -and -not $comandoDocker -and -not (Test-Path $dockerDesktop)) {
    Escrever-Aviso 'o Docker Desktop não está instalado (a instalação real pararia aqui).'
  } elseif (-not $comandoDocker -and -not (Test-Path $dockerDesktop)) {
    Escrever-Erro 'o Docker Desktop não está instalado.'
    Write-Host '   Baixe em https://www.docker.com/products/docker-desktop/ , instale (com WSL 2),'
    Write-Host '   reinicie o PC, abra o Docker Desktop uma vez e rode o instalar.bat -Docker de novo.'
    Write-Host '   (Sem Docker, use a instalação nativa: o pacote do scripts\montar-pacote.ps1 e o instalar.bat.)'
    exit 1
  }
  if (-not $comandoDocker) { $env:Path += ";$(Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin')" }
  function Testar-Docker {
    $ErrorActionPreference = 'Continue'
    docker info --format '{{.ServerVersion}}' *> $null
    return ($LASTEXITCODE -eq 0)
  }
  if ($simular) {
    if ($comandoDocker -or (Test-Path $dockerDesktop)) {
      if (Testar-Docker) { Escrever-Ok 'Docker rodando' } else { Escrever-Simulacao 'o Docker está parado: iniciaria o Docker Desktop e esperaria até 4 minutos' }
    }
  } elseif (-not (Testar-Docker)) {
    if (-not (Test-Path $dockerDesktop)) {
      Escrever-Erro 'o Docker não responde e o Docker Desktop não foi encontrado. Abra o Docker e tente de novo.'
      exit 1
    }
    Write-Host '   Docker parado: iniciando o Docker Desktop (pode levar 1 ou 2 minutos)...'
    Start-Process $dockerDesktop
    $limite = (Get-Date).AddMinutes(4)
    while (-not (Testar-Docker)) {
      if ((Get-Date) -gt $limite) {
        Escrever-Erro 'o Docker não ficou pronto em 4 minutos. Abra o Docker Desktop, espere "Engine running" e rode de novo.'
        exit 1
      }
      Start-Sleep -Seconds 5
    }
  }
  if (-not $simular) { Escrever-Ok 'Docker rodando' }

  Escrever-Passo '2. Configuração (.env)'
  if (Test-Path '.env') { Escrever-Ok '.env já existe (mantido)' }
  elseif ($simular) { Escrever-Simulacao 'criaria o .env a partir do .env.example' }
  else { Copy-Item '.env.example' '.env'; Escrever-Ok '.env criado a partir do .env.example' }
  try {
    $portas = Resolver-Portas @(@{ Nome = 'variável de ambiente'; Valores = @{ PORTA_LOJA = $env:PORTA_LOJA; PORTA_MES = $env:PORTA_MES } },
      @{ Nome = '.env'; Valores = (Ler-Env (Join-Path $raiz '.env')) })
  } catch { Escrever-Erro $_.Exception.Message; exit 1 }
  $portaLoja = $portas[0].Porta; $portaMes = $portas[1].Porta
  # Porta passada por parâmetro vale para a subida: o docker compose dá preferência à variável de ambiente do processo
  # sobre o .env (que não é reescrito).
  if ($null -ne $parametroLoja) { $env:PORTA_LOJA = "$portaLoja" }
  if ($null -ne $parametroMes) { $env:PORTA_MES = "$portaMes" }
  Write-Host "   Loja na porta $portaLoja ($($portas[0].Origem)), MES na porta $portaMes ($($portas[1].Origem))"

  Escrever-Passo '3. Subindo os contêineres (a primeira vez demora alguns minutos)'
  if ($simular) {
    Escrever-Simulacao "docker compose up -d --build (projeto $PROJETO_COMPOSE) e esperaria /api/saude do MES e da Loja"
    Escrever-Passo '4. Firewall do Windows (acesso dos outros computadores)'
    if ($SemFirewall) { Write-Host '   Pulado (-SemFirewall).' } else { Liberar-Firewall $portaLoja $portaMes -simular }
    Escrever-Passo '5. Endereços'
    Mostrar-Enderecos $portaLoja $portaMes
    exit 0
  }
  $ErrorActionPreference = 'Continue'
  # Contêineres do nome antigo do projeto (até a v1.0.1) prendem as portas: saem antes (o volume fica e é o mesmo)
  if (@(docker compose -p $PROJETO_COMPOSE_ANTIGO ps -a -q 2>$null | Where-Object { "$_".Trim() }).Count -gt 0) {
    Write-Host "   Parando os contêineres do projeto antigo $PROJETO_COMPOSE_ANTIGO (os dados ficam no volume $VOLUME_BANCO_DOCKER)"
    docker compose -p $PROJETO_COMPOSE_ANTIGO down 2>&1 | ForEach-Object { Write-Host "   | $_" }
  }
  docker compose up -d --build
  $codigo = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  if ($codigo -ne 0) {
    Escrever-Erro 'o docker compose falhou (veja as mensagens acima). Se a porta estiver em uso, troque PORTA_LOJA/PORTA_MES no .env (ou use -PortaLoja/-PortaMes).'
    exit 1
  }
  $okMes = Esperar-Http 'MES' "http://localhost:$portaMes/api/saude"
  $okLoja = Esperar-Http 'Loja' "http://localhost:$portaLoja/api/saude"
  if (-not ($okLoja -and $okMes)) { Write-Host '   Veja: docker compose ps e docker compose logs' }

  Escrever-Passo '4. Firewall do Windows (acesso dos outros computadores)'
  $comandoFirewall = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -SoFirewall -PortaLoja $portaLoja -PortaMes $portaMes"
  if ($SemFirewall) {
    Write-Host '   Pulado (-SemFirewall).'
  } elseif (Testar-Admin) {
    Liberar-Firewall $portaLoja $portaMes
  } else {
    Write-Host '   Pedindo permissão de administrador (confirme na janela do Windows)...'
    try {
      $p = Start-Process powershell -Verb RunAs -PassThru -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
        '-SoFirewall', '-PortaLoja', $portaLoja, '-PortaMes', $portaMes)
      if (-not $p.WaitForExit(180000)) { throw 'sem resposta em 3 minutos' }
      if ($p.ExitCode -ne 0) { throw "código $($p.ExitCode)" }
      Escrever-Ok "portas $portaLoja e $portaMes liberadas (perfis Domínio, Privado e Público)"
    } catch {
      Escrever-Aviso "o firewall não foi configurado ($($_.Exception.Message))."
      Write-Host '   Rode num PowerShell aberto como administrador:'
      Write-Host "   $comandoFirewall"
    }
  }

  Escrever-Passo '5. Endereços'
  Mostrar-Enderecos $portaLoja $portaMes
  Write-Host ''
  Write-Host '   Abrir no navegador: abrir.bat     Parar: parar.bat -Docker (os dados ficam guardados)'
  Write-Host '   Os contêineres voltam sozinhos quando o Docker Desktop iniciar.'
  if (-not ($okLoja -and $okMes)) { exit 1 }
  exit 0
}

# =================================================================================================================
# -Servidor (padrão): instalação nativa, serviços do Windows
$origemPacote = $raiz
$nodeOrigem = Join-Path $origemPacote 'runtime\node\node.exe'
$ehPacote = (Test-Path (Join-Path $origemPacote 'runtime\node\node.exe')) -and (Test-Path (Join-Path $origemPacote 'runtime\mariadb\bin\mariadbd.exe')) -and
  (Test-Path (Join-Path $origemPacote 'runtime\winsw\WinSW-x64.exe')) -and (Test-Path (Join-Path $origemPacote 'app\apps\mes\api\main.ts'))

# Versão do pacote (VERSAO.txt gerado pelo montar-pacote.ps1: 1ª linha é o texto, depois versao=, data=, commitCurto=)
$arquivoVersaoPacote = Join-Path $origemPacote 'VERSAO.txt'
$infoVersao = Ler-Env $arquivoVersaoPacote
$versaoProduto = "$($infoVersao['versao'])"
$versao = ''
if ($versaoProduto) {
  $versao = "AUPRO4000 v$versaoProduto ($($infoVersao['data']), $($infoVersao['commitCurto'])$(if ($infoVersao['modificado'] -eq 'sim') { ', modificado' }))"
} elseif (Test-Path -LiteralPath $arquivoVersaoPacote) {
  $versao = (Get-Content -LiteralPath $arquivoVersaoPacote -TotalCount 1).Trim()   # pacote antigo, sem número
}
# Versão já instalada (instalacao.json): "vX" quando tem número; os pacotes antigos gravavam só o texto
function Descrever-Versao($instalacao) {
  if (-not $instalacao) { return '' }
  if ("$($instalacao.versao)" -match '^\d+\.\d+\.\d+$') { return "v$($instalacao.versao)" }
  if ($instalacao.versao) { return "$($instalacao.versao -replace '^AUPRO4000\s+', '') (sem número de versão)" }
  return 'versão desconhecida'
}
$versaoAnterior = Descrever-Versao (Ler-Instalacao)
function Escrever-Versao {
  if ($versao) { Write-Host $versao -ForegroundColor White }
  if ($versaoAnterior -and $versaoProduto) {
    if ($versaoAnterior -eq "v$versaoProduto") { Write-Host "   reinstalando a mesma versão (v$versaoProduto)" }
    else { Write-Host "   atualizando de $versaoAnterior para v$versaoProduto" }
  } elseif ($versaoAnterior) { Write-Host "   atualizando a instalação existente ($versaoAnterior)" }
}

if (-not $Elevado) {
  if ($SemSupervisorio) { Write-Host 'AUPRO4000: instalação da Loja e do MES (serviços do Windows, sem o supervisório)' -ForegroundColor White }
  else { Write-Host 'AUPRO4000: instalação completa do PC do equipamento (Loja, MES, banco e supervisório BlueplantX)' -ForegroundColor White }
  Escrever-Versao
  if ($simular) { Write-Host '(simulação: nada será copiado, criado nem instalado)' -ForegroundColor DarkCyan }
  if (-not $ehPacote) {
    Escrever-Erro 'esta pasta não é um pacote de instalação (faltam runtime\node, runtime\mariadb, runtime\winsw ou app).'
    if (Test-Path (Join-Path $raiz 'docker-compose.yml')) {
      Write-Host '   Na pasta do projeto: monte o pacote com'
      Write-Host '     powershell -NoProfile -ExecutionPolicy Bypass -File scripts\montar-pacote.ps1'
      Write-Host '   e rode o instalar.bat de dentro do zip gerado em dist\ (extraído). Ou use o Docker: instalar.bat -Docker'
    }
    exit 1
  }
  if ($Restaurar -and -not (Test-Path (Join-Path $Restaurar 'loja.sql')) -and -not (Test-Path (Join-Path $Restaurar 'mes.sql'))) {
    Escrever-Erro "não achei loja.sql nem mes.sql em '$Restaurar'."; exit 1
  }
  if ($MigrarDoDocker -and $Restaurar) { Escrever-Erro 'use -MigrarDoDocker ou -Restaurar, não os dois.'; exit 1 }
  if (-not $SemSupervisorio) {
    if (-not (BlueplantX-Instalado)) {
      Escrever-Aviso "o BlueplantX 10.1 não está instalado neste PC ($PASTA_BLUEPLANT_BP)."
      Write-Host '   A Loja, o MES e o banco são instalados agora; o supervisório fica para depois: instale o BlueplantX'
      Write-Host '   e rode o instalar.bat de novo (ele completa o que faltar, sem mexer no resto).'
    } elseif (-not $Substituir -and -not $ManterSolucao -and -not $simular) {
      # a pergunta fica aqui, nesta janela: a de administrador roda minimizada
      $origemSolucao = Join-Path $raiz 'supervisorio\AUPRO4000_Supervisorio.dbsln'
      if ((Test-Path -LiteralPath $origemSolucao) -and (Test-Path -LiteralPath $ARQUIVO_SOLUCAO_SUPERVISORIO) -and
        (Get-FileHash -LiteralPath $origemSolucao).Hash -ne (Get-FileHash -LiteralPath $ARQUIVO_SOLUCAO_SUPERVISORIO).Hash) {
        Escrever-Aviso "já existe outra versão da solução do supervisório em $ARQUIVO_SOLUCAO_SUPERVISORIO."
        $r = Read-Host '   Substituir pela do pacote? A atual é guardada com data e hora. (S/N)'
        if ($r -match '^[sS]') { $PSBoundParameters['Substituir'] = $true; $Substituir = [switch]$true }
        else { $PSBoundParameters['ManterSolucao'] = $true; $ManterSolucao = [switch]$true }
      }
    }
  }
  if (-not $simular -and -not (Testar-Admin)) {
    if ($Restaurar) { $PSBoundParameters['Restaurar'] = (Resolve-Path $Restaurar).Path }
    $argumentos = Argumentos-De $PSBoundParameters @('Elevado', 'Log', 'WhatIf')
    $codigo = Executar-Elevado $PSCommandPath $argumentos 'instalar'
    exit $codigo
  }
}
if ($Elevado) { Iniciar-Log $Log }

$okLoja = $false; $okMes = $false
$codigoFinal = 0
try {
  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '1. Pacote'
  $versaoMariadb = $infoVersao['mariadb']
  Escrever-Ok "$versao (origem: $origemPacote)"
  if ($Elevado) { Escrever-Versao }   # na janela de administrador (e no log) também
  $mesmaPasta = ((Resolve-Path $origemPacote).Path.TrimEnd('\') -eq $Destino.TrimEnd('\'))

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '2. Configuração'
  $config = Ler-Env $ARQUIVO_CONFIG
  $novaConfig = $config.Count -eq 0
  if ($config['__ilegivel']) {
    # -WhatIf sem administrador numa instalação existente: a configuração só é lida por administradores
    $config = [ordered]@{}
    $instalada = Ler-Instalacao
    if ($instalada) {
      $config['PORTA_LOJA'] = "$($instalada.portaLoja)"; $config['PORTA_MES'] = "$($instalada.portaMes)"
      $config['PORTA_GATEWAY'] = "$($instalada.portaGateway)"; $config['PORTA_BANCO'] = "$($instalada.portaBanco)"
    }
  }
  function Gerar-Senha {
    $letras = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
    $bytes = New-Object byte[] 24
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return -join ($bytes | ForEach-Object { $letras[$_ % $letras.Length] })
  }
  $envProjeto = Ler-Env (Join-Path $raiz '.env')
  $portas = Resolver-Portas @(@{ Nome = 'configuração'; Valores = $config }, @{ Nome = '.env'; Valores = $envProjeto })
  $portaLoja = $portas[0].Porta; $portaMes = $portas[1].Porta
  function Porta-Livre($preferida) {
    for ($p = $preferida; $p -lt $preferida + 20; $p++) { if (-not (Dono-Da-Porta $p)) { return $p } }
    throw "nenhuma porta livre de $preferida a $($preferida + 19)"
  }
  $portaBanco = if ($config['PORTA_BANCO']) { [int]$config['PORTA_BANCO'] } elseif (Servico-Existe $SERVICO_BANCO) { 3306 } else { Porta-Livre 3306 }
  $portaGateway = if ($config['PORTA_GATEWAY']) { [int]$config['PORTA_GATEWAY'] } else { Porta-Livre 4000 }
  $novos = [ordered]@{
    PORTA_LOJA = "$portaLoja"; PORTA_MES = "$portaMes"; PORTA_GATEWAY = "$portaGateway"; PORTA_BANCO = "$portaBanco"
  }
  foreach ($k in @('SENHA_BANCO_ROOT', 'SENHA_BANCO_LOJA', 'SENHA_BANCO_MES')) { $novos[$k] = if ($config[$k]) { $config[$k] } else { Gerar-Senha } }
  # CLP_* e endereços públicos: do .env do projeto só numa instalação nova; depois, da configuração
  foreach ($k in @('CLP_DRIVER', 'CLP_IP', 'CLP_RACK', 'CLP_SLOT', 'CLP_DB_MES', 'CLP_DB_PROCESSO', 'MES_URL_PUBLICA', 'LOJA_URL_PUBLICA')) {
    if ($config.Contains($k)) { $novos[$k] = $config[$k] } elseif ($novaConfig -and $envProjeto[$k]) { $novos[$k] = $envProjeto[$k] }
  }
  Write-Host "   Loja na porta $portaLoja ($($portas[0].Origem)), MES na porta $portaMes ($($portas[1].Origem)), gateway em 127.0.0.1:$portaGateway, MariaDB em 127.0.0.1:$portaBanco"
  if ($simular) {
    if ($novaConfig) { Escrever-Simulacao "criaria $ARQUIVO_CONFIG com senhas novas para o banco" }
    else { Escrever-Simulacao "$ARQUIVO_CONFIG seria mantido (portas atualizadas se mudaram)" }
  } else {
    $pastaConfig = Split-Path -Parent $ARQUIVO_CONFIG
    New-Item -ItemType Directory -Force -Path $pastaConfig, $PASTA_LOGS, $PASTA_BACKUP | Out-Null
    # config: só administradores e o SYSTEM
    & icacls $pastaConfig /inheritance:r /grant:r '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-18:(OI)(CI)F' | Out-Null
    $linhas = @(
      '# AUPRO4000: configuração desta instalação (instalar.bat). Só administradores leem este arquivo.',
      '# Portas: mude aqui (ou use instalar.bat -PortaLoja/-PortaMes) e rode o instalar.bat de novo.',
      '# Senhas do banco: geradas na primeira instalação; não troque aqui sem trocar no MariaDB (ALTER USER).',
      '# CLP_* (opcional): conexão de uma instalação nova (vazio = a CPU da bancada); depois vale a tela de Configuração do MES.'
    )
    foreach ($k in $novos.Keys) { $linhas += "$k=$($novos[$k])" }
    foreach ($k in @('CLP_DRIVER', 'CLP_IP', 'CLP_RACK', 'CLP_SLOT', 'CLP_DB_MES', 'CLP_DB_PROCESSO')) { if (-not $novos.Contains($k)) { $linhas += "# $k=" } }
    Set-Content -LiteralPath $ARQUIVO_CONFIG -Value $linhas -Encoding UTF8
    if ($novaConfig) { Escrever-Ok "configuração criada: $ARQUIVO_CONFIG (senhas novas)" } else { Escrever-Ok "configuração mantida: $ARQUIVO_CONFIG" }
  }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '3. Serviços em execução e portas'
  $pastaBackupMigracao = ''
  if ($MigrarDoDocker) {
    $conteiner = "$PROJETO_COMPOSE-banco-1"
    $projetoDocker = $PROJETO_COMPOSE
    if ($simular) {
      Escrever-Simulacao "exportaria as bases loja e mes do contêiner $conteiner para $PASTA_BACKUP\<data-hora> e rodaria docker compose -p $PROJETO_COMPOSE down (ou -p $PROJETO_COMPOSE_ANTIGO, se a pilha tiver o nome antigo; sem apagar o volume)"
    } else {
      if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { $env:Path += ";$(Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin')" }
      $ErrorActionPreference = 'Continue'
      $estado = (docker inspect -f '{{.State.Running}}' $conteiner 2>$null)
      if ("$estado".Trim() -ne 'true') {
        # pilha subida com o nome antigo do projeto (até a v1.0.1)
        $antigo = "$PROJETO_COMPOSE_ANTIGO-banco-1"
        if ("$(docker inspect -f '{{.State.Running}}' $antigo 2>$null)".Trim() -eq 'true') { $conteiner = $antigo; $projetoDocker = $PROJETO_COMPOSE_ANTIGO; $estado = 'true' }
      }
      $ErrorActionPreference = 'Stop'
      if ("$estado".Trim() -ne 'true') { throw "o contêiner $conteiner não está rodando (o Docker Desktop está aberto?). Nada foi mudado." }
      $pastaBackupMigracao = Join-Path $PASTA_BACKUP ("docker-" + (Get-Date -Format 'yyyy-MM-dd_HHmmss'))
      New-Item -ItemType Directory -Force -Path $pastaBackupMigracao | Out-Null
      foreach ($b in @('loja', 'mes')) {
        $arquivo = Join-Path $pastaBackupMigracao "$b.sql"
        & cmd /c "docker exec $conteiner mysqldump -uroot -ploja-root --single-transaction --no-tablespaces --set-gtid-purged=OFF --default-character-set=utf8mb4 $b > `"$arquivo`" 2>nul"
        if ($LASTEXITCODE -ne 0 -or -not (Select-String -LiteralPath $arquivo -Pattern '^-- Dump completed' -Quiet)) { throw "a exportação da base $b falhou. Nada foi mudado." }
        Escrever-Ok "base $b exportada: $arquivo"
      }
      $ErrorActionPreference = 'Continue'
      & docker compose -p $projetoDocker down 2>&1 | ForEach-Object { Write-Host "   | $_" }
      $codigo = $LASTEXITCODE
      $ErrorActionPreference = 'Stop'
      if ($codigo -ne 0) { throw "docker compose down falhou (código $codigo). O backup está em $pastaBackupMigracao." }
      Escrever-Ok "contêineres parados (o volume $VOLUME_BANCO_DOCKER continua guardado)"
      $Restaurar = $pastaBackupMigracao
    }
  }
  $falhas = Parar-Servicos -simular:$simular
  if ($falhas.Count) { throw "não consegui parar: $($falhas -join ', ')" }
  $checar = @(@{ N = 'Loja'; P = $portaLoja; S = $SERVICO_LOJA }, @{ N = 'MES'; P = $portaMes; S = $SERVICO_MES }, @{ N = 'gateway'; P = $portaGateway; S = $SERVICO_GATEWAY })
  if (-not (Servico-Existe $SERVICO_BANCO)) { $checar += @{ N = 'MariaDB'; P = $portaBanco; S = $SERVICO_BANCO } }
  $ocupadas = 0
  foreach ($c in $checar) {
    # na simulação os serviços não param: a porta ocupada pelo próprio serviço não é problema
    if ($simular -and (Get-Service $c.S -ErrorAction SilentlyContinue).Status -eq 'Running') { continue }
    $dono = Dono-Da-Porta $c.P
    # logo depois do docker compose down, o Docker Desktop ainda solta as portas por alguns segundos
    $limite = (Get-Date).AddSeconds($(if ($pastaBackupMigracao) { 30 } else { 0 }))
    while ($dono -and (Get-Date) -lt $limite) { Start-Sleep -Seconds 1; $dono = Dono-Da-Porta $c.P }
    if ($dono) {
      $dica = if ($dono.Nome -match 'docker|com\.docker|wslrelay|vpnkit') { ' É a instalação antiga no Docker: rode parar.bat -Docker (ou instalar.bat -MigrarDoDocker para trazer os dados).' } else { ' Feche o programa ou troque a porta (-PortaLoja/-PortaMes).' }
      $ocupadas++
      if ($simular) { Escrever-Aviso "a porta $($c.P) ($($c.N)) está em uso por $($dono.Nome) (PID $($dono.Pid)).$dica" }
      else { throw "a porta $($c.P) ($($c.N)) está em uso por $($dono.Nome) (PID $($dono.Pid)).$dica" }
    }
  }
  if ($ocupadas -eq 0) { Escrever-Ok 'portas livres' }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo "4. Programa em $Destino"
  $bin = Join-Path $Destino 'runtime\mariadb\bin'
  function Espelhar($de, $para) {
    & robocopy $de $para /MIR /NFL /NDL /NJH /NJS /NP /R:2 /W:2 /XJ | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "a cópia de $de para $para falhou (robocopy $LASTEXITCODE)" }
  }
  $versaoMariadbInstalada = (Ler-Env (Join-Path $Destino 'VERSAO.txt'))['mariadb']
  $trocarMariadb = (-not (Test-Path (Join-Path $bin 'mariadbd.exe'))) -or ($versaoMariadbInstalada -ne $versaoMariadb)
  if ($mesmaPasta) {
    Escrever-Ok 'rodando da pasta instalada: nada a copiar'
  } elseif ($simular) {
    Escrever-Simulacao "copiaria app, runtime\node, runtime\winsw, scripts, supervisório, ícones e manuais para $Destino"
    if ($trocarMariadb) { Escrever-Simulacao "copiaria o MariaDB $versaoMariadb (instalado: '$versaoMariadbInstalada')" }
  } else {
    New-Item -ItemType Directory -Force -Path $Destino | Out-Null
    # as junções do node_modules\@aupro saem antes do espelho (o robocopy não as segue nem as apaga com /XJ)
    $aupro = Join-Path $Destino 'app\node_modules\@aupro'
    if (Test-Path $aupro) { Get-ChildItem -LiteralPath $aupro -Force | ForEach-Object { cmd /c rmdir "$($_.FullName)" | Out-Null } }
    Espelhar (Join-Path $origemPacote 'app') (Join-Path $Destino 'app')
    Espelhar (Join-Path $origemPacote 'runtime\node') (Join-Path $Destino 'runtime\node')
    Espelhar (Join-Path $origemPacote 'runtime\winsw') (Join-Path $Destino 'runtime\winsw')
    if ($trocarMariadb) {
      if ((Get-Service $SERVICO_BANCO -ErrorAction SilentlyContinue).Status -eq 'Running') {
        Stop-Service $SERVICO_BANCO -Force; (Get-Service $SERVICO_BANCO).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(60))
      }
      Espelhar (Join-Path $origemPacote 'runtime\mariadb') (Join-Path $Destino 'runtime\mariadb')
      Escrever-Ok "MariaDB $versaoMariadb copiado"
    }
    foreach ($pasta in @('scripts', 'supervisorio', 'icones', 'manuais')) {
      if (Test-Path (Join-Path $origemPacote $pasta)) { Espelhar (Join-Path $origemPacote $pasta) (Join-Path $Destino $pasta) }
    }
    Get-ChildItem -LiteralPath $origemPacote -File | Where-Object { $_.Extension -in '.bat', '.txt' } |
      ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $Destino -Force }
    Escrever-Ok "programa copiado ($versao)"
  }
  if (-not $simular) {
    # workspaces: junções node_modules\@aupro\<nome> -> packages\<nome> e apps\<nome> (o Node segue o caminho real)
    $aupro = New-Item -ItemType Directory -Force -Path (Join-Path $Destino 'app\node_modules\@aupro')
    foreach ($p in @('packages\dominio', 'packages\contrato-clp', 'packages\servidor', 'packages\interface', 'apps\loja', 'apps\mes', 'apps\gateway')) {
      $link = Join-Path $aupro (Split-Path -Leaf $p)
      if (Test-Path $link) { cmd /c rmdir "$link" | Out-Null }
      New-Item -ItemType Junction -Path $link -Target (Join-Path $Destino "app\$p") | Out-Null
    }
  }
  $node = Join-Path $Destino 'runtime\node\node.exe'

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo "5. Banco (serviço $SERVICO_BANCO, MariaDB $versaoMariadb)"
  $meuIni = Join-Path $PASTA_MARIADB 'my.ini'
  function Ajustar-Ini($caminho, $secao, $valores) {
    $linhas = [Collections.Generic.List[string]](Get-Content -LiteralPath $caminho)
    $inicio = $linhas.IndexOf("[$secao]")
    if ($inicio -lt 0) { $linhas.Add("[$secao]"); $inicio = $linhas.Count - 1 }
    foreach ($k in $valores.Keys) {
      $fim = $linhas.Count
      for ($i = $inicio + 1; $i -lt $linhas.Count; $i++) { if ($linhas[$i] -match '^\[') { $fim = $i; break } }
      $achou = $false
      for ($i = $inicio + 1; $i -lt $fim; $i++) {
        if ($linhas[$i] -match "^\s*$([regex]::Escape($k))\s*=") { $linhas[$i] = "$k=$($valores[$k])"; $achou = $true }
      }
      if (-not $achou) { $linhas.Insert($fim, "$k=$($valores[$k])") }
    }
    [IO.File]::WriteAllLines($caminho, $linhas)
  }
  $env:MYSQL_PWD = $novos['SENHA_BANCO_ROOT']   # senha do root só no ambiente deste processo
  function Rodar-Sql($argumentos) {
    $ErrorActionPreference = 'Continue'
    $saida = & (Join-Path $bin 'mariadb.exe') -uroot --host=127.0.0.1 "-P$portaBanco" --default-character-set=utf8mb4 @argumentos 2>&1
    $codigo = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($codigo -ne 0) { throw "mariadb $($argumentos -join ' '): $($saida -join ' ')" }
    return $saida
  }
  if ($simular) {
    if (Servico-Existe $SERVICO_BANCO) { Escrever-Simulacao "o serviço $SERVICO_BANCO já existe: seria mantido (dados em $PASTA_MARIADB)" }
    elseif (Test-Path $meuIni) { Escrever-Simulacao "recriaria o serviço $SERVICO_BANCO com os dados que já estão em $PASTA_MARIADB" }
    else { Escrever-Simulacao "mariadb-install-db --datadir=$PASTA_MARIADB --service=$SERVICO_BANCO --port=$portaBanco (base nova)" }
    Escrever-Simulacao 'rodaria o docker\banco\01-bases.sql (bases loja e mes, um usuário para cada) e gravaria as senhas'
    if ($Restaurar -or $MigrarDoDocker) { Escrever-Simulacao 'importaria loja.sql e mes.sql (substitui as bases)' }
  } else {
    if (-not (Servico-Existe $SERVICO_BANCO)) {
      if (Test-Path $meuIni) {
        # dados de uma instalação anterior (desinstalada sem apagar os dados): só recria o serviço
        & (Join-Path $bin 'mariadbd.exe') --install $SERVICO_BANCO "--defaults-file=$meuIni" | Out-Null
        if (-not (Servico-Existe $SERVICO_BANCO)) { throw "não consegui recriar o serviço $SERVICO_BANCO" }
        Escrever-Ok "serviço $SERVICO_BANCO recriado com os dados de $PASTA_MARIADB"
      } else {
        if ((Test-Path $PASTA_MARIADB) -and (Get-ChildItem -LiteralPath $PASTA_MARIADB -Force | Select-Object -First 1)) {
          throw "a pasta $PASTA_MARIADB não está vazia e não tem my.ini: confira e esvazie-a (ou mova) antes de instalar."
        }
        $ErrorActionPreference = 'Continue'
        $saida = & (Join-Path $bin 'mariadb-install-db.exe') "--datadir=$PASTA_MARIADB" "--service=$SERVICO_BANCO" "--port=$portaBanco" "--password=$($novos['SENHA_BANCO_ROOT'])" --silent 2>&1
        $codigo = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($codigo -ne 0) { throw "mariadb-install-db falhou (código $codigo): $($saida -join ' ')" }
        Escrever-Ok "base de dados criada em $PASTA_MARIADB"
      }
    }
    Ajustar-Ini $meuIni 'mysqld' ([ordered]@{
        'port' = $portaBanco; 'bind-address' = '127.0.0.1'; 'character-set-server' = 'utf8mb4'; 'skip-name-resolve' = 'ON'
        'log-error' = ((Join-Path $PASTA_LOGS 'mariadb.err') -replace '\\', '/')
      })
    Ajustar-Ini $meuIni 'client' ([ordered]@{ 'port' = $portaBanco })
    # dados: administradores, SYSTEM e a conta virtual do serviço; o log de erro vai para a pasta de logs
    $contaBanco = "NT SERVICE\$SERVICO_BANCO"
    & icacls $PASTA_MARIADB /inheritance:r /grant:r '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-18:(OI)(CI)F' "${contaBanco}:(OI)(CI)F" | Out-Null
    & icacls $PASTA_LOGS /grant "${contaBanco}:(OI)(CI)M" '*S-1-5-19:(OI)(CI)M' | Out-Null
    & sc.exe config $SERVICO_BANCO start= auto DisplayName= 'AUPRO4000 MariaDB' | Out-Null
    & sc.exe description $SERVICO_BANCO 'Banco da Loja e do MES da AUPRO4000 (bases loja e mes), só em 127.0.0.1' | Out-Null
    & sc.exe failure $SERVICO_BANCO reset= 3600 actions= restart/5000/restart/10000/restart/30000 | Out-Null
    $s = Get-Service $SERVICO_BANCO
    if ($s.Status -eq 'Running') { Restart-Service $SERVICO_BANCO -Force } else { Start-Service $SERVICO_BANCO }
    $limite = (Get-Date).AddMinutes(2)
    while ($true) {
      $ErrorActionPreference = 'Continue'
      & (Join-Path $bin 'mariadb-admin.exe') -uroot --host=127.0.0.1 "-P$portaBanco" ping --silent *> $null
      $pronto = ($LASTEXITCODE -eq 0)
      $ErrorActionPreference = 'Stop'
      if ($pronto) { break }
      if ((Get-Date) -gt $limite) { throw "o MariaDB não respondeu em 127.0.0.1:$portaBanco (veja $PASTA_LOGS\mariadb.err)" }
      Start-Sleep -Seconds 2
    }
    Escrever-Ok "MariaDB no ar (127.0.0.1:$portaBanco)"
    if ($trocarMariadb -and -not $novaConfig) {
      $ErrorActionPreference = 'Continue'
      & (Join-Path $bin 'mariadb-upgrade.exe') -uroot --host=127.0.0.1 "-P$portaBanco" --silent *> $null
      $ErrorActionPreference = 'Stop'
    }
    # bases e usuários: o mesmo script do Docker; depois as senhas desta instalação
    $sqlBases = (Join-Path $Destino 'app\docker\banco\01-bases.sql') -replace '\\', '/'
    Rodar-Sql @('-e', "source $sqlBases") | Out-Null
    Rodar-Sql @('-e', ("ALTER USER 'loja'@'%' IDENTIFIED BY '{0}'; ALTER USER 'mes'@'%' IDENTIFIED BY '{1}'; FLUSH PRIVILEGES;" -f $novos['SENHA_BANCO_LOJA'], $novos['SENHA_BANCO_MES'])) | Out-Null
    Escrever-Ok 'bases loja e mes e os dois usuários conferidos (docker\banco\01-bases.sql)'
    if ($Restaurar) {
      foreach ($b in @('loja', 'mes')) {
        $arquivo = Join-Path $Restaurar "$b.sql"
        if (-not (Test-Path $arquivo)) { Escrever-Aviso "sem $b.sql em $Restaurar (base $b mantida)"; continue }
        # comentários de versão do MySQL 8 (/*!80016 ... */) que o MariaDB executaria: fora
        $texto = [IO.File]::ReadAllText($arquivo)
        $limpo = [regex]::Replace($texto, '/\*!80\d{3}[^*]*\*/', '')
        $temporario = Join-Path $PASTA_BACKUP "importar-$b.sql"
        [IO.File]::WriteAllText($temporario, $limpo, (New-Object Text.UTF8Encoding $false))
        Rodar-Sql @($b, '-e', "source $($temporario -replace '\\', '/')") | Out-Null
        Remove-Item -LiteralPath $temporario -Force
        Escrever-Ok "base $b importada de $arquivo"
      }
    }
  }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '6. Serviços da Loja, do MES e do gateway'
  $pastaServicos = Join-Path $Destino 'servicos'
  $clp = [ordered]@{}
  foreach ($k in @('CLP_DRIVER', 'CLP_IP', 'CLP_RACK', 'CLP_SLOT', 'CLP_DB_MES', 'CLP_DB_PROCESSO')) { if ($novos[$k]) { $clp[$k] = $novos[$k] } }
  function X($texto) { return [Security.SecurityElement]::Escape("$texto") }
  function Juntar($a, $b) { $r = [ordered]@{}; foreach ($k in $a.Keys) { $r[$k] = $a[$k] }; foreach ($k in $b.Keys) { $r[$k] = $b[$k] }; return $r }
  $definicoes = @(
    @{ Id = $SERVICO_GATEWAY; Nome = 'AUPRO4000 Gateway'; Script = 'apps\gateway\src\main.ts'
      Descricao = "Gateway da AUPRO4000: o único que fala com o CLP (S7). Só em 127.0.0.1:$portaGateway, só para o MES."
      Env = (Juntar ([ordered]@{ PORTA = $portaGateway; HOST = '127.0.0.1' }) $clp) },
    @{ Id = $SERVICO_MES; Nome = 'AUPRO4000 MES'; Script = 'apps\mes\api\main.ts'
      Descricao = "MES da AUPRO4000 (fila, bancada, qualidade, indicadores), porta $portaMes."
      Env = (Juntar ([ordered]@{ PORTA = $portaMes; GATEWAY_URL = "http://127.0.0.1:$portaGateway"; LOJA_URL_PUBLICA = "$($novos['LOJA_URL_PUBLICA'])"; LOJA_PORTA_PUBLICA = $portaLoja
        BANCO_HOST = '127.0.0.1'; BANCO_PORTA = $portaBanco; BANCO_USUARIO = 'mes'; BANCO_SENHA = $novos['SENHA_BANCO_MES']; BANCO_NOME = 'mes' }) $clp) },
    @{ Id = $SERVICO_LOJA; Nome = 'AUPRO4000 Loja'; Script = 'apps\loja\api\main.ts'
      Descricao = "Loja (ERP) da AUPRO4000 (vitrine, pedidos, faturas, catálogo), porta $portaLoja."
      Env = [ordered]@{ PORTA = $portaLoja; MES_URL = "http://127.0.0.1:$portaMes"; MES_URL_PUBLICA = "$($novos['MES_URL_PUBLICA'])"; MES_PORTA_PUBLICA = $portaMes
        BANCO_HOST = '127.0.0.1'; BANCO_PORTA = $portaBanco; BANCO_USUARIO = 'loja'; BANCO_SENHA = $novos['SENHA_BANCO_LOJA']; BANCO_NOME = 'loja' } }
  )
  foreach ($d in $definicoes) {
    if ($simular) {
      Escrever-Simulacao "serviço $($d.Id): node $($d.Script) (LocalService, automático, depois do $SERVICO_BANCO, reinício em falha, logs em $PASTA_LOGS)"
      continue
    }
    New-Item -ItemType Directory -Force -Path $pastaServicos | Out-Null
    $exe = Join-Path $pastaServicos "$($d.Id).exe"
    $xml = Join-Path $pastaServicos "$($d.Id).xml"
    if (Servico-Existe $d.Id) {
      if (Test-Path $exe) { & $exe uninstall | Out-Null } else { & sc.exe delete $d.Id | Out-Null }
      $limite = (Get-Date).AddSeconds(30)
      while ((Servico-Existe $d.Id) -and (Get-Date) -lt $limite) { Start-Sleep -Milliseconds 500 }
      if (Servico-Existe $d.Id) { throw "o serviço $($d.Id) antigo não saiu (feche o services.msc e rode de novo)" }
    }
    Copy-Item -LiteralPath (Join-Path $Destino 'runtime\winsw\WinSW-x64.exe') -Destination $exe -Force
    $envXml = ($d.Env.Keys | ForEach-Object { "  <env name=`"$_`" value=`"$(X $d.Env[$_])`"/>" }) -join "`r`n"
    $conteudo = @"
<?xml version="1.0" encoding="utf-8"?>
<!-- Gerado pelo instalar.bat da AUPRO4000: não edite (rodar o instalador de novo refaz). Configuração em $(X $ARQUIVO_CONFIG). -->
<service>
  <id>$($d.Id)</id>
  <name>$(X $d.Nome)</name>
  <description>$(X $d.Descricao)</description>
  <executable>$(X $node)</executable>
  <arguments>"$(X (Join-Path $Destino "app\$($d.Script)"))"</arguments>
  <workingdirectory>$(X (Join-Path $Destino 'app'))</workingdirectory>
  <startmode>Automatic</startmode>
  <depend>$SERVICO_BANCO</depend>
  <serviceaccount>
    <domain>NT AUTHORITY</domain>
    <user>LocalService</user>
  </serviceaccount>
  <onfailure action="restart" delay="5 sec"/>
  <onfailure action="restart" delay="10 sec"/>
  <onfailure action="restart" delay="30 sec"/>
  <resetfailure>1 hour</resetfailure>
  <stoptimeout>15 sec</stoptimeout>
  <logpath>$(X $PASTA_LOGS)</logpath>
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold>
    <keepFiles>5</keepFiles>
  </log>
$envXml
</service>
"@
    [IO.File]::WriteAllText($xml, $conteudo, (New-Object Text.UTF8Encoding $false))
    # o XML tem a senha do banco: só administradores, SYSTEM e a conta do serviço (LocalService) leem
    & icacls $xml /inheritance:r /grant:r '*S-1-5-32-544:F' '*S-1-5-18:F' '*S-1-5-19:R' | Out-Null
    $ErrorActionPreference = 'Continue'
    $saida = & $exe install 2>&1
    $codigo = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($codigo -ne 0 -or -not (Servico-Existe $d.Id)) {
      # sem a conta LocalService (política da máquina, por exemplo): tenta com a conta padrão (LocalSystem)
      Escrever-Aviso "o serviço $($d.Id) não instalou com a conta LocalService ($($saida -join ' ')); tentando com a conta do sistema."
      $conteudo = [regex]::Replace($conteudo, '(?s)\s*<serviceaccount>.*?</serviceaccount>', '')
      [IO.File]::WriteAllText($xml, $conteudo, (New-Object Text.UTF8Encoding $false))
      $ErrorActionPreference = 'Continue'
      $saida = & $exe install 2>&1
      $codigo = $LASTEXITCODE
      $ErrorActionPreference = 'Stop'
      if ($codigo -ne 0 -or -not (Servico-Existe $d.Id)) { throw "o WinSW não instalou o serviço $($d.Id) (código $codigo): $($saida -join ' ')" }
    }
    Escrever-Ok "serviço $($d.Id) instalado"
  }
  if (-not $simular) {
    foreach ($id in @($SERVICO_GATEWAY, $SERVICO_MES, $SERVICO_LOJA)) {
      Start-Service -Name $id
      Escrever-Ok "$id iniciado"
    }
    $okMes = Esperar-Http 'MES' "http://localhost:$portaMes/api/saude"
    $okLoja = Esperar-Http 'Loja' "http://localhost:$portaLoja/api/saude"
    if (-not ($okMes -and $okLoja)) { Write-Host "   Veja os logs em $PASTA_LOGS ($SERVICO_MES.out.log, $SERVICO_MES.err.log, ...)." }
    # portas e pastas para o abrir.bat e para quem consulta (sem senha)
    [ordered]@{
      versao = $(if ($versaoProduto) { $versaoProduto } else { $versao }); pacote = $versao
      data = $infoVersao['data']; commit = $infoVersao['commit']; programa = $Destino; dados = $PASTA_DADOS; logs = $PASTA_LOGS
      portaLoja = $portaLoja; portaMes = $portaMes; portaGateway = $portaGateway; portaBanco = $portaBanco
      instaladoEm = (Get-Date -Format 's')
    } | ConvertTo-Json | Set-Content -LiteralPath $ARQUIVO_INSTALACAO -Encoding UTF8
  }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '7. Firewall do Windows (acesso dos outros computadores)'
  if ($SemFirewall) { Write-Host '   Pulado (-SemFirewall).' }
  else { Liberar-Firewall $portaLoja $portaMes -simular:$simular }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '8. Supervisório BlueplantX'
  $supervisorioOk = $false; $supervisorioPendente = $false; $supervisorioFalhou = $false
  if ($SemSupervisorio) {
    Write-Host '   Pulado (-SemSupervisorio).'
  } elseif (-not (BlueplantX-Instalado)) {
    Escrever-Aviso "o BlueplantX 10.1 não está instalado ($PASTA_BLUEPLANT_BP): supervisório não instalado."
    Write-Host '   Instale o BlueplantX 10.1.5 (Altus), ative a licença de Runtime e rode o instalar.bat de novo.'
    $supervisorioPendente = $true
  } else {
    $argumentos = @{ JuntoComLojaMes = $true; Passo = '8'; PortaLoja = $portaLoja; PortaMes = $portaMes }
    foreach ($k in @('ComServico', 'SemFirewall', 'Substituir', 'ManterSolucao')) {
      if ((Get-Variable -Name $k -ValueOnly)) { $argumentos[$k] = $true }
    }
    if ($simular) { $argumentos.WhatIf = $true }
    if ($TesteSemDotnet) { $argumentos.TesteSemDotnet = $true }
    & (Join-Path $PSScriptRoot 'instalar-supervisorio.ps1') @argumentos
    if ($LASTEXITCODE -eq 0) { $supervisorioOk = $true } else { $supervisorioFalhou = $true }
  }

  # ------------------------------------------------------------------------------------------------------------
  Escrever-Passo '9. Atalhos na área de trabalho'
  if ($SemAtalhos) {
    Write-Host '   Pulado (-SemAtalhos).'
  } else {
    $pastaAtalhosFinal = if ($PastaAtalhos) { $PastaAtalhos } else { [Environment]::GetFolderPath('CommonDesktopDirectory') }
    $pastaIcones = Join-Path $Destino 'icones'
    if ($simular -and -not (Test-Path -LiteralPath $pastaIcones)) { $pastaIcones = Join-Path $origemPacote 'icones' }
    # Supervisório: instalado agora ou antes (o script de abertura está lá); sem ele, o atalho não é criado
    $abrirSupervisorio = Join-Path $PASTA_APOIO_SUPERVISORIO 'abrir-supervisorio.ps1'
    if (-not ($supervisorioOk -or (Test-Path -LiteralPath $abrirSupervisorio))) { $abrirSupervisorio = $null }
    Criar-Atalhos $pastaAtalhosFinal $pastaIcones "http://localhost:$portaLoja/" "http://localhost:$portaMes/" $abrirSupervisorio -simular:$simular
  }

  Escrever-Passo '10. Endereços'
  Mostrar-Enderecos $portaLoja $portaMes
  if ($supervisorioOk) { Write-Host '   Supervisório:  telas pelo atalho AUPRO4000 Supervisório; navegador http://localhost:3101/html5/' }
  Write-Host ''
  Write-Host '   Abrir: atalhos na área de trabalho ou abrir.bat     Parar: parar.bat     Desinstalar: desinstalar.bat (os dados ficam)'
  Write-Host "   Os serviços sobem sozinhos com o Windows. Logs: $PASTA_LOGS"
  if ($pastaBackupMigracao) { Write-Host "   Backup do Docker: $pastaBackupMigracao (o volume do Docker também ficou guardado)" }
  if ($supervisorioPendente) {
    Write-Host ''
    Escrever-Aviso 'falta o supervisório: instale o BlueplantX 10.1.5 e rode o instalar.bat de novo.'
  }
  if ($supervisorioFalhou) {
    Write-Host ''
    Escrever-Erro 'o supervisório não ficou instalado por completo (veja o passo 8). A Loja e o MES estão instalados; corrija e rode o instalar.bat de novo.'
  }
  if (-not $simular -and -not ($okLoja -and $okMes)) { $codigoFinal = 1 }
  elseif ($supervisorioFalhou) { $codigoFinal = 1 }
  elseif ($supervisorioPendente -and -not $simular) { $codigoFinal = 3 }
} catch {
  Escrever-Erro $_.Exception.Message
  $codigoFinal = 1
}
if ($Elevado) { Terminar-Log $Log $codigoFinal }
exit $codigoFinal
