# Profil d'altitude d'un circuit 3D : la piste monte et descend, passe sous l'eau puis à la surface.
# Lit plan_reperes.json (profil, zones, marques, anneaux) et écrit profil.png dans le dossier du niveau.
# Exemple : .\profil.ps1 -Dossier ..\niveaux\volcan-plouf -Titre "VOLCAN PLOUF"
param(
  [Parameter(Mandatory = $true)][string]$Dossier,
  [string]$Titre = "PROFIL DU CIRCUIT"
)
Add-Type -AssemblyName System.Drawing
function C([string]$hex, [int]$a = 255) { [System.Drawing.Color]::FromArgb($a, [System.Drawing.ColorTranslator]::FromHtml("#" + $hex)) }
function Police([string]$nom, [float]$taille) { New-Object System.Drawing.Font $nom, $taille, ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel) }
function Pinceau([string]$hex, [int]$a = 255) { New-Object System.Drawing.SolidBrush (C $hex $a) }
function Degrade([float]$haut, [float]$bas, [string]$c1, [string]$c2) {
  New-Object System.Drawing.Drawing2D.LinearGradientBrush (New-Object System.Drawing.PointF 0, ($haut - 1)), (New-Object System.Drawing.PointF 0, ($bas + 1)), (C $c1), (C $c2)
}

$donnees = Get-Content -Raw -Encoding UTF8 (Join-Path $Dossier "plan_reperes.json") | ConvertFrom-Json
$longueurTour = [float]$donnees.longueur
$image = New-Object System.Drawing.Bitmap 1920, 1080
$g = [System.Drawing.Graphics]::FromImage($image)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.FillRectangle((Degrade 0 1080 "1A0B4C" "48238A"), 0, 0, 1920, 1080)

# --- cadre du graphique -------------------------------------------------------------------------
$x0, $x1, $y0, $y1 = 170, 1820, 300, 930
$zmax, $zmin = 6.0, -34.0
function X([float]$s) { $x0 + $s / $longueurTour * ($x1 - $x0) }
function Y([float]$z) { $y0 + ($zmax - $z) / ($zmax - $zmin) * ($y1 - $y0) }
$surface = Y 0
$g.FillRectangle((Degrade $y0 $surface "C5FAFE" "7FD3F5"), $x0, $y0, ($x1 - $x0), ($surface - $y0))
$g.FillRectangle((Degrade $surface $y1 "2EE6E0" "0A3F8F"), $x0, $surface, ($x1 - $x0), ($y1 - $surface))

# sable sous la piste
$profil = @($donnees.profil)
$points = New-Object System.Collections.Generic.List[System.Drawing.PointF]
foreach ($p in $profil) { $points.Add((New-Object System.Drawing.PointF (X $p[0]), (Y $p[1]))) }
$points.Add((New-Object System.Drawing.PointF $x1, (Y $profil[0][1])))
$sol = New-Object System.Collections.Generic.List[System.Drawing.PointF]
$sol.AddRange($points)
$sol.Add((New-Object System.Drawing.PointF $x1, $y1))
$sol.Add((New-Object System.Drawing.PointF $x0, $y1))
$g.FillPolygon((Degrade $y0 $y1 "FFF3D9" "D2B888"), $sol.ToArray())

# ligne de surface
$tirets = New-Object System.Drawing.Pen (C "FFFFFF" 230), 4
$tirets.DashPattern = @(4, 3)
$g.DrawLine($tirets, $x0, $surface, $x1, $surface)

# zones : séparations et noms au-dessus du graphique
$noms = @{ depart = "DÉPART"; jardin = "JARDIN DE CORAIL"; faille = "LA FAILLE"; remontee = "REMONTÉE"; lagon = "LE LAGON"; passe = "LA PASSE" }
$fz = Police "Segoe UI Black" 24
$fine = New-Object System.Drawing.Pen (C "FFFFFF" 110), 2
$fine.DashPattern = @(3, 4)
foreach ($z in @($donnees.zones)) {
  $xa, $xb = (X ([float]$z[1] * $longueurTour)), (X ([float]$z[2] * $longueurTour))
  if ([float]$z[1] -gt 0) { $g.DrawLine($fine, $xa, ($y0 - 40), $xa, $y1) }
  $texte = $noms[$z[0]]
  $l = $g.MeasureString($texte, $fz).Width
  if ($l -lt ($xb - $xa) - 6) { $g.DrawString($texte, $fz, (Pinceau "FFE500"), (($xa + $xb - $l) / 2), ($y0 - 44)) }
}

# la piste
$trace = $points.ToArray()
foreach ($trait in @(@("1A0B4C", 16), @("FF6F91", 9))) {
  $stylo = New-Object System.Drawing.Pen (C $trait[0]), $trait[1]
  $stylo.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
  $g.DrawLines($stylo, $trace)
}

# anneaux turbo (dessinés à leur hauteur réelle, certains tout en haut)
foreach ($a in @($donnees.anneaux)) {
  $ax, $ay = (X $a[0]), (Y $a[1])
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "0FCFFE"), 6), ($ax - 9), ($ay - 17), 18, 34)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "FFFFFF"), 2), ($ax - 6), ($ay - 13), 12, 26)
}

# repères
$f1, $f2 = (Police "Segoe UI Black" 24), (Police "Segoe UI" 20)
function Bulle([float]$px, [float]$py, [string]$texte, [string]$sous, [float]$dx, [float]$dy) {
  $bx, $by = ($px + $dx), ($py + $dy)
  $l = [math]::Max($g.MeasureString($texte, $f1).Width, $g.MeasureString($sous, $f2).Width) + 26
  $g.DrawLine((New-Object System.Drawing.Pen (C "FFFFFF"), 3), $px, $py, ($bx + $l / 2), $by)
  $g.FillEllipse((Pinceau "FFFFFF"), ($px - 8), ($py - 8), 16, 16)
  $g.DrawEllipse((New-Object System.Drawing.Pen (C "1A0B4C"), 3), ($px - 8), ($py - 8), 16, 16)
  $chemin = New-Object System.Drawing.Drawing2D.GraphicsPath
  $r = 14; $h = 66
  $chemin.AddArc($bx, $by, 2 * $r, 2 * $r, 180, 90); $chemin.AddArc($bx + $l - 2 * $r, $by, 2 * $r, 2 * $r, 270, 90)
  $chemin.AddArc($bx + $l - 2 * $r, $by + $h - 2 * $r, 2 * $r, 2 * $r, 0, 90); $chemin.AddArc($bx, $by + $h - 2 * $r, 2 * $r, 2 * $r, 90, 90)
  $chemin.CloseFigure()
  $g.FillPath((Pinceau "1A0B4C" 225), $chemin)
  $g.DrawPath((New-Object System.Drawing.Pen (C "FFE500"), 3), $chemin)
  $g.DrawString($texte, $f1, (Pinceau "FFE500"), ($bx + 12), ($by + 3))
  $g.DrawString($sous, $f2, (Pinceau "FFFFFF"), ($bx + 13), ($by + 35))
}
function Hauteur([float]$s) {
  $mieux = $profil[0]
  foreach ($p in $profil) { if ([math]::Abs([float]$p[0] - $s) -lt [math]::Abs([float]$mieux[0] - $s)) { $mieux = $p } }
  return [float]$mieux[1]
}
$bas = $profil | Sort-Object { [float]$_[1] } | Select-Object -First 1
$m = $donnees.marques
Bulle (X $bas[0]) (Y $bas[1]) "AU PLUS PROFOND" ("{0:0} m sous la surface" -f (-[float]$bas[1])) -120 -330
Bulle (X $m.geyser) (Y (Hauteur $m.geyser)) "GEYSER" "il propulse vers le haut" 40 30
Bulle (X $m.saut) (Y (Hauteur $m.saut)) "LE GRAND SAUT" "on jaillit hors de l'eau" -560 -66
$lagon = @($donnees.zones | Where-Object { $_[0] -eq "lagon" })[0]
$sl = ([float]$lagon[1] + [float]$lagon[2]) / 2 * $longueurTour
Bulle (X $sl) (Y (Hauteur $sl)) "À LA SURFACE" "on file sur l'eau du lagon" -160 140

# graduations
$fg = Police "Segoe UI" 22
foreach ($z in @(0, -10, -20, -30)) {
  $y = Y $z
  $g.DrawLine((New-Object System.Drawing.Pen (C "FFFFFF" 160), 2), ($x0 - 12), $y, $x0, $y)
  $t = if ($z -eq 0) { "0 m" } else { "$z m" }
  $g.DrawString($t, $fg, (Pinceau "FFFFFF"), ($x0 - 18 - $g.MeasureString($t, $fg).Width), ($y - 14))
}
$g.DrawString("SURFACE", (Police "Segoe UI Black" 20), (Pinceau "1A0B4C"), ($x1 - 120), ($surface - 32))
$g.DrawRectangle((New-Object System.Drawing.Pen (C "FFFFFF" 200), 3), $x0, $y0, ($x1 - $x0), ($y1 - $y0))
foreach ($k in 0..([math]::Floor($longueurTour / 100))) {
  $x = X ($k * 100)
  $g.DrawLine((New-Object System.Drawing.Pen (C "FFFFFF" 160), 2), $x, $y1, $x, ($y1 + 12))
  $t = "$($k * 100) m"
  $g.DrawString($t, $fg, (Pinceau "FFFFFF"), ($x - $g.MeasureString($t, $fg).Width / 2), ($y1 + 16))
}

# titre
$cheminTitre = New-Object System.Drawing.Drawing2D.GraphicsPath
$cheminTitre.AddString($Titre, (New-Object System.Drawing.FontFamily "Segoe UI Black"), 0, 72, (New-Object System.Drawing.PointF 160, 40),
  [System.Drawing.StringFormat]::GenericTypographic)
$g.FillPath((Pinceau "FFE500"), $cheminTitre)
$g.DrawString("Profil d'altitude d'un tour · $([math]::Round($longueurTour)) m · hauteurs exagérées pour la lisibilité", (Police "Segoe UI" 28),
  (Pinceau "FFFFFF"), 166, 134)
$g.DrawString("Le jeu est en 3D : on monte et on descend librement, la piste de sable sert de guide.", (Police "Segoe UI" 24),
  (Pinceau "C5FAFE"), 166, 176)

$g.Dispose()
$sortie = Join-Path $Dossier "profil.png"
$image.Save($sortie, [System.Drawing.Imaging.ImageFormat]::Png)
"OK $sortie"
