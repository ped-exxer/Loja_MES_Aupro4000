# Gera os ícones dos atalhos da AUPRO4000 (icones\loja.ico, mes.ico, supervisorio.ico), com a identidade Exxer:
# quadrado arredondado roxo (#8036C5, Purple Robot do MIV 2023), a letra do sistema em branco (L, M, S; fonte Liber
# Grotesque Bold, ou Segoe UI) e, nos tamanhos maiores, o "xx" da Exxer (docs\tools\manuais\identidade\xx_rx.png).
# Os .ico ficam no git e vão no pacote (scripts\montar-pacote.ps1); o instalar.bat os copia para
# C:\Program Files\AUPRO4000\icones. Só precisa rodar de novo para mudar o desenho.
#
# Parâmetros:
#   -Pasta <pasta>   onde gravar (padrão: icones\ na raiz do projeto)
#   -Previa          grava também um PNG de 256 px de cada ícone (para conferir)
#
# Códigos de saída: 0 gerados; 1 erro.
[CmdletBinding()]
param(
  [string]$Pasta = '',
  [switch]$Previa
)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
if (-not $Pasta) { $Pasta = Join-Path $raiz 'icones' }
Add-Type -AssemblyName System.Drawing

$roxo = [Drawing.Color]::FromArgb(255, 0x80, 0x36, 0xC5)
$tamanhos = @(16, 24, 32, 48, 64, 128, 256)
$icones = @(
  @{ Arquivo = 'loja.ico'; Letra = 'L' },
  @{ Arquivo = 'mes.ico'; Letra = 'M' },
  @{ Arquivo = 'supervisorio.ico'; Letra = 'S' }
)

# Fonte da letra: Liber Grotesque Bold (identidade Exxer), senão Segoe UI Bold
$colecao = New-Object Drawing.Text.PrivateFontCollection
$arquivoFonte = Join-Path $raiz 'docs\tools\manuais\fonts\LiberGrotesqueFamily-Bold.ttf'
$familia = $null
if (Test-Path -LiteralPath $arquivoFonte) {
  try { $colecao.AddFontFile($arquivoFonte); $familia = $colecao.Families[0] } catch { $familia = $null }
}
if (-not $familia) { $familia = New-Object Drawing.FontFamily 'Segoe UI' }

# "xx" da Exxer em branco (mantém só o alfa do PNG roxo)
$xx = $null
$arquivoXx = Join-Path $raiz 'docs\tools\manuais\identidade\xx_rx.png'
if (Test-Path -LiteralPath $arquivoXx) {
  $original = [Drawing.Image]::FromFile($arquivoXx)
  $xx = New-Object Drawing.Bitmap $original.Width, $original.Height
  for ($y = 0; $y -lt $original.Height; $y++) {
    for ($x = 0; $x -lt $original.Width; $x++) {
      $c = $original.GetPixel($x, $y)
      # fundo branco opaco (se houver) vira transparente; o roxo vira branco
      $a = if ($c.A -gt 0 -and $c.R -gt 240 -and $c.G -gt 240 -and $c.B -gt 240) { 0 } else { $c.A }
      $xx.SetPixel($x, $y, [Drawing.Color]::FromArgb($a, 255, 255, 255))
    }
  }
  $original.Dispose()
}

function Caminho-Arredondado($x, $y, $l, $raio) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath
  $d = $raio * 2
  $p.AddArc($x, $y, $d, $d, 180, 90)
  $p.AddArc($x + $l - $d, $y, $d, $d, 270, 90)
  $p.AddArc($x + $l - $d, $y + $l - $d, $d, $d, 0, 90)
  $p.AddArc($x, $y + $l - $d, $d, $d, 90, 90)
  $p.CloseFigure()
  return $p
}

function Desenhar($letra, $n) {
  $bmp = New-Object Drawing.Bitmap $n, $n, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $g = [Drawing.Graphics]::FromImage($bmp)
  $g.SmoothingMode = 'AntiAlias'; $g.InterpolationMode = 'HighQualityBicubic'; $g.PixelOffsetMode = 'HighQuality'
  $g.TextRenderingHint = 'AntiAliasGridFit'
  $g.Clear([Drawing.Color]::Transparent)
  $margem = [Math]::Max(0, [Math]::Floor($n * 0.03))
  $lado = $n - 2 * $margem
  $fundo = Caminho-Arredondado $margem $margem $lado ([Math]::Max(2, $lado * 0.2))
  $pincel = New-Object Drawing.SolidBrush $roxo
  $g.FillPath($pincel, $fundo)
  $comMarca = $xx -and $n -ge 48
  # letra: centralizada (um pouco acima e à esquerda quando há o "xx" no canto)
  $caminho = New-Object Drawing.Drawing2D.GraphicsPath
  $formato = [Drawing.StringFormat]::GenericTypographic
  $caminho.AddString($letra, $familia, [int][Drawing.FontStyle]::Bold, 100, (New-Object Drawing.PointF 0, 0), $formato)
  $caixa = $caminho.GetBounds()
  $alturaLetra = $lado * $(if ($comMarca) { 0.54 } else { 0.68 })
  $escala = $alturaLetra / $caixa.Height
  $cx = $n / 2; $cy = $n / 2
  if ($comMarca) { $cx = $n * 0.42; $cy = $n * 0.43 }
  $m = New-Object Drawing.Drawing2D.Matrix
  $m.Translate($cx, $cy)
  $m.Scale($escala, $escala)
  $m.Translate(-($caixa.X + $caixa.Width / 2), -($caixa.Y + $caixa.Height / 2))
  $caminho.Transform($m)
  $g.FillPath([Drawing.Brushes]::White, $caminho)
  if ($comMarca) {
    $t = $lado * 0.27
    $g.DrawImage($xx, (New-Object Drawing.RectangleF ($margem + $lado - $t - $lado * 0.06), ($margem + $lado - $t - $lado * 0.05), $t, $t))
  }
  $g.Dispose()
  return $bmp
}

# ICO com as imagens em PNG (aceito pelo Windows desde o Vista)
function Gravar-Ico($caminho, $imagens) {
  $pngs = @()
  foreach ($img in $imagens) {
    $ms = New-Object IO.MemoryStream
    $img.Save($ms, [Drawing.Imaging.ImageFormat]::Png)
    $pngs += , @{ N = $img.Width; Bytes = $ms.ToArray() }
    $ms.Dispose()
  }
  $fs = [IO.File]::Create($caminho)
  $w = New-Object IO.BinaryWriter $fs
  $w.Write([UInt16]0); $w.Write([UInt16]1); $w.Write([UInt16]$pngs.Count)
  $deslocamento = 6 + 16 * $pngs.Count
  foreach ($p in $pngs) {
    $lado = if ($p.N -ge 256) { 0 } else { $p.N }
    $w.Write([byte]$lado); $w.Write([byte]$lado); $w.Write([byte]0); $w.Write([byte]0)
    $w.Write([UInt16]1); $w.Write([UInt16]32)
    $w.Write([UInt32]$p.Bytes.Length); $w.Write([UInt32]$deslocamento)
    $deslocamento += $p.Bytes.Length
  }
  foreach ($p in $pngs) { $w.Write($p.Bytes) }
  $w.Close()
}

try {
  New-Item -ItemType Directory -Force -Path $Pasta | Out-Null
  foreach ($i in $icones) {
    $imagens = @($tamanhos | ForEach-Object { Desenhar $i.Letra $_ })
    $destino = Join-Path $Pasta $i.Arquivo
    Gravar-Ico $destino $imagens
    if ($Previa) { $imagens[-1].Save([IO.Path]::ChangeExtension($destino, '.png'), [Drawing.Imaging.ImageFormat]::Png) }
    $imagens | ForEach-Object { $_.Dispose() }
    Write-Host "   OK: $destino ($((Get-Item -LiteralPath $destino).Length) bytes)" -ForegroundColor Green
  }
  exit 0
} catch {
  Write-Host "   ERRO: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
