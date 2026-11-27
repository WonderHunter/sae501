# Bandeau en coin (haut gauche), en diagonale, sur une image : par défaut « EN DÉVELOPPEMENT » en rouge.
# Exemple : .\outils\bandeau.ps1 -Image promo\couverture_carree.png -Sortie promo\miniature_borne.png
param(
    [Parameter(Mandatory)] [string] $Image,
    [Parameter(Mandatory)] [string] $Sortie,
    [string] $Texte = ("EN D" + [char]0x00C9 + "VELOPPEMENT"),
    [string] $Couleur = "E5253A",
    [double] $Recul = 0.118,      # distance du centre du bandeau au coin, en part de la largeur
    [double] $Epaisseur = 0.062   # épaisseur du bandeau, en part de la largeur
)
Add-Type -AssemblyName System.Drawing
[Environment]::CurrentDirectory = $PWD.Path

$src = [System.Drawing.Image]::FromFile((Resolve-Path $Image))
$bmp = New-Object System.Drawing.Bitmap $src.Width, $src.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'; $g.InterpolationMode = 'HighQualityBicubic'
$g.DrawImage($src, 0, 0, $src.Width, $src.Height)
$src.Dispose()

$L = $bmp.Width
$c = $L * $Recul                 # centre du bandeau sur la diagonale (c, c)
$h = $L * $Epaisseur
$long = $L                       # assez long pour sortir de l'image des deux côtés
$rouge = [System.Drawing.ColorTranslator]::FromHtml("#$Couleur")
$fonce = [System.Drawing.Color]::FromArgb(255, [int]($rouge.R * 0.62), [int]($rouge.G * 0.62), [int]($rouge.B * 0.62))

$g.TranslateTransform($c, $c)
$g.RotateTransform(-45)

# ombre portée douce
for ($i = 1; $i -le 6; $i++) {
    $ombre = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(14, 0, 0, 0))
    $g.FillRectangle($ombre, -$long / 2, -$h / 2 + $h * 0.06 * $i, $long, $h)
    $ombre.Dispose()
}
# bandeau avec un léger dégradé (plus clair en haut, façon brillant) et deux liserés blancs
$rect = New-Object System.Drawing.RectangleF (-$long / 2), (-$h / 2), $long, $h
$degrade = New-Object System.Drawing.Drawing2D.LinearGradientBrush $rect, $rouge, $fonce, 90
$g.FillRectangle($degrade, $rect)
$filet = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(230, 255, 255, 255)), ($h * 0.045)
$g.DrawLine($filet, -$long / 2, -$h * 0.36, $long / 2, -$h * 0.36)
$g.DrawLine($filet, -$long / 2, $h * 0.36, $long / 2, $h * 0.36)

# texte centré, blanc, avec un contour sombre
$police = New-Object System.Drawing.FontFamily "Segoe UI Black"
$taille = $h * 0.42
$chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
$format = New-Object System.Drawing.StringFormat
$format.Alignment = 'Center'; $format.LineAlignment = 'Center'
$chemin.AddString($Texte, $police, 0, $taille, (New-Object System.Drawing.PointF 0, ($h * 0.02)), $format)
$contour = New-Object System.Drawing.Pen $fonce, ($h * 0.08)
$contour.LineJoin = 'Round'
$g.DrawPath($contour, $chemin)
$g.FillPath([System.Drawing.Brushes]::White, $chemin)

$g.Dispose()
$dossier = Split-Path -Parent ([IO.Path]::GetFullPath($Sortie))
if (-not (Test-Path $dossier)) { New-Item -ItemType Directory -Force $dossier | Out-Null }
$bmp.Save([IO.Path]::GetFullPath($Sortie), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output "Bandeau pose : $Sortie"
