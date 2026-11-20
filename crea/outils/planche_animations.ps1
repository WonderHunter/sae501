# Planche des animations d'un perso : une ligne par animation, 6 images par ligne (rendues par animer.py ... apercus).
# Exemple : .\planche_animations.ps1 -Dossier ..\persos\crabe -Titre "CRABE" -Lignes "Rouler:sur son seabob|Capacite:pince|Ulti:boomerang|Touche:touché"
param(
  [Parameter(Mandatory = $true)][string]$Dossier,
  [Parameter(Mandatory = $true)][string]$Titre,
  [Parameter(Mandatory = $true)][string]$Lignes
)
Add-Type -AssemblyName System.Drawing
function C([string]$hex) { [System.Drawing.ColorTranslator]::FromHtml("#" + $hex) }
$dossierAnim = Join-Path (Resolve-Path $Dossier) "animations"
$planche = New-Object System.Drawing.Bitmap 1920, 1080
$g = [System.Drawing.Graphics]::FromImage($planche)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$tout = New-Object System.Drawing.Rectangle 0, 0, 1920, 1080
$g.FillRectangle((New-Object System.Drawing.Drawing2D.LinearGradientBrush $tout, (C "1A0B4C"), (C "48238A"), 45), $tout)
$g.DrawString($Titre, (New-Object System.Drawing.Font "Segoe UI Black", 44), (New-Object System.Drawing.SolidBrush (C "FFE500")), 36, 14)
$g.DrawString("Animations pour le jeu : 6 images par animation, de gauche à droite", (New-Object System.Drawing.Font "Segoe UI", 18),
  (New-Object System.Drawing.SolidBrush (C "FFFFFF")), 40, 92)
$police = New-Object System.Drawing.Font "Segoe UI Black", 20
$sous = New-Object System.Drawing.Font "Segoe UI", 14
$i = 0
foreach ($ligne in $Lignes.Split("|")) {
  $nom, $texte = $ligne.Split(":", 2)
  $y = 140 + $i * 232
  $g.DrawString($nom.ToUpper(), $police, (New-Object System.Drawing.SolidBrush (C "FFE500")), 30, ($y + 70))
  $g.DrawString($texte, $sous, (New-Object System.Drawing.SolidBrush (C "FFFFFF")), (New-Object System.Drawing.RectangleF 30, ($y + 108), 210, 100))
  for ($k = 0; $k -lt 6; $k++) {
    $f = Join-Path $dossierAnim "$($nom)_$k.png"
    if (-not (Test-Path $f)) { continue }
    $img = [System.Drawing.Image]::FromFile($f)
    $g.DrawImage($img, (New-Object System.Drawing.Rectangle (250 + $k * 278), $y, 270, 222), (New-Object System.Drawing.Rectangle 75, 45, 330, 271), "Pixel")
    $img.Dispose()
  }
  $i++
}
$g.Dispose()
$sortie = Join-Path (Resolve-Path $Dossier) "animations.png"
$planche.Save($sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $sortie"