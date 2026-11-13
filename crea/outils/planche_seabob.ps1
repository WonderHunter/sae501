# Planche "comment chaque perso se tient au seabob" : 6 cases (rendu 3/4 avant de chaque perso sur son seabob).
# Exemple : .\planche_seabob.ps1 -Persos ..\persos -Sortie ..\seabob\seabob_prises.png
param(
  [Parameter(Mandatory = $true)][string]$Persos,
  [Parameter(Mandatory = $true)][string]$Sortie,
  [string]$Titre = "LE SEABOB : COMMENT ILS S'Y TIENNENT",
  [string]$SousTitre = "Nageoires, tentacules ou pinces sur les poignées des ailerons… et la langue sur la poignée du nez pour l'huître",
  [string]$Cases = "poisson-globe:POISSON-GLOBE:nageoires étirées|poisson-clown:POISSON-CLOWN:nageoires étirées|pieuvre:PIEUVRE:tentacules enroulées|blobfish:BLOBFISH:nageoires (toutes molles)|crabe:CRABE:pinces serrées|huitre:HUÎTRE:langue enroulée"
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

function Police([string]$nom, [float]$taille) { New-Object System.Drawing.Font $nom, $taille, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel) }
function Texte([string]$s, $police, [string]$hexa, [float]$x, [float]$y) { $g.DrawString($s, $police, (New-Object System.Drawing.SolidBrush (C $hexa)), $x, $y) }

Texte $Titre (Police "Segoe UI Black" 62) "FFE500" 46 18
Texte $SousTitre (Police "Segoe UI" 26) "C5FAFE" 52 100

$cadre = New-Object System.Drawing.Pen (C "884AEB"), 4
$nomPolice, $textePolice = (Police "Segoe UI Black" 26), (Police "Segoe UI" 24)
$liste = $Cases.Split("|")
for ($i = 0; $i -lt $liste.Count; $i++) {
  $dossier, $nom, $prise = $liste[$i].Split(":", 3)
  $x = 45 + ($i % 3) * 622
  $y = 160 + [math]::Floor($i / 3) * 450
  $img = [System.Drawing.Image]::FromFile((Join-Path $Persos "$dossier\$($dossier)_seabob.png"))
  # on garde le centre du rendu (3:2)
  $l = [int]($img.Width * 0.94); $h = [int]($l * 2 / 3)
  $source = New-Object System.Drawing.Rectangle ([int](($img.Width - $l) / 2)), ([int](($img.Height - $h) / 2)), $l, $h
  $g.DrawImage($img, (New-Object System.Drawing.Rectangle $x, $y, 600, 400), $source, [System.Drawing.GraphicsUnit]::Pixel)
  $img.Dispose()
  $g.DrawRectangle($cadre, $x, $y, 600, 400)
  Texte $nom $nomPolice "FFE500" $x ($y + 404)
  $largeur = $g.MeasureString($nom, $nomPolice).Width
  Texte "·  $prise" $textePolice "FFFFFF" ($x + $largeur) ($y + 406)
}

$g.Dispose()
$planche.Save($Sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $Sortie"
