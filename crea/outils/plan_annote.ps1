# Plan du circuit annoté : nom des zones, sens de la course, légende.
# Exemple : .\plan_annote.ps1 -Dossier ..\niveaux\recif-bonbon
param(
  [Parameter(Mandatory = $true)][string]$Dossier,
  [string]$Titre = "RÉCIF BONBON"
)
Add-Type -AssemblyName System.Drawing
function C([string]$hex, [int]$a = 255) { [System.Drawing.Color]::FromArgb($a, [System.Drawing.ColorTranslator]::FromHtml("#" + $hex)) }
function Police([string]$nom, [float]$taille) { New-Object System.Drawing.Font $nom, $taille, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel) }

$fond = [System.Drawing.Image]::FromFile((Join-Path $Dossier "plan.png"))
$image = New-Object System.Drawing.Bitmap 1920, 1080
$g = [System.Drawing.Graphics]::FromImage($image)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.DrawImage($fond, 0, 0, 1920, 1080)
$fond.Dispose()
$g.FillRectangle((New-Object System.Drawing.SolidBrush (C "1A0B4C" 45)), 0, 0, 1920, 1080)
$donnees = Get-Content -Raw -Encoding UTF8 (Join-Path $Dossier "plan_reperes.json") | ConvertFrom-Json

function Arrondi([float]$x, [float]$y, [float]$l, [float]$h, [float]$r) {
  $chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
  $chemin.AddArc($x, $y, 2 * $r, 2 * $r, 180, 90)
  $chemin.AddArc($x + $l - 2 * $r, $y, 2 * $r, 2 * $r, 270, 90)
  $chemin.AddArc($x + $l - 2 * $r, $y + $h - 2 * $r, 2 * $r, 2 * $r, 0, 90)
  $chemin.AddArc($x, $y + $h - 2 * $r, 2 * $r, 2 * $r, 90, 90)
  $chemin.CloseFigure()
  return $chemin
}
function Boite([float]$x, [float]$y, [float]$l, [float]$h) {
  $chemin = Arrondi $x $y $l $h 18
  $g.FillPath((New-Object System.Drawing.SolidBrush (C "1A0B4C" 225)), $chemin)
  $g.DrawPath((New-Object System.Drawing.Pen (C "FFE500"), 3), $chemin)
}

# --- sens de la course : flèche le long de la piste juste après le départ ----------------------
$trace = @($donnees.piste)
$fleche = [System.Drawing.PointF[]](2..9 | ForEach-Object { New-Object System.Drawing.PointF ([float]$trace[$_][0]), ([float]$trace[$_][1]) })
foreach ($trait in @(@("1A0B4C", 18), @("FFE500", 10))) {
  $stylo = New-Object System.Drawing.Pen (C $trait[0]), $trait[1]
  $stylo.CustomEndCap = New-Object System.Drawing.Drawing2D.AdjustableArrowCap 4, 4
  $stylo.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
  $g.DrawCurve($stylo, $fleche)
}

# --- étiquettes des zones (boîte placée à la main là où il n'y a pas de piste) -----------------------
$f1, $f2 = (Police "Segoe UI Black" 30), (Police "Segoe UI" 22)
function Etiquette([string]$cle, [string]$texte, [string]$sous, [float]$bx, [float]$by, $point = $null) {
  $p = if ($point) { $point } else { $donnees.reperes.$cle }
  if ($null -eq $p) { return }
  $px, $py = [float]$p[0], [float]$p[1]
  $l = [math]::Max($g.MeasureString($texte, $f1).Width, $g.MeasureString($sous, $f2).Width) + 34
  $h = if ($sous) { 84 } else { 54 }
  $bx = [math]::Min([math]::Max($bx, 20), 1900 - $l)
  # le trait part du repère vers le point le plus proche de la boîte
  $ax, $ay = [math]::Min([math]::Max($px, $bx), $bx + $l), [math]::Min([math]::Max($py, $by), $by + $h)
  $g.DrawLine((New-Object System.Drawing.Pen (C "FFFFFF"), 4), $px, $py, $ax, $ay)
  $g.FillEllipse((New-Object System.Drawing.SolidBrush (C "FFFFFF")), ($px - 10), ($py - 10), 20, 20)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "1A0B4C"), 4), ($px - 10), ($py - 10), 20, 20)
  Boite $bx $by $l $h
  $g.DrawString($texte, $f1, (New-Object System.Drawing.SolidBrush (C "FFE500")), ($bx + 16), ($by + 6))
  if ($sous) { $g.DrawString($sous, $f2, (New-Object System.Drawing.SolidBrush (C "FFFFFF")), ($bx + 17), ($by + 48)) }
}
# Un niveau peut fournir ses étiquettes, sa légende et son titre dans plan_etiquettes.json ; sinon, celles du Récif Bonbon.
$fichierEtiquettes = Join-Path $Dossier "plan_etiquettes.json"
$reglages = if (Test-Path $fichierEtiquettes) { Get-Content -Raw -Encoding UTF8 $fichierEtiquettes | ConvertFrom-Json } else { $null }
if ($reglages) {
  foreach ($e in @($reglages.etiquettes)) { Etiquette $e.cle $e.texte $e.sous $e.x $e.y $e.point }
  if ($reglages.titre) { $Titre = $reglages.titre }
} else {
  Etiquette "depart" "DÉPART / ARRIVÉE" "grande arche gonflable" 760 770
  Etiquette "anneaux" "ANNEAUX TURBO" "on passe dedans = boost" 60 30
  Etiquette "conque" "LE VILLAGE" "coquillage, oursin, phare-bouteille" 680 335
  Etiquette "canard" "LE CANARD ENGLOUTI" "clin d'œil à la borne Anatidae" 690 640
  Etiquette "coraux" "CORAUX GÉANTS" "virages larges" 1600 650
  Etiquette "algues" "FORÊT D'ALGUES" "ça ondule de partout" 30 560 @(240, 690)
}

# --- titre et légende ---------------------------------------------------------------------------
Boite 1290 22 610 132
$cheminTitre = New-Object System.Drawing.Drawing2D.GraphicsPath
$cheminTitre.AddString($Titre, (New-Object System.Drawing.FontFamily "Segoe UI Black"), 0, 66, (New-Object System.Drawing.PointF 1308, 26),
  [System.Drawing.StringFormat]::GenericTypographic)
$g.FillPath((New-Object System.Drawing.SolidBrush (C "FFE500")), $cheminTitre)
$g.DrawString("Plan du circuit · $($donnees.longueur) m · 3 tours · 6 coureurs", (Police "Segoe UI" 26), (New-Object System.Drawing.SolidBrush (C "FFFFFF")), 1310, 108)

$lignes = if ($reglages -and $reglages.legende) { @($reglages.legende) } else {
  @(@("FFC400", "Flèches au sol : accélération"), @("0FCFFE", "Anneaux : turbo"), @("F3EEFF", "Perles : à ramasser"),
    @("884AEB", "Bouées : bords de piste"))
}
$hauteurLegende = 26 + $lignes.Count * 47
$largeurLegende = 470
foreach ($ligne in $lignes) { $largeurLegende = [math]::Max($largeurLegende, $g.MeasureString($ligne[1], (Police "Segoe UI" 26)).Width + 110) }
Boite 28 (1050 - $hauteurLegende) $largeurLegende $hauteurLegende
for ($i = 0; $i -lt $lignes.Count; $i++) {
  $y = 1050 - $hauteurLegende + 20 + $i * 47
  $g.FillEllipse((New-Object System.Drawing.SolidBrush (C $lignes[$i][0])), 48, $y + 4, 28, 28)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "FFFFFF"), 2), 48, $y + 4, 28, 28)
  $g.DrawString($lignes[$i][1], (Police "Segoe UI" 26), (New-Object System.Drawing.SolidBrush (C "FFFFFF")), 90, $y)
}

$g.Dispose()
$sortie = Join-Path $Dossier "plan_annote.png"
$image.Save($sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $sortie"
