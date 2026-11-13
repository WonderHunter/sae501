# Planche de présentation d'un perso : rendu principal, vues face / profil / dos, palette et notes.
# Exemple : .\planche.ps1 -Dossier ..\crabe -Nom crabe -Titre "CRABE" -Palette "F25C3B:carapace|1A0B4C:lunettes" -Notes "..."
param(
  [Parameter(Mandatory = $true)][string]$Dossier,
  [Parameter(Mandatory = $true)][string]$Nom,
  [Parameter(Mandatory = $true)][string]$Titre,
  [string]$SousTitre = "Concept perso : course sous-marine en 3D, style Fall Guys",
  [Parameter(Mandatory = $true)][string]$Palette,
  [string]$Notes = ""
)
Add-Type -AssemblyName System.Drawing
function C([string]$hex) { [System.Drawing.ColorTranslator]::FromHtml("#" + $hex) }

$planche = New-Object System.Drawing.Bitmap 1920, 1080
$g = [System.Drawing.Graphics]::FromImage($planche)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$tout = New-Object System.Drawing.Rectangle 0, 0, 1920, 1080
$g.FillRectangle((New-Object System.Drawing.Drawing2D.LinearGradientBrush $tout, (C "1A0B4C"), (C "48238A"), 45), $tout)

function Texte([string]$s, [string]$police, [float]$taille, [string]$hexa, [float]$x, [float]$y) {
  $f = New-Object System.Drawing.Font $police, $taille, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)
  $g.DrawString($s, $f, (New-Object System.Drawing.SolidBrush (C $hexa)), $x, $y)
}
function Image([string]$fichier, [int]$x, [int]$y, [int]$l, [int]$h) {
  $img = [System.Drawing.Image]::FromFile((Join-Path $Dossier $fichier))
  $g.DrawImage($img, $x, $y, $l, $h)
  $g.DrawRectangle((New-Object System.Drawing.Pen (C "884AEB"), 4), $x, $y, $l, $h)
  $img.Dispose()
}

Texte $Titre "Segoe UI Black" 70 "FFE500" 46 18
Texte $SousTitre "Segoe UI" 28 "C5FAFE" 52 112
Image "$($Nom)_rendu.png" 50 165 1248 702

$vues = @(@("vue_face.png", "FACE"), @("vue_profil.png", "PROFIL"), @("vue_dos.png", "DOS 3/4"))
for ($i = 0; $i -lt 3; $i++) {
  $y = 30 + $i * 345
  Image $vues[$i][0] 1440 ($y + 45) 290 290
  Texte $vues[$i][1] "Segoe UI Black" 30 "FFE500" 1440 $y
}

$couleurs = $Palette.Split("|")
for ($i = 0; $i -lt $couleurs.Count; $i++) {
  $hexa, $etiquette = $couleurs[$i].Split(":", 2)
  $x = 50 + $i * 157
  $c = C $hexa
  $g.FillRectangle((New-Object System.Drawing.SolidBrush $c), $x, 895, 145, 80)
  $clair = (0.299 * $c.R + 0.587 * $c.G + 0.114 * $c.B) -gt 150
  Texte $hexa "Segoe UI Black" 24 $(if ($clair) { "1A0B4C" } else { "FFFFFF" }) ($x + 10) 918
  Texte $etiquette "Segoe UI" 22 "C5FAFE" $x 985
}
Texte $Notes "Segoe UI" 24 "C5FAFE" 50 1030

$g.Dispose()
$sortie = Join-Path $Dossier "$($Nom)_planche.png"
$planche.Save($sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $sortie"
